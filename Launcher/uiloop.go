package main

// 3.3.3 (I-405): every piece of launcher logic that touches a widget or AppState runs on ONE goroutine.
//
// Up to 3.3.2 the download listener, the 10 s WoW check, the 20 s register poll, time.AfterFunc callbacks
// and Fyne's own event callbacks all called SetText/SetValue/Refresh on the same widgets concurrently.
// Two goroutines writing one widget.Label at once corrupts its text segments, and Go kills the process
// from a non-main goroutine: no recover, nothing in debug.log. Players saw the launcher vanish part-way
// through PATCH-Q (the 10 s check wrote the status line every tick during a bundle download).
//
// ui.do queues a function for the UI worker; ui.after does the same after a delay. The queue is unbounded,
// so do() never blocks and is safe to call from the worker itself.

import (
	"sync"
	"time"
)

type uiLoop struct {
	mu    sync.Mutex
	queue []func()
	wake  chan struct{}
}

func newUILoop() *uiLoop {
	l := &uiLoop{wake: make(chan struct{}, 1)}
	go l.run()
	return l
}

func (l *uiLoop) do(fn func()) {
	l.mu.Lock()
	l.queue = append(l.queue, fn)
	l.mu.Unlock()
	select {
	case l.wake <- struct{}{}:
	default:
	}
}

func (l *uiLoop) run() {
	for range l.wake {
		for {
			l.mu.Lock()
			if len(l.queue) == 0 {
				l.mu.Unlock()
				break
			}
			fn := l.queue[0]
			l.queue[0] = nil
			l.queue = l.queue[1:]
			l.mu.Unlock()
			fn()
		}
	}
}

// do runs fn on the UI worker.
func (ui *MainUI) do(fn func()) { ui.loop.do(fn) }

// after runs fn on the UI worker once d has passed.
func (ui *MainUI) after(d time.Duration, fn func()) {
	time.AfterFunc(d, func() { ui.loop.do(fn) })
}

// setStatus is safe from any goroutine.
func (ui *MainUI) setStatus(text string) {
	ui.do(func() { ui.statusLabel.SetText(text) })
}

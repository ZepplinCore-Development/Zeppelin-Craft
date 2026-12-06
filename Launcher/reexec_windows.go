//go:build windows

package main

import "errors"

func reexecSelf(string) error { return errors.New("re-exec is not supported on Windows") }

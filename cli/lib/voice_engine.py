"""Speech engine of `zep world voice` (ACT-259). Runs in its own venv (Zeppelin-Tools/voice-gen/venv), never in zep's Python:
commands/voice.py starts it with one JSON job file.

design   Qwen3-TTS VoiceDesign invents a voice from a description
say      Qwen3-TTS Base speaks each line in the voice of one reference clip
finish   RVC (known character), rasp (undead) or a size change (invented voice), then loudness, then ogg
check    faster-whisper transcript against the line, sounds of the names (phoneme recogniser), pitch, speaker similarity
Model files that are pickles are loaded with weights_only=True.
"""
import glob, json, os, re, subprocess, sys, time

ROOT = os.environ['VOICE_ROOT']
MODELS = ROOT + '/models/'
sys.path.insert(0, ROOT + '/src/applio')


def _speak_model(name):
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(int(os.environ.get('VOICE_THREADS', '8')))
    # float32 is unusably slow on the CPU; bfloat16 speaks 1 s of audio in about 3 s
    return Qwen3TTSModel.from_pretrained(MODELS + name, device_map='cpu', dtype=torch.bfloat16)


def _write(path, wav, sr):
    import soundfile as sf
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, wav, sr)


def design(job):
    import torch
    m = _speak_model('design')
    for v in job['voices']:
        for seed in v['seeds']:
            torch.manual_seed(seed)
            w, sr = m.generate_voice_design(text=v['text'], language='English', instruct=v['instruct'], max_new_tokens=400)
            _write(v['out'] % seed, w[0], sr)
            print(v['out'] % seed, f'{len(w[0]) / sr:.1f} s', flush=True)


def say(job):
    import torch
    m = _speak_model('base')
    prompts = {k: m.create_voice_clone_prompt(ref_audio=r['wav'], ref_text=r['text']) for k, r in job['refs'].items()}
    for ln in job['lines']:
        for seed in ln['seeds']:
            t = time.time()
            torch.manual_seed(seed)
            w, sr = m.generate_voice_clone(text=ln.get('say') or ln['text'], language='English', voice_clone_prompt=prompts[ln['voice']],
                                           max_new_tokens=60 + 2 * len(ln['text']))
            _write(ln['raw'] % seed, w[0], sr)
            print(os.path.basename(ln['raw'] % seed), f'{len(w[0]) / sr:.1f} s of speech in {time.time() - t:.0f} s', flush=True)


class Rvc:
    """RVC v2 inference with Applio's network classes."""

    def __init__(self, name):
        import faiss, torch
        from scipy import signal
        from transformers import HubertModel
        from backend.architectures.rvc.synthesizers import Synthesizer
        from backend.lib.predictors.RMVPE import RMVPE0Predictor
        torch.set_num_threads(4); faiss.omp_set_num_threads(4)
        c = torch.load(glob.glob(f'{MODELS}{name}/*.pth')[0], map_location='cpu', weights_only=True)
        cfg = c['config']; self.sr = cfg[-1]; cfg[-3] = c['weight']['emb_g.weight'].shape[0]
        self.net = Synthesizer(*cfg, use_f0=True, text_enc_hidden_dim=768)
        ren = lambda k: k.replace('weight_g', 'parametrizations.weight.original0').replace('weight_v', 'parametrizations.weight.original1')
        r = self.net.load_state_dict({ren(k): v.float() for k, v in c['weight'].items()}, strict=False)
        bad = [k for k in r.missing_keys if not k.startswith('enc_q')] + r.unexpected_keys   # enc_q = training only
        assert not bad, f'model does not fit the network: {bad[:5]}'
        self.net.eval()
        self.hub = HubertModel.from_pretrained(MODELS + 'contentvec', weights_only=True).eval()
        self.f0 = RMVPE0Predictor(MODELS + 'rvc/rmvpe.pt', device='cpu')
        self.ix = faiss.read_index(glob.glob(f'{MODELS}{name}/*.index')[0])
        self.big = self.ix.reconstruct_n(0, self.ix.ntotal); self.ix.nprobe = 4
        self.hp = signal.butter(5, 48, btype='high', fs=16000)

    def __call__(self, path, semitones, rate):
        import librosa, numpy as np, torch
        from scipy import signal
        x, _ = librosa.load(path, sr=16000); n0 = len(x); pad = min(8000, n0 - 1)
        x = np.pad(signal.filtfilt(*self.hp, x).astype('float32'), pad, mode='reflect')
        with torch.no_grad():
            h = self.hub(torch.from_numpy(x.copy())[None]).last_hidden_state
            s, i = self.ix.search(h[0].numpy(), 8); w = np.square(1 / np.maximum(s, 1e-6)); w /= w.sum(1, keepdims=True)
            h = torch.from_numpy((self.big[i] * w[:, :, None]).sum(1).astype('float32'))[None] * rate + h * (1 - rate)
            h = torch.nn.functional.interpolate(h.transpose(1, 2), scale_factor=2).transpose(1, 2)
            f = np.asarray(self.f0.infer_from_audio(x, thred=.03)).squeeze() * 2 ** (semitones / 12)
            n = min(h.shape[1], len(f), len(x) // 160); h, f = h[:, :n], f[:n]
            lo, hi, mel = (1127 * np.log(1 + q / 700) for q in (50, 1100, f))
            coarse = np.rint(np.clip(np.where(mel > 0, (mel - lo) * 254 / (hi - lo) + 1, 0), 1, 255)).astype(int)
            torch.manual_seed(0)
            o = self.net.infer(h, torch.tensor([n]), torch.from_numpy(coarse)[None],
                               torch.from_numpy(f.astype('float32'))[None], torch.tensor([0]))[0][0, 0].numpy()
        p = int(pad / 16000 * self.sr)
        return o[p:p + int(n0 / 16000 * self.sr)], self.sr


def rasp(path, f0, breath, growl):
    """Damaged throat: growl = depth of an uneven beat at half the pitch, breath = share of the voice replaced by noise of the same tone colour."""
    import librosa, numpy as np
    from scipy.ndimage import gaussian_filter1d as smooth
    x, _ = librosa.load(path, sr=16000); f = np.asarray(f0.infer_from_audio(x, thred=.03)).squeeze()
    x, sr = librosa.load(path, sr=None); n = len(x); rng = np.random.default_rng(0)
    rnd = lambda sec: smooth(rng.standard_normal(n), sr * sec) * np.sqrt(sr * sec * 3.54)   # smooth noise, standard deviation 1
    f = np.interp(np.arange(n) / sr, np.arange(len(f)) * .01, f); voiced = smooth((f > 50).astype(float), sr * .01)
    beat = .5 + .5 * np.cos(np.pi * np.cumsum(np.where(f > 50, f, 90) * (1 + .06 * rnd(.004))) / sr)
    y = x * np.clip(1 - growl * voiced * beat * (1 + .3 * np.clip(rnd(.006), -1, 1)), 0, 1.5)
    size = 1024 if sr < 30000 else 2048; st = dict(n_fft=size, hop_length=size // 8)
    noise = librosa.stft(rng.standard_normal(n), **st)
    env = np.exp(smooth(np.log(np.abs(librosa.stft(y, **st)) + 1e-6), 150 * size / sr, axis=0))
    air = librosa.istft(noise / np.abs(noise).mean() * env, hop_length=size // 8, length=n)
    return y * (1 - breath * voiced) + air * breath * 1.3 * voiced, sr


def finish(job):
    rvc = {}; f0 = None
    for f in job['files']:
        src = f['raw']
        if f.get('rvc'):
            r = f['rvc']
            if r['model'] not in rvc:
                rvc[r['model']] = Rvc(r['model'])
            m = rvc[r['model']]
            w, sr = m(src, r['semitones'], r['index_rate']); src = f['raw'][:-4] + '.rvc.wav'; _write(src, w, sr)
        if f.get('rasp'):
            if f0 is None:
                from backend.lib.predictors.RMVPE import RMVPE0Predictor
                f0 = RMVPE0Predictor(MODELS + 'rvc/rmvpe.pt', device='cpu')
            w, sr = rasp(src, f0, **f['rasp']); src = f['raw'][:-4] + '.rasp.wav'; _write(src, w, sr)
        af = []
        if f.get('size'):   # lower pitch AND formants together = a bigger body, then win back the speed
            q = 2 ** (f['size']['semitones'] / 12)
            af += ['aresample=48000', f'asetrate={48000 * q:.0f}', 'aresample=48000', f"atempo={f['size']['tempo']}"]
        # silence off both ends, same loudness for every line, 60 ms of air
        trim = 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05'
        af += [trim, 'areverse', trim, 'areverse', 'loudnorm=I=-18:TP=-2:LRA=11', 'aresample=44100']
        os.makedirs(os.path.dirname(f['out']), exist_ok=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-af', ','.join(af), '-ac', '1', '-c:a', 'libvorbis', '-q:a', '6', f['out']], check=True)
        print(f['out'], flush=True)


def _speaker():
    import librosa, numpy as np, torch
    from safetensors import safe_open
    from qwen_tts.core.models.configuration_qwen3_tts import Qwen3TTSSpeakerEncoderConfig
    from qwen_tts.core.models.modeling_qwen3_tts import Qwen3TTSSpeakerEncoder, mel_spectrogram
    e = Qwen3TTSSpeakerEncoder(Qwen3TTSSpeakerEncoderConfig(enc_dim=2048, sample_rate=24000)).eval()
    with safe_open(MODELS + 'base/model.safetensors', 'pt') as f:
        e.load_state_dict({k[16:]: f.get_tensor(k).float() for k in f.keys() if k.startswith('speaker_encoder.')})

    def emb(p):
        x, _ = librosa.load(p, sr=24000)
        with torch.no_grad():
            v = e(mel_spectrogram(torch.from_numpy(x)[None], n_fft=1024, num_mels=128, sampling_rate=24000, hop_size=256,
                                  win_size=1024, fmin=0, fmax=12000).transpose(1, 2))[0].numpy()
        return v / np.linalg.norm(v)
    return emb


def words(s):
    return re.sub(r"[^a-z0-9' ]", ' ', s.lower().replace('’', "'").replace('honour', 'honor')).split()


def _phones():
    """Recording -> the sounds heard, as one IPA string."""
    import librosa, torch
    from transformers import Wav2Vec2ForCTC
    vocab = {i: k for k, i in json.load(open(MODELS + 'phoneme/vocab.json')).items()}
    m = Wav2Vec2ForCTC.from_pretrained(MODELS + 'phoneme', weights_only=True).eval()

    def run(p):
        x, _ = librosa.load(p, sr=16000)
        with torch.no_grad():
            ids = m(torch.from_numpy((x - x.mean()) / (x.std() + 1e-7))[None]).logits[0].argmax(-1).tolist()
        return ''.join(vocab[i] for n, i in enumerate(ids) if (not n or i != ids[n - 1]) and not vocab[i].startswith('<') and vocab[i] != '|')
    return run


def check(job):
    import librosa, numpy as np
    from faster_whisper import WhisperModel
    from backend.lib.predictors.RMVPE import RMVPE0Predictor
    wm = WhisperModel(job.get('whisper', 'small.en'), device='cpu', compute_type='int8', cpu_threads=4, download_root=MODELS + 'whisper')
    f0 = RMVPE0Predictor(MODELS + 'rvc/rmvpe.pt', device='cpu'); emb = _speaker()
    refs = {v: emb(p) for v, p in job.get('refs', {}).items()}; seen = {}; bad = 0
    phones = _phones() if any(f.get('sounds') for f in job['files']) else None
    for f in job['files']:
        x, _ = librosa.load(f['out'], sr=16000)
        seg, _ = wm.transcribe(x, language='en', beam_size=5, initial_prompt=job.get('names'))
        heard = ' '.join(s.text.strip() for s in seg); ok = words(heard) == words(f['text']); bad += not ok
        said = ''
        if f.get('sounds'):
            ipa = phones(f['out'])
            for name, pat in f['sounds'].items():
                hit = [h.group() for h in re.finditer(pat, ipa)]; good = len(hit) >= len(re.findall(rf'\b{name}\b', f['text'])); bad += not good
                said += f" {name}={'/'.join(hit)}" if good else f' {name} SOUNDS WRONG in {ipa}'
        p = np.asarray(f0.infer_from_audio(x, thred=.03)).squeeze(); p = p[p > 0]
        e = emb(f['out']); seen.setdefault(f['voice'], []).append(e)
        sim = f" real {float(e @ refs[f['voice']]):.2f}" if f['voice'] in refs else ''
        print('OK   ' if ok else 'WORDS', os.path.basename(f['out']), f'{len(x) / 16000:.1f} s {np.median(p):.0f} Hz{sim}{said} | {heard}', flush=True)
    names = list(seen)
    for a in names:
        print(f'{a}: lowest similarity to', ', '.join(f'{b} {min(float(p @ q) for p in seen[a] for q in seen[b]):.2f}' for b in names))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    {'design': design, 'say': say, 'finish': finish, 'check': check}[sys.argv[1]](json.load(open(sys.argv[2])))

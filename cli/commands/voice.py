"""zep world voice: spoken audio for our own dialogue lines (ACT-259)."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import click

CRAFT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get('VOICE_ROOT', CRAFT.parent / 'Zeppelin-Tools' / 'voice-gen'))
DATA = CRAFT / 'cli' / 'data' / 'voices'
CAST = DATA / 'cast.json'
APPLIO = 'a9349afd42de222937e0b5960a40828c9427ac06'   # MIT; its RVC network classes and pitch reader
HF = 'https://huggingface.co/'
QWEN = ('config.json generation_config.json merges.txt preprocessor_config.json tokenizer_config.json vocab.json model.safetensors '
        'speech_tokenizer/config.json speech_tokenizer/configuration.json speech_tokenizer/preprocessor_config.json '
        'speech_tokenizer/model.safetensors').split()
FILES = {f'{d}/{f}': f'{HF}Qwen/Qwen3-TTS-12Hz-1.7B-{n}/resolve/main/{f}' for d, n in (('design', 'VoiceDesign'), ('base', 'Base')) for f in QWEN}
FILES.update({f'contentvec/{f}': f'{HF}IAHispano/Applio/resolve/main/Resources/embedders/contentvec/{f}' for f in ('config.json', 'pytorch_model.bin')})
FILES.update({f'phoneme/{f}': f'{HF}facebook/wav2vec2-lv-60-espeak-cv-ft/resolve/main/{f}' for f in ('config.json', 'vocab.json', 'pytorch_model.bin')})
FILES['rvc/rmvpe.pt'] = f'{HF}IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt'
FILES['sylvanas/Sylvanas_v2_e500.zip'] = f'{HF}Erosis/ErosisRVC/resolve/main/Sylvanas_v2_e500.zip'


def _cast():
    return json.loads(CAST.read_text())


def _engine(step, job, heavy=0):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(job, f)
    cmd = [str(ROOT / 'venv/bin/python'), str(CRAFT / 'cli/lib/voice_engine.py'), step, f.name]
    if heavy:
        cmd = ['/workspace/scripts/ac-heavy', str(heavy), '--max-wait', '60', '--'] + cmd
    try:
        rc = subprocess.run(cmd, env={**os.environ, 'VOICE_ROOT': str(ROOT)}, cwd=ROOT).returncode
    finally:
        os.unlink(f.name)
    if rc:
        raise SystemExit(rc)


def _lines(scene, only=()):
    """The scene's lines, read live from creature_text, so the audio always says what the NPC says."""
    from commands.sql import run_mysql_query
    cast = _cast()
    if scene not in cast['scenes']:
        raise click.ClickException(f'scene {scene} is not in {CAST}')
    sc = cast['scenes'][scene]
    ok, out = run_mysql_query('SELECT CreatureID,GroupID,ID,Text FROM creature_text WHERE CreatureID IN (%s) ORDER BY 1,2,3'
                              % ','.join(str(int(e)) for e in sc['speakers']))
    if not ok:
        raise click.ClickException(out)
    res = []
    for row in out.splitlines()[1:]:
        e, g, i, text = row.split('\t', 3)
        key = f'{e}-{g}' + (f'-{i}' if i != '0' else '')
        if not only or any(key.startswith(o) for o in only):
            say, sounds = text, {}
            for name, p in cast.get('pronounce', {}).items():
                say, n = re.subn(rf'\b{name}\b', p['say'], say)
                if n:
                    sounds[name] = p['sounds']
            res.append(dict(key=key, voice=sc['speakers'][e], text=text, say=say, sounds=sounds, take=sc['takes'].get(key)))
    return cast, res


def _files(cast, lines, out, scene, seeds):
    raw = ROOT / 'scenes' / scene / 'raw'
    for ln in lines:
        v = cast['voices'][ln['voice']]
        for s in seeds or [ln['take'] or 1]:
            name = ln['key'] if not seeds else f"{ln['key']}-take{s}"
            yield dict(raw=str(raw / f"{ln['key']}-s{s}.wav"), out=str(Path(out) / f'{name}.ogg'), voice=ln['voice'], text=ln['text'], sounds=ln['sounds'],
                       rvc=v.get('rvc'), rasp=v.get('rasp'), size=v.get('size'))


def _seeds(s):
    return [int(x) for x in s.split(',')] if s else []


@click.group()
def voice():
    """Spoken audio for our own dialogue lines, made on our own hardware.

    \b
    voices and scenes: cli/data/voices/cast.json   (refs/ = one reference clip per voice, keep it: it IS the voice)
    models + venv    : Zeppelin-Tools/voice-gen    (`zep world voice setup`, about 13 GB, not in git)
    \b
    New scene:
      1. add its voices and speakers to cast.json
      2. zep world voice design NAME --seeds 1,2,3     pick one, save it as refs/NAME.flac
      3. zep world voice say SCENE --seeds 1,2,3       about 3 s per second of speech per take, CPU
      4. zep world voice finish SCENE OUTDIR --seeds 1,2,3 ; zep world voice check SCENE OUTDIR --seeds 1,2,3
      5. write the best take of each line into the scene's "takes", then finish + check without --seeds
    \b
    Names the speech model gets wrong: "pronounce" in cast.json.
      say    = the spelling the speech model reads (the NPC text stays as it is)
      sounds = what the name must sound like (IPA pattern, taken from real game recordings); `check` fails on anything else
    \b
    Treatment of an invented voice, in cast.json:
      size = semitones + tempo: smaller or bigger body (4 semitones down was "too deep" for an orc, Justin 2027-01-01)
      rasp = breath + growl, 0 to 1: a damaged throat; the speech model alone stays far too clean for an undead
    \b
    Traps:
      * a transcript cannot catch a wrong pronunciation: it writes "Gilneas" for gil-NEE-us too
      * an RVC model does not read text, it re-voices a recording: "rvc" voices are spoken first, then converted
      * keep the RVC semitones so the pitch lands on the real character (Sylvanas about 210 Hz)
      * this writes audio files only; it does not ship or attach them to creature_text
    """


@voice.command()
def setup():
    """Create the venv and download the models that are missing (free disk needed: about 20 GB)."""
    ROOT.mkdir(parents=True, exist_ok=True)
    py = ROOT / 'venv/bin/python'
    if not py.exists():
        subprocess.run(['python3', '-m', 'venv', str(ROOT / 'venv')], check=True)
        pip = [str(py), '-m', 'pip', 'install', '--extra-index-url', 'https://download.pytorch.org/whl/cpu']
        subprocess.run(pip + ['numpy', 'setuptools', 'wheel'], check=True)   # numpy first: the sox package needs it to build
        subprocess.run(pip + ['qwen-tts==0.1.1', 'torch==2.8.0+cpu', 'torchaudio==2.8.0+cpu', 'faster-whisper', 'faiss-cpu', 'soundfile', 'scipy'], check=True)
    if not (ROOT / 'src/applio').exists():
        subprocess.run(['git', 'clone', 'https://github.com/IAHispano/Applio', str(ROOT / 'src/applio')], check=True)
        subprocess.run(['git', '-C', str(ROOT / 'src/applio'), 'checkout', '-q', APPLIO], check=True)
    for rel, url in FILES.items():
        p = ROOT / 'models' / rel
        if not p.exists():
            click.echo(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['curl', '-fsSL', '-o', f'{p}.part', url], check=True)
            os.replace(f'{p}.part', p)
    if not list((ROOT / 'models/sylvanas').glob('*.pth')):
        subprocess.run(['python3', '-I', '-m', 'zipfile', '-e', 'Sylvanas_v2_e500.zip', '.'], cwd=ROOT / 'models/sylvanas', check=True)


@voice.command()
@click.argument('name')
@click.option('--seeds', default='1,2,3', show_default=True)
def design(name, seeds):
    """Invent voice NAME from its description in cast.json: one candidate clip per seed."""
    d = _cast()['voices'][name]['design']
    _engine('design', dict(voices=[dict(text=d['text'], instruct=d['instruct'], seeds=_seeds(seeds), out=str(ROOT / f'design/{name}-%d.wav'))]), heavy=9)


@voice.command()
@click.argument('scene')
@click.option('--seeds', default='', help='Takes to speak, e.g. 1,2,3 (default: the chosen take of each line).')
@click.option('--only', multiple=True, help='Line key or creature entry, e.g. 38533 or 38533-1 (repeatable).')
def say(scene, seeds, only):
    """Speak every line of SCENE with its voice (raw takes)."""
    cast, lines = _lines(scene, only)
    raw = ROOT / 'scenes' / scene / 'raw'
    used = {ln['voice'] for ln in lines}
    _engine('say', dict(refs={v: dict(wav=str(DATA / 'refs' / cast['voices'][v]['ref']), text=cast['voices'][v]['design']['text']) for v in used},
                        lines=[dict(voice=ln['voice'], text=ln['text'], say=ln['say'], seeds=_seeds(seeds) or [ln['take'] or 1],
                                    raw=str(raw / f"{ln['key']}-s%d.wav")) for ln in lines]), heavy=9)


@voice.command()
@click.argument('scene')
@click.argument('outdir', type=click.Path())
@click.option('--seeds', default='')
@click.option('--only', multiple=True)
def finish(scene, outdir, seeds, only):
    """Raw takes to finished .ogg files in OUTDIR: character model, rasp or size change, trim, equal loudness."""
    cast, lines = _lines(scene, only)
    _engine('finish', dict(files=list(_files(cast, lines, os.path.abspath(outdir), scene, _seeds(seeds)))))


@voice.command()
@click.argument('scene')
@click.argument('outdir', type=click.Path(exists=True))
@click.option('--seeds', default='')
@click.option('--only', multiple=True)
@click.option('--real', multiple=True, help='VOICE=clip of the real character, to compare with (repeatable).')
@click.option('--whisper', default='small.en', show_default=True)
def check(scene, outdir, seeds, only, real, whisper):
    """Word-for-word transcript check, sounds of the names, pitch and speaker similarity. Exit 1 when a file does not say its line."""
    cast, lines = _lines(scene, only)
    _engine('check', dict(files=list(_files(cast, lines, os.path.abspath(outdir), scene, _seeds(seeds))), whisper=whisper,
                          refs={v: os.path.abspath(p) for v, p in (r.split('=', 1) for r in real)},
                          names='Names: ' + ', '.join(cast.get('names', [])) + '.'))

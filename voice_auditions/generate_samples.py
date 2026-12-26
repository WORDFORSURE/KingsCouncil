import argparse
import json
import os
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
MODEL = ROOT.parent / 'backend/tts_models/kokoro-v1.0.onnx'
VOICES = MODEL.with_name('voices-v1.0.bin')
SAMPLES = ROOT / 'samples'
MANIFEST = ROOT / 'manifest.json'
TEXT = 'My friend, the measure of a decision is rarely found in its convenience. Tell me, what are you willing to sacrifice for what you believe is right?'
SPEEDS = (0.75, 0.90, 1.00)
CATEGORIES = {'am_': ('American Male', 'en-us'), 'af_': ('American Female', 'en-us'), 'bm_': ('British Male', 'en-gb'), 'bf_': ('British Female', 'en-gb')}


def validate(path):
    try:
        info = sf.info(path)
        data, rate = sf.read(path, dtype='float64')
        if (info.format != 'WAV' or info.subtype != 'PCM_16' or
                rate != 24000 or info.channels != 1 or info.frames <= 0 or
                not np.isfinite(data).all() or np.sqrt(np.mean(data**2)) <= 0.0001):
            return None
        return round(info.frames / rate, 3)
    except Exception:
        return None


def atomic_write(path, writer, validator=None):
    fd, name = tempfile.mkstemp(dir=path.parent, suffix=path.suffix)
    os.close(fd)
    tmp = Path(name)
    try:
        writer(tmp)
        if validator is not None and validator(tmp) is None:
            raise ValueError('Temporary audio failed validation')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--pilot', action='store_true')
    mode.add_argument('--all', action='store_true')
    args = parser.parse_args()
    with np.load(VOICES, allow_pickle=False) as archive:
        voices = sorted({v for v in archive.files if v[:3] in CATEGORIES})
    if len(voices) != 28 or 'bm_lewis' not in voices:
        raise SystemExit(f'Unexpected English voice inventory: {len(voices)}')
    SAMPLES.mkdir(exist_ok=True)
    def path_for(v, s):
        return SAMPLES / f'{v}_{s:.2f}.wav'
    def save_manifest():
        entries = []
        for v in voices:
            category, language = CATEGORIES[v[:3]]
            for s in SPEEDS:
                p = path_for(v, s)
                duration = validate(p)
                if duration is not None:
                    entries.append(dict(voice_id=v, language=language, category=category, speed=s, filename=p.relative_to(ROOT).as_posix(), duration_sec=duration))
        atomic_write(MANIFEST, lambda p: p.write_text(json.dumps(entries, indent=2)+'\n', encoding='utf-8'))
    targets = [(v,s) for v in (['bm_lewis'] if args.pilot else voices) for s in SPEEDS]
    synth = None
    generated = skipped = failed = 0
    for i, (v,s) in enumerate(targets, 1):
        p = path_for(v,s)
        try:
            duration = validate(p)
            if duration is not None:
                skipped += 1
                print(f'[{i}/{len(targets)}] SKIP {p.name}: {duration}s', flush=True)
                continue
            if synth is None:
                from kokoro_onnx import Kokoro
                synth = Kokoro(str(MODEL), str(VOICES))
            audio, rate = synth.create(TEXT, v, speed=s, lang=CATEGORIES[v[:3]][1])
            if rate != 24000:
                raise ValueError(f'Unexpected sample rate: {rate}')
            atomic_write(p, lambda tmp: sf.write(tmp, audio, rate, subtype='PCM_16', format='WAV'), validate)
            save_manifest()
            generated += 1
            print(f'[{i}/{len(targets)}] OK {p.name}', flush=True)
        except Exception as exc:
            failed += 1
            print(f'[{i}/{len(targets)}] FAIL {p.name}: {exc}', flush=True)
    save_manifest()
    print(f'Generated: {generated}; Skipped: {skipped}; Failed: {failed}', flush=True)
    return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())

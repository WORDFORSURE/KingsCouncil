import json
import math
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from pathlib import Path

MODEL_PATH = str(Path('backend/tts_models/kokoro-v1.0.onnx'))
VOICES_PATH = str(Path('backend/tts_models/voices-v1.0.bin'))

class KokoroSynthesizer:
    def __init__(self): 
        self._initialized=False
        self.synthesizer=None
        self._profiles=None

    def load_profiles(self):
        # Called under the server TTS lock; validate before caching.
        if self._profiles is not None:
            return self._profiles
        profiles = json.loads(Path('backend/voice_profiles.json').read_text(encoding='utf-8-sig'))['profiles']
        registry = json.loads(Path('backend/counselors.json').read_text(encoding='utf-8-sig'))
        expected = {entry['id'] for entry in registry} | {'default'}
        if set(profiles) != expected:
            raise ValueError('Voice profile coverage does not match counselor registry')
        with np.load(VOICES_PATH, allow_pickle=False) as archive:
            voices = set(archive.files)
        for key, profile in profiles.items():
            voice, lang, speed = profile['voice_id'], profile['language'], profile['speed']
            if (not isinstance(voice, str) or voice not in voices
                or lang not in ('en-us', 'en-gb')
                or isinstance(speed, bool) or not isinstance(speed, (int, float))
                or not math.isfinite(speed) or not 0.5 <= speed <= 2.0):
                raise ValueError(f'Invalid voice profile: {key}')
        self._profiles = profiles
        return profiles

    def initialize(self):
        if not self._initialized:
            print('Initializing Kokoro synthesizer...')
            try:
                self.synthesizer = Kokoro(MODEL_PATH, VOICES_PATH)
                self._initialized=True
                print('Kokoro synthesizer initialized successfully')
            except Exception as e:
                print(f'Init error: {e}')
                raise
        return self.synthesizer

    def synthesize(self, text, speaker_id='bm_lewis', language='en-gb', rate=0.75):
        if not self._initialized:
            raise RuntimeError('Synthesizer not initialized.')
        try:
            audio, sample_rate = self.synthesizer.create(text, speaker_id, speed=rate, lang=language)
            OUTPUT_DIR = str(Path('backend/data/audio'))
            Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
            out_path = str(Path(OUTPUT_DIR) / 'gandalf_qa.wav')
            sf.write(out_path, audio, sample_rate)
            return out_path
        except Exception as e:
            print(f'Synthesis error: {e}')
            raise

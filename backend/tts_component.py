import soundfile as sf
from kokoro_onnx import Kokoro
from pathlib import Path

MODEL_PATH = str(Path('backend/tts_models/kokoro-v1.0.onnx'))
VOICES_PATH = str(Path('backend/tts_models/voices-v1.0.bin'))

class KokoroSynthesizer:
    def __init__(self): 
        self._initialized=False
        self.synthesizer=None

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

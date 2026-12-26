"""Isolated KingsCouncil local audition API."""
import io, json, math, threading, logging
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / 'backend' / 'tts_models'
HOST = '127.0.0.1:8082'
ORIGIN = 'http://' + HOST
PREFIX = {'a':('American','en-us'),'b':('British','en-gb'),'e':('Spanish','es'),'f':('French','fr-fr'),'h':('Hindi','hi'),'i':('Italian','it'),'j':('Japanese','ja'),'p':('Brazilian Portuguese','pt-br'),'z':('Mandarin','cmn')}
LANGS = {v[1] for v in PREFIX.values()}
EXPERIMENTAL = {'hi','ja','cmn'}

class Engine:
    def __init__(self, models=MODELS):
        self.models = models
        self.lock = threading.Lock()
        self.model = None
        with np.load(models / 'voices-v1.0.bin', allow_pickle=False) as archive:
            self.ids = frozenset(archive.files)
        if len(self.ids) != 54 or 'im_nicola' not in self.ids:
            raise RuntimeError('Unexpected installed voice archive')
        self.voices = []
        for name in sorted(self.ids):
            category, lang = PREFIX[name[0]]
            self.voices.append(dict(id=name, category=category, language=lang, experimental=lang in EXPERIMENTAL))

    def synthesize(self, voice, lang, speed, text):
        with self.lock:
            if self.model is None:
                from kokoro_onnx import Kokoro
                self.model = Kokoro(str(self.models/'kokoro-v1.0.onnx'), str(self.models/'voices-v1.0.bin'))
            audio, rate = self.model.create(text, voice, speed=speed, lang=lang)
            audio = np.asarray(audio, dtype=np.float64)
            if rate != 24000 or audio.ndim != 1 or not audio.size or not np.isfinite(audio).all():
                raise ValueError('Invalid audio output')
            if np.sqrt(np.mean(audio**2)) <= .0001:
                raise ValueError('Silent audio output')
            buf = io.BytesIO()
            sf.write(buf, audio, rate, format='WAV', subtype='PCM_16')
            return buf.getvalue()

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def send_data(self, status, data, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True
        self.wfile.write(data)

    def json(self, status, obj):
        self.send_data(status, json.dumps(obj).encode('utf-8'), 'application/json')

    def error(self, status, message):
        self.json(status, {'error':message})

    def authorized(self):
        hosts = self.headers.get_all('Host', [])
        origins = self.headers.get_all('Origin', [])
        if hosts != [HOST] or (origins and origins != [ORIGIN]) or self.headers.get('Sec-Fetch-Site') == 'cross-site':
            self.error(403, 'Request origin rejected')
            return False
        return True

    def do_GET(self):
        if not self.authorized(): return
        if self.path != '/api/voices':
            self.error(404, 'Not found'); return
        voices = self.server.engine.voices
        self.json(200, {'count':len(voices), 'voices':voices, 'languages':sorted(LANGS), 'experimental_languages':sorted(EXPERIMENTAL)})

    def do_POST(self):
        if not self.authorized(): return
        if self.path != '/api/synthesize':
            self.error(404, 'Not found'); return
        if 'Transfer-Encoding' in self.headers:
            self.error(400, 'Transfer-Encoding rejected'); return
        if self.headers.get_content_type() != 'application/json':
            self.error(415, 'Expected application/json'); return
        lengths = self.headers.get_all('Content-Length', [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 8:
            self.error(400, 'Invalid Content-Length'); return
        size = int(lengths[0])
        if not 1 <= size <= 16384:
            self.error(413, 'Invalid body size'); return
        try:
            body = self.rfile.read(size)
            if len(body) != size: raise ValueError('Incomplete body')
            p = json.loads(body.decode('utf-8'))
            if not isinstance(p, dict): raise ValueError('Expected JSON object')
            voice, lang, speed, text = (p.get(k) for k in ('voice_id','language','speed','text'))
            if not isinstance(voice,str) or voice not in self.server.engine.ids: raise ValueError('Unknown voice')
            if not isinstance(lang,str) or lang not in LANGS: raise ValueError('Unsupported language')
            if type(speed) not in (int,float) or not .5 <= speed <= 2 or not math.isfinite(speed): raise ValueError('Invalid speed')
            if not isinstance(text,str) or not 1 <= len(text.strip()) <= 2000: raise ValueError('Invalid text length')
        except (ValueError, OSError, RecursionError) as exc:
            self.error(400, str(exc)); return
        try:
            audio = self.server.engine.synthesize(voice,lang,speed,text.strip())
            if not audio: raise ValueError('Empty audio')
        except Exception:
            logging.exception('Synthesis failed')
            self.error(500, 'Synthesis failed; inspect local console'); return
        self.send_data(200,audio,'audio/wav')

    def do_OPTIONS(self):
        self.error(403,'Cross-origin access not supported')


def main():
    engine = Engine()
    with ThreadingHTTPServer(('127.0.0.1',8082),Handler) as server:
        server.engine = engine
        print('Listening on '+ORIGIN, flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__ == '__main__': main()

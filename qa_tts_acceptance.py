import json
import io
import hashlib
import urllib.request
import urllib.error
import soundfile as sf
from concurrent.futures import ThreadPoolExecutor

BASE = "http://127.0.0.1:8080"
results = []

def request(path, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload).encode("utf-8")
        if payload is not None else None
    )
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if data is not None else "GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.headers.get_content_type(), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get_content_type(), e.read()

def check(name, passed, detail):
    results.append(bool(passed))
    print(f"{name}: {'PASS' if passed else 'FAIL'} - {detail}")

def wav_valid(audio):
    try:
        info = sf.info(io.BytesIO(audio))
        return (
            audio[:4] == b"RIFF"
            and audio[8:12] == b"WAVE"
            and info.samplerate == 24000
            and info.frames > 0
        )
    except Exception:
        return False

status, mime, audio = request(
    "/tts", {"text": "KingsCouncil final backend acceptance test."}
)

check("01 Valid TTS", status == 200 and mime == "audio/wav",
      f"HTTP {status}, {mime}")

check("02 WAV integrity", wav_valid(audio),
      f"{len(audio)} bytes")

for name, payload in [
    ("03 Empty text", {"text": ""}),
    ("04 Missing text", {}),
    ("05 Non-string text", {"text": 123}),
    ("06 Oversized text", {"text": "a" * 4001}),
]:
    status, _, _ = request("/tts", payload)
    check(name, status == 400, f"HTTP {status}")

status, _, _ = request("/tts", raw=b'{"text":')
check("07 Malformed JSON", status == 400, f"HTTP {status}")

status, _, _ = request("/unknown", {})
check("08 Unknown POST", status == 404, f"HTTP {status}")

for name, path in [
    ("09 Counselors", "/counselors"),
    ("10 Goals", "/goals"),
]:
    status, _, _ = request(path)
    check(name, status == 200, f"HTTP {status}")

def synthesize(text):
    status, mime, audio = request("/tts", {"text": text})
    assert status == 200 and mime == "audio/wav"
    assert wav_valid(audio)
    return hashlib.sha256(audio).hexdigest()

with ThreadPoolExecutor(max_workers=2) as pool:
    hashes = list(pool.map(synthesize, [
        "The first counselor speaks.",
        "The second counselor offers a different perspective."
    ]))

check("11 Concurrent synthesis", hashes[0] != hashes[1],
      "Distinct WAV hashes")

print(f"\nFINAL RESULT: {sum(results)}/{len(results)} PASS")

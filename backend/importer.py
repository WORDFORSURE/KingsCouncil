import json, math, pathlib, sqlite3, urllib.request

OLLAMA_URL = 'http://127.0.0.1:11434'

def ollama_post(endpoint: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f'{OLLAMA_URL}{endpoint}',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode('utf-8'))

def chunk_text(text: str, max_chars: int = 600, overlap: int = 100) -> list[str]:
    paras = [p.strip() for p in text.replace('\r\n', '\n').split('\n\n') if p.strip()]
    chunks = []
    for p in paras:
        if len(p) <= max_chars:
            chunks.append(p)
        else:
            for i in range(0, len(p), max_chars - overlap):
                chunks.append(p[i:i + max_chars].strip())
    return [c for c in chunks if c]

def import_corpus(counselors_path: pathlib.Path, payload: dict) -> dict:
    cid = payload.get('id', '').strip().lower()
    if not cid:
        return {'status': 400, 'body': {'error': 'Missing counselor id'}}
    raw_text = payload.get('text', '')
    fp = payload.get('file_path', '')
    if fp and pathlib.Path(fp).exists():
        raw_text = pathlib.Path(fp).read_text(encoding='utf-8-sig')
    if not raw_text.strip():
        return {'status': 400, 'body': {'error': 'Empty text or invalid file_path'}}

    counselors = json.loads(counselors_path.read_text(encoding='utf-8-sig'))
    target = next((c for c in counselors if c['id'] == cid), None)
    if target is None:
        name = payload.get('name', cid.title())
        target = {
            'id': cid, 'name': name, 'era': payload.get('era', 'Custom'),
            'pronouns': payload.get('pronouns', 'he/him'),
            'address_as': payload.get('address_as', name),
            'unlocked': bool(payload.get('unlocked', True)),
            'db_path': f'backend/data/{cid}.db',
            'system_prompt': payload.get('system_prompt', f'You are {name}. Speak in character grounded in your writings.')
        }
        counselors.append(target)
        counselors_path.write_text(json.dumps(counselors, indent=2), encoding='utf-8')

    db = pathlib.Path(target['db_path'])
    db.parent.mkdir(parents=True, exist_ok=True)
    if payload.get('replace') and db.exists():
        db.unlink()
    conn = sqlite3.connect(db)
    conn.execute('CREATE TABLE IF NOT EXISTS chunks (id INTEGER PRIMARY KEY, text TEXT, embedding TEXT)')
    chunks = chunk_text(raw_text)
    for c in chunks:
        vec = ollama_post('/api/embeddings', {'model': 'nomic-embed-text', 'prompt': c})['embedding']
        conn.execute('INSERT INTO chunks (text, embedding) VALUES (?, ?)', (c, json.dumps(vec)))
    conn.commit()
    conn.close()
    return {'status': 200, 'body': {'status': 'indexed', 'id': cid, 'chunks_added': len(chunks)}}

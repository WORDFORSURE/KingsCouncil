import json, pathlib, sqlite3, urllib.request

def embed(text: str) -> list[float]:
    req = urllib.request.Request(
        'http://localhost:11434/api/embeddings',
        data=json.dumps({'model': 'nomic-embed-text', 'prompt': text}).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode('utf-8'))['embedding']

def main():
    out_dir = pathlib.Path('backend/data')
    out_dir.mkdir(parents=True, exist_ok=True)
    for txt_file in pathlib.Path('corpus').glob('*.txt'):
        raw = txt_file.read_text(encoding='utf-8')
        chunks = [c.strip() for c in raw.split('\n\n') if c.strip()]
        db_path = out_dir / f'{txt_file.stem}.db'
        if db_path.exists():
            db_path.unlink()
        conn = sqlite3.connect(db_path)
        conn.execute('CREATE TABLE chunks (id INTEGER PRIMARY KEY, text TEXT, embedding TEXT)')
        for chunk in chunks:
            vec = embed(chunk)
            conn.execute('INSERT INTO chunks (text, embedding) VALUES (?, ?)', (chunk, json.dumps(vec)))
        conn.commit()
        conn.close()
        print(f'Indexed {len(chunks)} chunks into {db_path}')

if __name__ == '__main__':
    main()

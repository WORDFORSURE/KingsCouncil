import json, pathlib, sqlite3, time

SESSIONS_DB = pathlib.Path('backend/data/sessions.db')

def _conn():
    SESSIONS_DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(SESSIONS_DB)
    c.execute('CREATE TABLE IF NOT EXISTS turns (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, speaker TEXT, content TEXT, ts REAL)')
    return c

def get_history(session_id: str, limit: int = 8) -> str:
    if not session_id:
        return ''
    c = _conn()
    rows = c.execute('SELECT speaker, content FROM turns WHERE session_id = ? ORDER BY id DESC LIMIT ?', (session_id, limit)).fetchall()
    c.close()
    rows.reverse()
    return '\n'.join(f'{spk}: {txt}' for spk, txt in rows)

def save_turn(session_id: str, role: str, speaker: str, content: str):
    if not session_id or not content.strip():
        return
    c = _conn()
    c.execute('INSERT INTO turns (session_id, role, speaker, content, ts) VALUES (?, ?, ?, ?, ?)', (session_id, role, speaker, content, time.time()))
    c.commit()
    c.close()

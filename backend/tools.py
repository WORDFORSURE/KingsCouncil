import html, json, pathlib, re, sqlite3, ssl, time, urllib.parse, urllib.request

GOALS_DB = pathlib.Path('backend/data/goals.db')

def _conn():
    GOALS_DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(GOALS_DB)
    c.execute('CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY, category TEXT, note TEXT, ts REAL)')
    return c

def add_goal(category: str, note: str) -> list[dict]:
    c = _conn()
    c.execute('INSERT INTO goals (category, note, ts) VALUES (?, ?, ?)', (category or 'General', note.strip(), time.time()))
    c.commit()
    c.close()
    return list_goals()

def list_goals() -> list[dict]:
    c = _conn()
    rows = c.execute('SELECT id, category, note FROM goals ORDER BY id DESC LIMIT 20').fetchall()
    c.close()
    return [{'id': r[0], 'category': r[1], 'note': r[2]} for r in rows]

def format_goals_context() -> str:
    items = list_goals()
    if not items:
        return ''
    return '\n'.join(f"- [{g['category']}] {g['note']}" for g in items)

def ddg_live_search(query: str, max_results: int = 3) -> str:
    try:
        ctx = ssl._create_unverified_context()
        q = urllib.parse.quote_plus(query)
        url = 'https://' + 'https://duckduckgo.com' + f'/html/?q={q}'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
            page = resp.read().decode('utf-8', errors='ignore')
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', page, re.S)
        cleaned = [re.sub(r'<[^>]+>', '', html.unescape(s)).strip() for s in snippets]
        hits = [c for c in cleaned if c][:max_results]
        return '\n'.join(f'- {h}' for h in hits)
    except Exception as e:
        return f'(Web search unavailable: {e})'

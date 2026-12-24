import json, pathlib, re, ssl, sys, urllib.error, urllib.request

BOOKS = {
    'aurelius': ('2680', 'Meditations by Marcus Aurelius'),
    'machiavelli': ('1232', 'The Prince by Niccolo Machiavelli'),
    'lincoln': ('14721', 'Speeches and Letters of Abraham Lincoln'),
    'churchill': ('4943', 'The River War by Winston Churchill'),
    'suntzu': ('132', 'The Art of War by Sun Tzu'),
    'douglass': ('23', 'Narrative of the Life of Frederick Douglass'),
    'socrates': ('1656', 'Apology by Plato (Socrates)'),
    'gandhi': ('40461', 'Indian Home Rule by Mahatma Gandhi'),
}

def strip_gutenberg(text: str) -> str:
    start = re.search(r'\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*', text, re.I)
    end = re.search(r'\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG EBOOK.*', text, re.I)
    if start:
        text = text[start.end():]
    if end:
        text = text[:end.start()]
    return text.strip()

def fetch_and_import(cid: str, ebook_id: str, max_chunks: int = 80):
    url = 'https://' + 'www.gutenberg.org' + f'/cache/epub/{ebook_id}/pg{ebook_id}.txt'
    print(f'Downloading {url} ...')
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(url, headers={'User-Agent': 'KingsCouncil-RAG/1.0'})
    with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
        raw = resp.read().decode('utf-8-sig', errors='ignore')
    clean = strip_gutenberg(raw)
    paras = [p.strip() for p in clean.replace('\r\n', '\n').split('\n\n') if len(p.strip()) > 80]
    trimmed = '\n\n'.join(paras[:max_chunks])
    out_file = pathlib.Path(f'corpus/{cid}_gutenberg.txt')
    out_file.write_text(trimmed, encoding='utf-8')
    payload = json.dumps({'id': cid, 'file_path': str(out_file), 'replace': True}).encode('utf-8')
    api_url = 'http://' + '127.0.0.1' + ':8080/corpus/import'
    api_req = urllib.request.Request(api_url, data=payload, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(api_req, timeout=300) as resp:
            print(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print(f'Server error {e.code}:', e.read().decode('utf-8', errors='ignore'))

if __name__ == '__main__':
    targets = sys.argv[1:] or ['suntzu', 'douglass', 'socrates', 'gandhi']
    for cid in targets:
        if cid in BOOKS:
            fetch_and_import(cid, BOOKS[cid][0])
        else:
            print(f'Unknown id: {cid}. Available: {list(BOOKS.keys())}')

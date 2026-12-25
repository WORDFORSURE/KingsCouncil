from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importer import import_corpus
from tts_component import KokoroSynthesizer
import threading
from sessions import get_history, save_turn
from tools import add_goal, list_goals, format_goals_context, ddg_live_search
import json, math, pathlib, sqlite3, traceback, urllib.request

OLLAMA_URL = 'http://127.0.0.1:11434'
COUNSELORS_PATH = pathlib.Path('backend/counselors.json')
USER_NAME = 'Scotty'

def ollama_post(endpoint: str, payload: dict) -> dict:
    req = urllib.request.Request(f'{OLLAMA_URL}{endpoint}', data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode('utf-8'))

def retrieve(db_path: str, q_vec: list[float], k: int = 2) -> list[str]:
    p = pathlib.Path(db_path)
    if not p.exists():
        return []
    conn = sqlite3.connect(p)
    rows = conn.execute('SELECT text, embedding FROM chunks').fetchall()
    conn.close()
    na = math.sqrt(sum(x * x for x in q_vec))
    scored = []
    for txt, emb in rows:
        vec = json.loads(emb)
        nb = math.sqrt(sum(y * y for y in vec))
        sim = sum(x * y for x, y in zip(q_vec, vec)) / (na * nb) if na and nb else 0.0
        scored.append((sim, txt))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [txt for _, txt in scored[:k]]

tts = KokoroSynthesizer()
tts_lock = threading.Lock()

class CouncilHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, data: dict | list):
        body = json.dumps(data, indent=2).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/counselors':
            self._send(200, json.loads(COUNSELORS_PATH.read_text(encoding='utf-8-sig')))
        elif self.path == '/goals':
            self._send(200, list_goals())
        else:
            self._send(404, {'error': 'Not found'})

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length', 0))
            try:
                payload = json.loads(self.rfile.read(length).decode('utf-8-sig')) if length else {}
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send(400, {'error': 'Invalid JSON'})
                return
            if self.path == '/tts':
                text = payload.get('text', '') if isinstance(payload, dict) else ''
                if not isinstance(text, str) or not text.strip() or len(text) > 4000:
                    self._send(400, {'error': 'Invalid text'})
                    return

                counselor_id = payload.get('counselor_id')
                if 'counselor_id' in payload and (
                    not isinstance(counselor_id, str) or not counselor_id.strip()
                    or counselor_id == 'default'
                ):
                    self._send(400, {'error': 'Invalid counselor_id'})
                    return

                with tts_lock:
                    profiles = tts.load_profiles()
                    if counselor_id is not None and counselor_id not in profiles:
                        self._send(400, {'error': 'Unknown counselor_id'})
                        return
                    profile = profiles[counselor_id or 'default']
                    tts.initialize()
                    audio_path = tts.synthesize(text, profile['voice_id'],
                                                profile['language'], profile['speed'])
                    audio = pathlib.Path(audio_path).read_bytes()

                self.send_response(200)
                self.send_header('Content-Type', 'audio/wav')
                self.send_header('Content-Length', str(len(audio)))
                self.end_headers()
                self.wfile.write(audio)
                return

            elif self.path == '/corpus/import':
                res = import_corpus(COUNSELORS_PATH, payload)
                self._send(res['status'], res['body'])
            elif self.path == '/goals':
                updated = add_goal(payload.get('category', 'General'), payload.get('note', ''))
                self._send(200, updated)
            elif self.path == '/unlock':
                counselors = json.loads(COUNSELORS_PATH.read_text(encoding='utf-8-sig'))
                for c in counselors:
                    if c['id'] == payload.get('id'):
                        c['unlocked'] = True
                COUNSELORS_PATH.write_text(json.dumps(counselors, indent=2), encoding='utf-8')
                self._send(200, counselors)
            elif self.path == '/council/ask':
                q = payload.get('question', '')
                seats = payload.get('seats', [])
                model = payload.get('model', 'qwen3.5:4b')
                sid = payload.get('session_id', 'default')
                user_name = payload.get('user_name', USER_NAME)
                use_web = bool(payload.get('web_search', False))
                chief_id = payload.get('chief_id', 'christ')

                goals_ctx = format_goals_context()
                web_ctx = ddg_live_search(q) if use_web else ''
                past_thread = get_history(sid)
                save_turn(sid, 'user', user_name, q)

                cmap = {c['id']: c for c in json.loads(COUNSELORS_PATH.read_text(encoding='utf-8-sig'))}
                q_vec = ollama_post('/api/embeddings', {'model': 'nomic-embed-text', 'prompt': q})['embedding']
                active = [cmap[s] for s in seats if s in cmap and cmap[s].get('unlocked')]
                roster = '\n'.join(f"- {c['name']} ({c['era']}, {c.get('pronouns', 'he/him')}, address as {c.get('address_as', c['name'])})" for c in active)
                responses, history = [], ''
                for c in active:
                    cites = retrieve(c['db_path'], q_vec)
                    prompt = (
                        f"You are {c['name']}. You are advising {user_name} (the person seeking counsel).\n"
                        f"Other counselors seated at this table:\n{roster}\n\n"
                        f"Background context about {user_name} (ONLY mention if directly relevant to the question?do NOT force hardware/GPU details into unrelated topics):\n{goals_ctx or 'None.'}\n\n"
                        f"Live web context:\n{web_ctx or 'Not requested.'}\n\n"
                        f"Relevant excerpts from your own writings:\n{cites}\n\n"
                        f"Prior conversation history:\n{past_thread or 'New session.'}\n\n"
                        f"Current round so far:\n{history or 'You speak first.'}\n\n"
                        f"{user_name}'s plea/question: {q}\n\n"
                        f"Respond directly to {user_name} in character (3-5 sentences). Do NOT start your message with your own name, and do NOT confuse {user_name} with the other counselors."
                    )
                    reply = ollama_post('/api/generate', {'model': model, 'system': c['system_prompt'], 'prompt': prompt, 'stream': False, 'think': False}).get('response', '').strip()
                    responses.append({'id': c['id'], 'name': c['name'], 'reply': reply, 'citations': cites})
                    save_turn(sid, 'assistant', c.get('address_as', c['name']), reply)
                    history += f"{c.get('address_as', c['name'])}: {reply}\n\n"

                chief = None
                if payload.get('include_chief', True) and chief_id in cmap and cmap[chief_id].get('unlocked'):
                    cc = cmap[chief_id]
                    ccites = retrieve(cc['db_path'], q_vec)
                    king_rule = " Never address anyone other than God the Father as 'King'." if chief_id == 'christ' else ''
                    cprompt = (
                        f"You are {cc['name']}, serving as Chief of Staff and final arbiter for {user_name}.\n"
                        f"Counselors present:\n{roster}\n\n{user_name}'s goals:\n{goals_ctx or 'None listed.'}\n\n"
                        f"Your writings:\n{ccites}\n\nDeliberation:\n{history}\n{user_name}'s plea: {q}\n\n"
                        f"Address {user_name} directly, weigh the preceding counselors' arguments against your principles, and give a clear final verdict in 4-6 sentences.{king_rule}"
                    )
                    creply = ollama_post('/api/generate', {'model': model, 'system': cc['system_prompt'], 'prompt': cprompt, 'stream': False, 'think': False}).get('response', '').strip()
                    chief = {'id': cc['id'], 'name': f"{cc['name']} (Chief of Staff)", 'reply': creply, 'citations': ccites}
                    save_turn(sid, 'assistant', f"{cc['name']} (Chief of Staff)", creply)

                self._send(200, {'session_id': sid, 'web_context': web_ctx, 'responses': responses, 'chief_of_staff': chief})
            else:
                self._send(404, {'error': 'Not found'})
        except Exception as e:
            traceback.print_exc()
            self._send(500, {'error': str(e)})

ThreadingHTTPServer(('0.0.0.0', 8080), CouncilHandler).serve_forever()

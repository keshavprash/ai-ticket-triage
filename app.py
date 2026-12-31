from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, math, os, re, sqlite3

ROOT = Path(__file__).parent
DB = ROOT / 'tickets.db'
SAMPLES = [
    ('Cannot log in to my account', 'account'), ('Reset my password', 'account'),
    ('My profile is locked', 'account'), ('Two factor code does not work', 'account'),
    ('Payment failed on checkout', 'billing'), ('I need an invoice', 'billing'),
    ('Refund my subscription', 'billing'), ('My card was charged twice', 'billing'),
    ('The page crashes when I click save', 'technical'), ('API returns a server error', 'technical'),
    ('The dashboard is loading slowly', 'technical'), ('Upload is broken', 'technical'),
    ('How do I invite my team', 'general'), ('Where can I find documentation', 'general'),
    ('What are your opening hours', 'general'), ('How can I contact support', 'general')]
WORDS = defaultdict(Counter)
COUNTS = Counter()
VOCAB = set()

def tokens(text):
    return re.findall(r'[a-z0-9]+', text.lower())

for message, label in SAMPLES:
    terms = tokens(message)
    WORDS[label].update(terms)
    COUNTS[label] += 1
    VOCAB.update(terms)

def classify(message):
    scores = {}
    for label in COUNTS:
        score = math.log(COUNTS[label] / len(SAMPLES))
        total = sum(WORDS[label].values()) + len(VOCAB)
        for word in tokens(message):
            score += math.log((WORDS[label][word] + 1) / total)
        scores[label] = score
    best = max(scores, key=scores.get)
    scale = max(scores.values())
    probability = math.exp(scores[best] - scale) / sum(math.exp(v - scale) for v in scores.values())
    return best, round(probability, 4)

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY, message TEXT NOT NULL, category TEXT NOT NULL, confidence REAL NOT NULL, status TEXT NOT NULL DEFAULT "open", created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
    return db

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        size = int(self.headers.get('Content-Length', '0'))
        if size < 1 or size > 10000:
            raise ValueError('Invalid size')
        return json.loads(self.rfile.read(size))

    def do_GET(self):
        if self.path == '/':
            body = (ROOT / 'index.html').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/api/tickets':
            with connect() as db:
                self.reply(200, [dict(row) for row in db.execute('SELECT * FROM tickets ORDER BY id DESC')])
        else:
            self.reply(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path != '/api/tickets':
            return self.reply(404, {'error': 'Not found'})
        try:
            message = self.body().get('message', '').strip()
            if not 5 <= len(message) <= 2000:
                raise ValueError('Invalid message')
            category, confidence = classify(message)
            with connect() as db:
                cursor = db.execute('INSERT INTO tickets(message,category,confidence) VALUES(?,?,?)', (message, category, confidence))
                row = dict(db.execute('SELECT * FROM tickets WHERE id=?', (cursor.lastrowid,)).fetchone())
            self.reply(201, row)
        except (ValueError, TypeError, AttributeError):
            self.reply(400, {'error': 'Enter a valid message'})

    def do_PATCH(self):
        match = re.fullmatch(r'/api/tickets/(\d+)', self.path)
        if not match:
            return self.reply(404, {'error': 'Not found'})
        try:
            status = self.body().get('status')
            if status not in ('open', 'resolved'):
                raise ValueError('Invalid status')
            with connect() as db:
                cursor = db.execute('UPDATE tickets SET status=? WHERE id=?', (status, int(match[1])))
                if not cursor.rowcount:
                    return self.reply(404, {'error': 'Ticket not found'})
                row = dict(db.execute('SELECT * FROM tickets WHERE id=?', (int(match[1]),)).fetchone())
            self.reply(200, row)
        except (ValueError, TypeError, AttributeError):
            self.reply(400, {'error': 'Invalid request'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8000'))
    print(f'http://localhost:{port}')
    ThreadingHTTPServer((os.environ.get('HOST', '127.0.0.1'), port), Handler).serve_forever()

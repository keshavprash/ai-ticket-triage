from pathlib import Path
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

DB = Path(__file__).with_name('tickets.db')
app = FastAPI(title='AI Ticket Triage')
samples = [
 ('Cannot log in to my account', 'account'), ('Reset my password', 'account'),
 ('My profile is locked', 'account'), ('Two factor code does not work', 'account'),
 ('Payment failed on checkout', 'billing'), ('I need an invoice', 'billing'),
 ('Refund my subscription', 'billing'), ('My card was charged twice', 'billing'),
 ('The page crashes when I click save', 'technical'), ('API returns a server error', 'technical'),
 ('The dashboard is loading slowly', 'technical'), ('Upload is broken', 'technical'),
 ('How do I invite my team', 'general'), ('Where can I find documentation', 'general'),
 ('What are your opening hours', 'general'), ('How can I contact support', 'general')]
vectorizer = TfidfVectorizer(ngram_range=(1, 2))
model = MultinomialNB().fit(vectorizer.fit_transform([x[0] for x in samples]), [x[1] for x in samples])

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY, message TEXT NOT NULL, category TEXT NOT NULL, confidence REAL NOT NULL, status TEXT NOT NULL DEFAULT "open", created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
    return db

class Ticket(BaseModel):
    message: str = Field(min_length=5, max_length=2000)

class Update(BaseModel):
    status: str

@app.get('/')
def home():
    return FileResponse(Path(__file__).with_name('index.html'))

@app.get('/api/tickets')
def list_tickets():
    with connect() as db:
        return [dict(row) for row in db.execute('SELECT * FROM tickets ORDER BY id DESC')]

@app.post('/api/tickets', status_code=201)
def create_ticket(ticket: Ticket):
    features = vectorizer.transform([ticket.message])
    category = str(model.predict(features)[0])
    confidence = float(max(model.predict_proba(features)[0]))
    with connect() as db:
        cursor = db.execute('INSERT INTO tickets(message,category,confidence) VALUES(?,?,?)', (ticket.message, category, confidence))
        return dict(db.execute('SELECT * FROM tickets WHERE id=?', (cursor.lastrowid,)).fetchone())

@app.patch('/api/tickets/{ticket_id}')
def update_ticket(ticket_id: int, update: Update):
    if update.status not in ('open', 'resolved'):
        raise HTTPException(400, 'Invalid status')
    with connect() as db:
        cursor = db.execute('UPDATE tickets SET status=? WHERE id=?', (update.status, ticket_id))
        if not cursor.rowcount:
            raise HTTPException(404, 'Ticket not found')
        return dict(db.execute('SELECT * FROM tickets WHERE id=?', (ticket_id,)).fetchone())

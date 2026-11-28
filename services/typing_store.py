"""SQLite-backed typing attempts. Existing users are never overwritten."""
import json
import random
import secrets
import sqlite3
import time
from contextlib import closing
from services.typing_engine import TypingEngine, TypingError

PASSAGES = {
    'beginner': (
        'The quick brown fox jumps over the lazy dog. Practice a little every day. Good habits make learning easier.',
        'Read the words slowly and type each letter with care. Keep your hands relaxed and look at the screen.',
        'A quiet room helps you focus. Sit up straight and take a short break when you need one.'),
    'intermediate': (
        'Please review the attached report before Friday, and send your comments to the team. Accuracy matters when recording names and dates.',
        'The office opens at 8:00 a.m. Students should organize their files, label each folder, and check every entry.',
        'Effective communication requires clear sentences, correct punctuation, and attention to detail.'),
    'advanced': (
        'Invoice #A-204: verify the quantity (15 units), unit price (PHP 245.50), and total before submitting the transaction.',
        'Subject: Quarterly Report — Please reconcile entries dated 2026-11-28; flag discrepancies greater than 2.5% for review.',
        'Contact records must include a valid email (example@sample.test), department code, and updated status: active/inactive.')}
DURATIONS = (15, 30, 60, 120)

class TypingStore:
    def __init__(self, path, clock=time.time):
        self._path = path
        self._clock = clock
        self._engine = TypingEngine()
        with closing(self._connect()) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS typing_sessions (
                id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                level TEXT NOT NULL, mode TEXT NOT NULL, duration INTEGER NOT NULL,
                passage TEXT NOT NULL, started REAL NOT NULL, finished INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY, session_id TEXT NOT NULL UNIQUE REFERENCES typing_sessions(id),
                user_id INTEGER NOT NULL REFERENCES users(id), level TEXT NOT NULL, mode TEXT NOT NULL,
                duration INTEGER NOT NULL, seconds REAL NOT NULL, wpm REAL NOT NULL, gross_wpm REAL NOT NULL,
                accuracy REAL NOT NULL, correct INTEGER NOT NULL, incorrect INTEGER NOT NULL,
                total INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS character_errors (
                result_id INTEGER NOT NULL REFERENCES test_results(id) ON DELETE CASCADE,
                character TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(result_id,character));
            CREATE INDEX IF NOT EXISTS results_user ON test_results(user_id,id);
            ''')
    def _connect(self):
        db = sqlite3.connect(self._path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        return db
    def start(self, user_id, level, mode, duration):
        if not isinstance(level, str) or level not in PASSAGES:
            raise TypingError('Choose a valid difficulty.')
        if mode not in ('timed','practice'):
            raise TypingError('Choose a valid test mode.')
        if type(duration) is not int or (mode == 'timed' and duration not in DURATIONS) or (mode == 'practice' and duration != 0):
            raise TypingError('Choose a valid test duration.')
        parts = list(PASSAGES[level]); random.shuffle(parts)
        passage = ' '.join(parts * (10 if mode == 'timed' else 1))
        token = secrets.token_urlsafe(24)
        with closing(self._connect()) as db, db:
            db.execute('INSERT INTO typing_sessions(id,user_id,level,mode,duration,passage,started) VALUES(?,?,?,?,?,?,?)',
                       (token,user_id,level,mode,duration,passage,self._clock()))
        return {'id': token,'passage': passage,'duration': duration,'mode': mode,'level': level}
    def finish(self, user_id, token, typed):
        if not isinstance(token,str) or not isinstance(typed,str):
            raise TypingError('Invalid submission.')
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM typing_sessions WHERE id=? AND user_id=?',(token,user_id)).fetchone()
            if row is None:
                raise LookupError('Typing session not found.')
            if row['finished']:
                raise FileExistsError('This session was already submitted.')
            elapsed = self._clock() - row['started']
            if elapsed < 1:
                raise TypingError('Wait at least one second before submitting.')
            duration = row['duration']
            if row['mode'] == 'timed':
                if elapsed > duration + 15:
                    raise TypingError('Test expired. Start a new test.')
                if elapsed < duration and len(typed) < len(row['passage']):
                    raise TypingError('Timed test is still running.')
                elapsed = min(elapsed,duration)
            elif elapsed > 3600:
                raise TypingError('Practice session expired. Start a new one.')
            result = self._engine.score(row['passage'],typed,elapsed)
            fields = ('seconds','wpm','gross_wpm','accuracy','correct','incorrect','total')
            cur = db.execute('''INSERT INTO test_results(session_id,user_id,level,mode,duration,seconds,wpm,gross_wpm,accuracy,correct,incorrect,total)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''', (token,user_id,row['level'],row['mode'],duration,*(result[k] for k in fields)))
            result['id'] = cur.lastrowid
            db.executemany('INSERT INTO character_errors(result_id,character,count) VALUES(?,?,?)',
                           [(cur.lastrowid,ch,count) for ch,count in result['errors'].items()])
            db.execute('UPDATE typing_sessions SET finished=1 WHERE id=?',(token,))
            return result
    def history(self, user_id):
        with closing(self._connect()) as db:
            return [dict(r) for r in db.execute('SELECT id,level,mode,duration,seconds,wpm,accuracy,created_at FROM test_results WHERE user_id=? ORDER BY id DESC LIMIT 50',(user_id,))]

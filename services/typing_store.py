"""SQLite-backed typing attempts. Existing users are never overwritten."""
import json
import random
import secrets
import sqlite3
import time
from contextlib import closing
from services.typing_engine import TypingEngine, TypingError
from pipeline.runner import execute

PASSAGES = {
    'beginner': (
        'The quick brown fox jumps over the lazy dog. Practice a little every day. Good habits make learning easier.',
        'Read the words slowly and type each letter with care. Keep your hands relaxed and look at the screen.',
        'A quiet room helps you focus. Sit up straight and take a short break when you need one.',
        'Pack your bag before class and check that you have a pen, a notebook, and your keys.',
        'Start with a simple goal. Type each word at a steady pace and try to make fewer mistakes.',
        'The garden has bright flowers and tall trees. Birds sing as the morning sun rises.',
        'Read a short story after lunch. Write down three ideas that you want to remember.'),
    'intermediate': (
        'Please review the attached report before Friday, and send your comments to the team. Accuracy matters when recording names and dates.',
        'The office opens at 8:00 a.m. Students should organize their files, label each folder, and check every entry.',
        'Effective communication requires clear sentences, correct punctuation, and attention to detail.',
        'Before the meeting begins, confirm the room number, prepare the agenda, and notify each participant.',
        'Students must submit their assignments on time. Review the instructions carefully before uploading any files.',
        'A reliable workflow includes planning, regular feedback, and a final review of the completed task.',
        'When organizing digital records, use consistent filenames and maintain a separate backup of important documents.'),
    'advanced': (
        'Invoice #A-204: verify the quantity (15 units), unit price (PHP 245.50), and total before submitting the transaction.',
        'Subject: Quarterly Report — Please reconcile entries dated 2026-11-28; flag discrepancies greater than 2.5% for review.',
        'Contact records must include a valid email (example@sample.test), department code, and updated status: active/inactive.',
        'Order #B-318: confirm 24 items at PHP 125.75 each; apply a 5% discount only after verifying eligibility.',
        'System notice: backup_02.zip was saved at 09:45; compare the checksum before deleting the temporary copy.',
        'Please review section 4.2 (Data Quality), then document any discrepancies in the audit_log.csv file.',
        'Meeting update — Room C-105, 14:30–15:15. Bring the revised budget (PHP 12,450.00) and the approval form.')}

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
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                status TEXT NOT NULL, stages TEXT NOT NULL, source TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE INDEX IF NOT EXISTS pipeline_user ON pipeline_runs(user_id,id);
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
        parts = random.sample(PASSAGES[level], 3)
        passage = ' '.join(parts * (10 if mode == 'timed' else 1))
        token = secrets.token_urlsafe(24)
        with closing(self._connect()) as db, db:
            db.execute('INSERT INTO typing_sessions(id,user_id,level,mode,duration,passage,started) VALUES(?,?,?,?,?,?,?)',
                       (token,user_id,level,mode,duration,passage,self._clock()))
        return {'id': token,'passage': passage,'duration': duration,'mode': mode,'level': level}
    def finish(self, user_id, token, typed, source='web'):
        stages = []
        try:
            with closing(self._connect()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                result = execute({'db':db,'user_id':user_id,'token':token,'typed':typed,
                                  'clock':self._clock,'engine':self._engine}, stages)
                self._log(db,user_id,'done',stages,source)
                return result
        except (TypingError, LookupError, FileExistsError):
            # The failed transaction was rolled back before recording the failure.
            with closing(self._connect()) as db, db:
                self._log(db,user_id,'failed',stages,source)
            raise

    @staticmethod
    def _log(db,user_id,status,stages,source):
        db.execute('INSERT INTO pipeline_runs(user_id,status,stages,source) VALUES(?,?,?,?)',
                   (user_id,status,json.dumps(stages),source))

    def last_pipeline(self,user_id):
        with closing(self._connect()) as db:
            row = db.execute('SELECT * FROM pipeline_runs WHERE user_id=? ORDER BY id DESC LIMIT 1',(user_id,)).fetchone()
            if row is None:
                return None
            data = dict(row)
            data['stages'] = json.loads(data['stages'])
            data.pop('user_id')
            return data

    def history(self, user_id):
        with closing(self._connect()) as db:
            return [dict(r) for r in db.execute('SELECT id,level,mode,duration,seconds,wpm,accuracy,created_at FROM test_results WHERE user_id=? ORDER BY id DESC LIMIT 50',(user_id,))]

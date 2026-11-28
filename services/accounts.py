"""Account storage, input validation and password verification."""
import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import closing
from models.user import User

class AccountError(ValueError):
    pass

class DuplicateEmail(AccountError):
    pass

class AccountStore:
    def __init__(self, path):
        self._path = path
        with closing(self._connect()) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','instructor')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')

    def _connect(self):
        db = sqlite3.connect(self._path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def _hash(password, salt=None):
        salt = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600_000).hex()
        return f'{salt}${digest}'

    @staticmethod
    def _user(row):
        return User(row['id'], row['name'], row['email'], row['role']) if row else None

    def register(self, name, email, password, role):
        name, email = name.strip(), email.strip().lower()
        if not 2 <= len(name) <= 100:
            raise AccountError('Enter a name with 2–100 characters.')
        if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            raise AccountError('Enter a valid email address.')
        if not 8 <= len(password) <= 128:
            raise AccountError('Password must contain 8–128 characters.')
        if role not in ('student', 'instructor'):
            raise AccountError('Choose a valid account role.')
        try:
            with closing(self._connect()) as db, db:
                cur = db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',
                                 (name, email, self._hash(password), role))
                return User(cur.lastrowid, name, email, role)
        except sqlite3.IntegrityError as exc:
            raise DuplicateEmail('An account with this email already exists.') from exc

    def get(self, user_id):
        with closing(self._connect()) as db:
            return self._user(db.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone())

    def authenticate(self, email, password):
        if len(email) > 254 or len(password) > 128:
            return None
        with closing(self._connect()) as db:
            row = db.execute('SELECT * FROM users WHERE email=?', (email.strip().lower(),)).fetchone()
        if row is None:
            self._hash(password, '00'*16)  # avoid a fast missing-account path
            return None
        salt = row['password_hash'].split('$', 1)[0]
        return self._user(row) if hmac.compare_digest(self._hash(password, salt), row['password_hash']) else None

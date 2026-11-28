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
            db.execute('BEGIN IMMEDIATE')
            db.execute('''CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','instructor')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
            # Upgrade existing databases without replacing accounts or their IDs.
            columns = {row['name'] for row in db.execute('PRAGMA table_info(users)')}
            for name, definition in (('nickname', "TEXT NOT NULL DEFAULT ''"),
                                     ('bio', "TEXT NOT NULL DEFAULT ''"),
                                     ('auth_version', 'INTEGER NOT NULL DEFAULT 0')):
                if name not in columns:
                    db.execute(f'ALTER TABLE users ADD COLUMN {name} {definition}')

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
        return User(row['id'], row['name'], row['email'], row['role'], row['nickname'], row['bio'], row['auth_version']) if row else None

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

    def update_profile(self, user_id, name, nickname, bio):
        if not all(isinstance(value, str) for value in (name, nickname, bio)):
            raise AccountError('Profile fields must be text.')
        name, nickname, bio = name.strip(), nickname.strip(), bio.strip()
        if not 2 <= len(name) <= 100:
            raise AccountError('Enter a name with 2–100 characters.')
        if len(nickname) > 40 or len(bio) > 300:
            raise AccountError('Nickname: maximum 40 characters; bio: maximum 300 characters.')
        with closing(self._connect()) as db, db:
            changed = db.execute('UPDATE users SET name=?, nickname=?, bio=? WHERE id=?',
                                 (name, nickname, bio, user_id)).rowcount
            if changed != 1:
                raise AccountError('Account not found.')
        return self.get(user_id)

    def change_password(self, user_id, current, new, confirm):
        if not all(isinstance(value, str) for value in (current, new, confirm)):
            raise AccountError('Passwords must be text.')
        if new != confirm:
            raise AccountError('New passwords do not match.')
        if not 8 <= len(new) <= 128:
            raise AccountError('Password must contain 8–128 characters.')
        if not 1 <= len(current) <= 128:
            raise AccountError('Current password is incorrect.')
        with closing(self._connect()) as db, db:
            row = db.execute('SELECT password_hash FROM users WHERE id=?', (user_id,)).fetchone()
            if row is None:
                raise AccountError('Account not found.')
            old_hash = row['password_hash']
            if not hmac.compare_digest(self._hash(current, old_hash.split('$', 1)[0]), old_hash):
                raise AccountError('Current password is incorrect.')
            if current == new:
                raise AccountError('Choose a different new password.')
            # Compare-and-update prevents overwriting a simultaneous password change.
            changed = db.execute('UPDATE users SET password_hash=?, auth_version=auth_version+1 WHERE id=? AND password_hash=?',
                                 (self._hash(new), user_id, old_hash)).rowcount
            if changed != 1:
                raise AccountError('Password changed elsewhere. Log in again.')
        return self.get(user_id)

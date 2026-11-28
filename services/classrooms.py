"""Class membership and comparable typing rankings, scoped to the signed-in user."""
import re
import secrets
import sqlite3
from contextlib import closing, contextmanager
from services.typing_store import PASSAGES, DURATIONS

class ClassroomError(ValueError):
    pass

class ClassroomForbidden(PermissionError):
    pass

class ClassroomMissing(LookupError):
    pass

class ClassroomConflict(ClassroomError):
    pass

class ClassroomStore:
    def __init__(self, path):
        self._path = path
        with self._db() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY, instructor_id INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL, code TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS class_members (
                class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
                student_id INTEGER NOT NULL REFERENCES users(id),
                joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(class_id, student_id));
            CREATE INDEX IF NOT EXISTS class_member_student ON class_members(student_id);
            CREATE INDEX IF NOT EXISTS class_instructor ON classes(instructor_id);''')

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self._path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
            yield db

    @staticmethod
    def _role(db, user_id, expected=None):
        row = db.execute('SELECT role FROM users WHERE id=?', (user_id,)).fetchone()
        if not row or (expected and row['role'] != expected):
            raise ClassroomForbidden('You do not have permission for this action.')
        return row['role']

    @staticmethod
    def _name(name):
        if not isinstance(name, str):
            raise ClassroomError('Enter a class name.')
        name = ' '.join(name.split())
        if not 2 <= len(name) <= 80:
            raise ClassroomError('Class name must contain 2–80 characters.')
        return name

    def _access(self, db, user_id, class_id, owner_only=False):
        role = self._role(db, user_id)
        row = db.execute('SELECT * FROM classes WHERE id=?', (class_id,)).fetchone()
        if not row:
            raise ClassroomMissing('Class not found.')
        if role == 'instructor' and row['instructor_id'] == user_id:
            return row
        if not owner_only and role == 'student' and db.execute('SELECT 1 FROM class_members WHERE class_id=? AND student_id=?', (class_id,user_id)).fetchone():
            return row
        raise ClassroomForbidden('You do not have access to this class.')

    def list(self, user_id):
        with self._db() as db:
            role = self._role(db, user_id)
            clause = 'c.instructor_id=?' if role == 'instructor' else 'EXISTS (SELECT 1 FROM class_members m WHERE m.class_id=c.id AND m.student_id=?)'
            rows = db.execute('SELECT c.id,c.name,c.code,u.name AS instructor, (SELECT COUNT(*) FROM class_members m WHERE m.class_id=c.id) AS member_count FROM classes c JOIN users u ON u.id=c.instructor_id WHERE '+clause+' ORDER BY c.id DESC',(user_id,))
            results = [dict(row) for row in rows]
            if role == 'student':
                for item in results:
                    item.pop('code')
            return results

    def create(self, user_id, name):
        name = self._name(name)
        with self._db() as db:
            self._role(db,user_id,'instructor')
            for _ in range(10):
                code = secrets.token_hex(4).upper()
                try:
                    cur = db.execute('INSERT INTO classes(instructor_id,name,code) VALUES(?,?,?)',(user_id,name,code))
                    return {'id':cur.lastrowid,'name':name,'code':code}
                except sqlite3.IntegrityError:
                    continue
            raise ClassroomConflict('Unable to generate a unique code. Try again.')

    def join(self,user_id,code):
        if not isinstance(code,str) or not re.fullmatch(r'[A-F0-9]{8}',code.strip().upper()):
            raise ClassroomError('Enter an eight-character class code.')
        with self._db() as db:
            self._role(db,user_id,'student')
            row = db.execute('SELECT id,name FROM classes WHERE code=?',(code.strip().upper(),)).fetchone()
            if not row:
                raise ClassroomMissing('Class code not found.')
            try:
                db.execute('INSERT INTO class_members(class_id,student_id) VALUES(?,?)',(row['id'],user_id))
            except sqlite3.IntegrityError as exc:
                raise ClassroomConflict('You already belong to this class.') from exc
            return dict(row)

    def rename(self,user_id,class_id,name):
        name=self._name(name)
        with self._db() as db:
            row=self._access(db,user_id,class_id,owner_only=True)
            db.execute('UPDATE classes SET name=? WHERE id=?',(name,class_id))
            return {'id':class_id,'name':name,'code':row['code']}

    def delete(self,user_id,class_id):
        with self._db() as db:
            self._access(db,user_id,class_id,owner_only=True)
            db.execute('DELETE FROM classes WHERE id=?',(class_id,))

    def leave(self,user_id,class_id):
        with self._db() as db:
            self._role(db,user_id,'student')
            self._access(db,user_id,class_id)
            db.execute('DELETE FROM class_members WHERE class_id=? AND student_id=?',(class_id,user_id))

    def members(self,user_id,class_id):
        with self._db() as db:
            self._access(db,user_id,class_id,owner_only=True)
            rows=db.execute('''SELECT u.id,u.name,m.joined_at,COUNT(r.id) AS tests,
                ROUND(AVG(r.wpm),2) AS average_wpm,ROUND(AVG(r.accuracy),2) AS average_accuracy
                FROM class_members m JOIN users u ON u.id=m.student_id
                LEFT JOIN test_results r ON r.user_id=u.id AND r.mode='timed'
                WHERE m.class_id=? GROUP BY u.id,u.name,m.joined_at ORDER BY u.name,u.id''',(class_id,))
            return [dict(row) for row in rows]

    def leaderboard(self,user_id,class_id,level,duration):
        if not isinstance(level,str) or level not in PASSAGES or type(duration) is not int or duration not in DURATIONS:
            raise ClassroomError('Choose a valid level and test duration.')
        with self._db() as db:
            self._access(db,user_id,class_id)
            rows=db.execute('''SELECT u.id AS student_id,u.name,r.wpm,r.accuracy,r.id AS result_id
                FROM class_members m JOIN users u ON u.id=m.student_id
                JOIN test_results r ON r.user_id=u.id
                WHERE m.class_id=? AND r.level=? AND r.duration=? AND r.mode='timed' AND r.total>0
                ORDER BY r.wpm DESC,r.accuracy DESC,r.id ASC,u.id ASC''',(class_id,level,duration))
            seen=set(); ranks=[]
            for row in rows:
                if row['student_id'] in seen:
                    continue
                seen.add(row['student_id'])
                ranks.append({'rank':len(ranks)+1,**dict(row)})
            return ranks

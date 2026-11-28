"""Explicit demo-only seed. Existing non-seed users and records are never edited."""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import sys

from pipeline.runner import execute
from services.accounts import AccountStore
from services.classrooms import ClassroomStore
from services.typing_engine import TypingEngine
from services.typing_store import PASSAGES, TypingStore

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / 'instance' / 'typemaster.db'
TABLES = ('users', 'classes', 'class_members', 'typing_sessions', 'test_results',
          'character_errors', 'pipeline_runs', 'seed_accounts')
FIRST = ('Ari', 'Lina', 'Nico', 'Mira', 'Toni', 'Rina', 'Enzo', 'Lia', 'Jules', 'Nia',
         'Ivo', 'Tala', 'Cleo', 'Milo', 'Sela', 'Dani', 'Kian', 'Raya', 'Noel', 'Vera')
LAST = ('Avelan', 'Beralis', 'Corven', 'Dalisan', 'Elarin', 'Faron', 'Gaviel', 'Helora',
        'Iveran', 'Jovalis', 'Kelora', 'Lunari', 'Maviel', 'Neralis', 'Orven', 'Pavira',
        'Queral', 'Raveli', 'Seloran', 'Taviel')


class SeedConflict(ValueError):
    """Reserved demo identity or session collides with unrelated data."""


def sample_email(role, number):
    return f'sample.{role}{number:02d}@typemaster.test'


def sample_password(role, number):
    # Intentionally published demo credentials, never suitable for real accounts.
    return f'Sample{role.title()}{number:02d}!'


def _account(db, role, number):
    key = f'{role}-{number:02d}'
    email = sample_email(role, number)
    row = db.execute('SELECT u.id,u.role,u.email FROM seed_accounts s JOIN users u ON u.id=s.user_id WHERE s.seed_key=?', (key,)).fetchone()
    if row:
        if row['role'] != role or row['email'] != email:
            raise SeedConflict(f'Unexpected identity for {key}; no sample changes committed.')
        return row['id']
    if db.execute('SELECT 1 FROM users WHERE email=?', (email,)).fetchone():
        raise SeedConflict(f'Reserved sample email already exists: {email}. No sample changes committed.')
    label = f'Sample {FIRST[number-1]} {LAST[(number-1 + (7 if role == "instructor" else 0)) % 20]}'
    hashed = AccountStore._hash(sample_password(role, number))
    cur = db.execute('INSERT INTO users(name,email,password_hash,role,nickname,bio) VALUES(?,?,?,?,?,?)',
                     (label,email,hashed,role,FIRST[number-1], 'Fictitious demo account for TypeMaster.'))
    db.execute('INSERT INTO seed_accounts(seed_key,user_id) VALUES(?,?)', (key,cur.lastrowid))
    return cur.lastrowid


def _class(db, instructor, number):
    code = hashlib.sha256(f'typemaster-seed-v1-class-{number}'.encode()).hexdigest()[:8].upper()
    row = db.execute('SELECT id,instructor_id FROM classes WHERE code=?',(code,)).fetchone()
    if row:
        if row['instructor_id'] != instructor:
            raise SeedConflict(f'Reserved class code collision: {code}. No sample changes committed.')
        return row['id']
    return db.execute('INSERT INTO classes(instructor_id,name,code) VALUES(?,?,?)',
                      (instructor,f'Sample Typing Class {number:02d}',code)).lastrowid


def _attempt(db, uid, number, index, now):
    token = f'seed-v1-student-{number:02d}-attempt-{index:02d}'
    existing = db.execute('SELECT user_id,finished FROM typing_sessions WHERE id=?',(token,)).fetchone()
    if existing:
        if existing['user_id'] != uid or not existing['finished'] or not db.execute('SELECT 1 FROM test_results WHERE session_id=? AND user_id=?',(token,uid)).fetchone():
            raise SeedConflict(f'Unexpected reserved session {token}. No sample changes committed.')
        return False
    settings = (('beginner',30),('intermediate',60),('advanced',15),('beginner',30),('beginner',120),('intermediate',30))
    level,duration = settings[index]
    rng = random.Random(27100 + number*100 + index)
    passage = ' '.join(rng.sample(PASSAGES[level],3)*10)
    target_wpm = 22 + number*1.3 + index*2.5 + rng.uniform(-4,4)
    total = max(10, min(len(passage)-1, round(target_wpm*duration/12)))
    typed = list(passage[:total])
    # Substitute a few final characters, preserving typed length and positional scoring.
    error_count = max(1,round(total*rng.uniform(.02,.10)))
    for pos in rng.sample(range(total),error_count):
        typed[pos] = 'x' if typed[pos] != 'x' else 'z'
    end = now - timedelta(days=6-index,minutes=number)
    timestamp = end.strftime('%Y-%m-%d %H:%M:%S')
    started = end.timestamp()-duration
    db.execute('INSERT INTO typing_sessions(id,user_id,level,mode,duration,passage,started) VALUES(?,?,?,?,?,?,?)',
               (token,uid,level,'timed',duration,passage,started))
    stages=[]
    result=execute({'db':db,'user_id':uid,'token':token,'typed':''.join(typed),
                    'clock':lambda:started+duration,'engine':TypingEngine()},stages)
    db.execute('UPDATE test_results SET created_at=? WHERE id=?',(timestamp,result['id']))
    db.execute('INSERT INTO pipeline_runs(user_id,status,stages,source,created_at) VALUES(?,?,?,?,?)',
               (uid,'done',json.dumps(stages),'seed-simulated',timestamp))
    return True


def seed(path=DEFAULT_DB):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    AccountStore(str(path)); TypingStore(str(path)); ClassroomStore(str(path))
    with closing(sqlite3.connect(path,timeout=30)) as db, db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS seed_accounts (seed_key TEXT PRIMARY KEY,user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE)')
        students=[_account(db,'student',n) for n in range(1,21)]
        instructors=[_account(db,'instructor',n) for n in range(1,21)]
        classes=[_class(db,uid,n) for n,uid in enumerate(instructors,1)]
        # First sample instructor can compare all 20 students. Others have one each.
        memberships={(classes[0],uid) for uid in students}
        memberships.update((cid,students[i]) for i,cid in enumerate(classes[1:],1))
        db.executemany('INSERT INTO class_members(class_id,student_id) VALUES(?,?) ON CONFLICT(class_id,student_id) DO NOTHING',sorted(memberships))
        now=datetime.now(timezone.utc)
        created=sum(_attempt(db,uid,n,i,now) for n,uid in enumerate(students,1) for i in range(6))
        totals={table:db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in TABLES}
        role_counts=dict(db.execute('SELECT u.role,COUNT(*) FROM seed_accounts s JOIN users u ON u.id=s.user_id GROUP BY u.role').fetchall())
        return {'database':str(path.resolve()),'sample_users':role_counts,'new_sample_attempts':created,
                'total_rows_in_database':totals,'passage_bank':sum(map(len,PASSAGES.values())),
                'simulation':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,default=DEFAULT_DB,help='SQLite file (default: instance/typemaster.db)')
    args=parser.parse_args()
    try:
        report=seed(args.database)
    except (SeedConflict,sqlite3.Error) as exc:
        print(f'Seed failed: {exc}',file=sys.stderr)
        return 1
    print(json.dumps(report,indent=2))
    print('Demo student: '+sample_email('student',1)+' / '+sample_password('student',1))
    print('Demo instructor: '+sample_email('instructor',1)+' / '+sample_password('instructor',1))
    return 0


if __name__=='__main__':
    raise SystemExit(main())

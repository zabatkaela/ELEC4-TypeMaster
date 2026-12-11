"""Optional, idempotent monthly demo data for reserved fictional seed accounts only."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from pipeline.runner import execute
from services.typing_engine import TypingEngine
from services.typing_store import PASSAGES
from scripts.seed import DEFAULT_DB, sample_email, SeedConflict


def seed_monthly(path=DEFAULT_DB, now=None):
    now=now or datetime.now(timezone.utc)
    start=now.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    previous=(start-timedelta(days=1)).replace(day=1)
    count=0
    with closing(sqlite3.connect(path,timeout=30)) as db, db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        for number in range(1,21):
            row=db.execute('SELECT u.id,u.email,u.role FROM seed_accounts s JOIN users u ON u.id=s.user_id WHERE s.seed_key=?',(f'student-{number:02d}',)).fetchone()
            if row is None or row['email']!=sample_email('student',number) or row['role']!='student':
                raise SeedConflict('Run the normal sample seed first; monthly sample identity not found.')
            uid=row['id']
            for end in (previous+timedelta(days=14,hours=12), now):
                month=end.strftime('%Y-%m')
                token=f'seed-monthly-v2-{month}-{number:02d}'
                existing=db.execute('SELECT user_id,finished FROM typing_sessions WHERE id=?',(token,)).fetchone()
                if existing:
                    if existing['user_id']!=uid or not existing['finished'] or not db.execute('SELECT 1 FROM test_results WHERE session_id=? AND user_id=?',(token,uid)).fetchone():
                        raise SeedConflict('Unexpected monthly demo session; no changes committed.')
                    continue
                # Absolute month parity makes later runs consistent across month boundaries.
                high=(end.year*12+end.month+number)%2==0
                correct=round((36+number*0.8+(12 if high else -8))*30/12)
                passage=' '.join(PASSAGES['beginner']*10)
                typed=passage[:correct]+'x' if passage[correct]!='x' else passage[:correct]+'z'
                started=end.timestamp()-30
                timestamp=end.strftime('%Y-%m-%d %H:%M:%S')
                db.execute('INSERT INTO typing_sessions(id,user_id,level,mode,duration,passage,started) VALUES(?,?,?,?,?,?,?)',(token,uid,'beginner','timed',30,passage,started))
                stages=[]
                result=execute({'db':db,'user_id':uid,'token':token,'typed':typed,'clock':lambda:started+30,'engine':TypingEngine()},stages)
                db.execute('UPDATE test_results SET created_at=? WHERE id=?',(timestamp,result['id']))
                db.execute('INSERT INTO pipeline_runs(user_id,status,stages,source,created_at) VALUES(?,?,?,?,?)',(uid,'done',json.dumps(stages),'seed-monthly-simulated',timestamp))
                count+=1
    return count


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,default=DEFAULT_DB)
    args=parser.parse_args()
    print(json.dumps({'simulation':True,'new_monthly_attempts':seed_monthly(args.database)},indent=2))

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from scripts.seed import seed, sample_email, sample_password, SeedConflict
from services.accounts import AccountStore
from services.classrooms import ClassroomStore
from services.dashboard import DashboardStore
from services.typing_store import PASSAGES, TypingStore


class TestSeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / 'seed.db'
        accounts = AccountStore(str(cls.path))
        cls.original = accounts.register('Existing Student','existing@example.test','Existing123!','student')
        clock = [1000]
        store = TypingStore(str(cls.path),clock=lambda:clock[0])
        session = store.start(cls.original.id,'beginner','timed',30)
        clock[0] += 30
        store.finish(cls.original.id,session['id'],session['passage'][:50])
        cls.first = seed(cls.path)
        cls.second = seed(cls.path)

    def test_counts_and_passages(self):
        self.assertEqual(self.first['sample_users'], {'student':20,'instructor':20})
        self.assertEqual(self.first['new_sample_attempts'],120)
        self.assertTrue(all(n>=20 for n in self.first['total_rows_in_database'].values()))
        self.assertEqual(sum(map(len,PASSAGES.values())),21)
        self.assertEqual(len(set(p for level in PASSAGES.values() for p in level)),21)

    def test_idempotent_preserves_existing(self):
        self.assertEqual(self.second['new_sample_attempts'],0)
        self.assertEqual(self.first['total_rows_in_database'],self.second['total_rows_in_database'])
        account=AccountStore(str(self.path)).authenticate('existing@example.test','Existing123!')
        self.assertEqual(account.id,self.original.id)
        self.assertEqual(len(TypingStore(str(self.path)).history(account.id)),1)

    def test_credentials_scores_and_class_scope(self):
        accounts=AccountStore(str(self.path))
        student=accounts.authenticate(sample_email('student',1),sample_password('student',1))
        instructor=accounts.authenticate(sample_email('instructor',1),sample_password('instructor',1))
        self.assertEqual(student.role,'student')
        self.assertEqual(instructor.role,'instructor')
        self.assertEqual(len(TypingStore(str(self.path)).history(student.id)),6)
        classroom=ClassroomStore(str(self.path))
        owned=classroom.list(instructor.id)[0]
        self.assertEqual(len(classroom.leaderboard(instructor.id,owned['id'],'beginner',30)),20)
        self.assertEqual(DashboardStore(str(self.path)).report(instructor.id)['summary']['students'],20)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertNotEqual(db.execute('SELECT password_hash FROM users WHERE id=?',(student.id,)).fetchone()[0],sample_password('student',1))
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM test_results WHERE correct+incorrect<>total OR accuracy<0 OR accuracy>100 OR wpm<0').fetchone()[0],0)
            for stages, in db.execute("SELECT stages FROM pipeline_runs WHERE source='seed-simulated'"):
                self.assertEqual(len(json.loads(stages)),6)
                self.assertTrue(all(s['status']=='done' for s in json.loads(stages)))

    def test_collision_rolls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'collision.db'
            accounts=AccountStore(str(path))
            accounts.register('Unrelated User',sample_email('student',2),'Existing123!','student')
            with self.assertRaises(SeedConflict):
                seed(path)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM users').fetchone()[0],1)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM test_results').fetchone()[0],0)

    def test_sample_emails_are_unique(self):
        emails = [
            sample_email(role, index)
            for role in ('student', 'instructor')
            for index in range(1, 21)
        ]

        self.assertEqual(len(emails), 40)
        self.assertEqual(len(set(emails)), 40)

    def test_sample_passwords_are_unique_and_at_least_8_characters(self):
        passwords = [
            sample_password(role, index)
            for role in ('student', 'instructor')
            for index in range(1, 21)
        ]

        self.assertEqual(len(passwords), 40)
        self.assertEqual(len(set(passwords)), 40)
        self.assertTrue(all(len(password) >= 8 for password in passwords))

if __name__=='__main__':
    unittest.main()

"""Profile persistence, validation and safe upgrade of older SQLite databases."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from services.accounts import AccountStore, AccountError


class TestProfile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'profile.db'
        self.store = AccountStore(self.path)
        self.student = self.store.register('Student One','one@example.test','password123','student')
        self.teacher = self.store.register('Teacher One','teacher@example.test','password123','instructor')

    def test_profile_both_roles_and_isolation(self):
        for user in (self.student, self.teacher):
            saved = self.store.update_profile(user.id, ' Updated Name ', ' Nick ', ' My bio ')
            self.assertEqual((saved.name,saved.nickname,saved.bio),('Updated Name','Nick','My bio'))
            self.assertEqual((saved.id,saved.email,saved.role),(user.id,user.email,user.role))
            self.assertEqual(AccountStore(self.path).get(user.id),saved)
            other = self.teacher if user == self.student else self.student
            if user == self.student:
                self.assertEqual(self.store.get(other.id),other)

    def test_profile_validation(self):
        for values in [('x','',''),('x'*101,'',''),('Valid','x'*41,''),('Valid','','x'*301),(None,'','')]:
            with self.subTest(values=values), self.assertRaises(AccountError):
                self.store.update_profile(self.student.id,*values)
        self.assertEqual(self.store.get(self.student.id),self.student)
        with self.assertRaises(AccountError):
            self.store.update_profile(999,'Valid','','')

    def test_profile_boundaries(self):
        result = self.store.update_profile(self.student.id,'x'*100,'y'*40,'z'*300)
        self.assertEqual((len(result.name),len(result.nickname),len(result.bio)),(100,40,300))
        self.assertEqual(self.store.update_profile(self.student.id,'Ok','','').bio,'')

    def test_change_password_and_hash(self):
        with closing(sqlite3.connect(self.path)) as db:
            before = db.execute('SELECT password_hash FROM users WHERE id=?',(self.student.id,)).fetchone()[0]
        result = self.store.change_password(self.student.id,'password123','newpass123','newpass123')
        self.assertEqual(result.auth_version,1)
        self.assertIsNone(self.store.authenticate(self.student.email,'password123'))
        self.assertEqual(self.store.authenticate(self.student.email,'newpass123'),result)
        self.assertIsNotNone(self.store.authenticate(self.teacher.email,'password123'))
        with closing(sqlite3.connect(self.path)) as db:
            after = db.execute('SELECT password_hash FROM users WHERE id=?',(self.student.id,)).fetchone()[0]
        self.assertNotEqual(before,after)
        self.assertNotIn('newpass123',after)

    def test_password_validation(self):
        for current,new,confirm in [('wrong','newpass123','newpass123'),('password123','short','short'),('password123','newpass123','different'),('password123','password123','password123')]:
            with self.subTest(current=current,new=new),self.assertRaises(AccountError):
                self.store.change_password(self.student.id,current,new,confirm)
        self.assertIsNotNone(self.store.authenticate(self.student.email,'password123'))
        self.assertEqual(self.store.get(self.student.id).auth_version,0)

    def test_legacy_migration_is_idempotent(self):
        legacy = self.path.with_name('legacy.db')
        digest = AccountStore._hash('oldpassword')
        with closing(sqlite3.connect(legacy)) as db,db:
            db.execute('CREATE TABLE users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
            db.execute('INSERT INTO users(id,name,email,password_hash,role) VALUES(?,?,?,?,?)',(7,'Old User','old@example.test',digest,'student'))
            db.execute('CREATE TABLE saved_records(user_id INTEGER)')
            db.execute('INSERT INTO saved_records VALUES(7)')
        store = AccountStore(legacy)
        user = store.authenticate('old@example.test','oldpassword')
        self.assertEqual((user.id,user.nickname,user.bio,user.auth_version),(7,'','',0))
        store.update_profile(7,'Old User','Old','Bio')
        self.assertEqual(AccountStore(legacy).get(7).nickname,'Old')
        with closing(sqlite3.connect(legacy)) as db:
            self.assertEqual(db.execute('SELECT user_id FROM saved_records').fetchone()[0],7)

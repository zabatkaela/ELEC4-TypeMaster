import tempfile
import unittest
from pathlib import Path
from services.accounts import AccountStore, AccountError, DuplicateEmail

class TestAccounts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = AccountStore(Path(self.tmp.name)/'test.db')

    def test_student_login(self):
        user = self.store.register('Demo Student',' DEMO@example.test ','password123','student')
        self.assertEqual(self.store.authenticate('demo@example.test','password123'), user)
        self.assertIsNone(self.store.authenticate('demo@example.test','wrong'))

    def test_instructor(self):
        user = self.store.register('Demo Teacher','teacher@example.test','password123','instructor')
        self.assertEqual(self.store.get(user.id).role, 'instructor')

    def test_invalid_email_role_password(self):
        for email, password, role in [('bad','password123','student'),('a@b.test','short','student'),('a@b.test','password123','admin')]:
            with self.subTest(email=email,role=role), self.assertRaises(AccountError):
                self.store.register('Demo User',email,password,role)

    def test_duplicate(self):
        self.store.register('Demo User','a@b.test','password123','student')
        with self.assertRaises(DuplicateEmail):
            self.store.register('Other User','A@B.TEST','password123','instructor')

    def test_boundary_password(self):
        self.assertIsNotNone(self.store.register('Demo User','a@b.test','12345678','student'))

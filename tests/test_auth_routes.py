import tempfile
import unittest
from pathlib import Path
from app import create_app

class TestAuthRoutes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = create_app({'TESTING': True,'DATABASE':str(Path(tmp.name)/'test.db'),'SECRET_KEY':'test-only'})
        self.client = self.app.test_client()

    def post(self, path, **data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            data['csrf'] = session['csrf']
        return self.client.post(path, data=data)

    def test_signup_login_logout(self):
        response = self.post('/register', name='Demo Student',email='student@example.test',password='password123',confirm='password123',role='student')
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.post('/login',email='student@example.test',password='password123').status_code,302)
        self.assertEqual(self.client.get('/student').status_code,200)
        self.assertEqual(self.client.get('/instructor').status_code,403)
        self.assertEqual(self.post('/logout').status_code,302)
        self.assertEqual(self.client.get('/student').status_code,302)

    def test_csrf(self):
        self.assertEqual(self.client.post('/login',data={}).status_code,400)

    def test_password_mismatch(self):
        self.assertEqual(self.post('/register',name='Demo User',email='demo@example.test',password='password123',confirm='different',role='student').status_code,400)

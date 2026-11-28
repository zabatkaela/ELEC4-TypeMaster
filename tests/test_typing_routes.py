import tempfile
import unittest
from pathlib import Path
from app import create_app

class TestTypingRoutes(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.app=create_app({'TESTING':True,'DATABASE':str(Path(tmp.name)/'test.db'),'SECRET_KEY':'test-only'})
        self.client=self.app.test_client()
        self.user=self.app.extensions['accounts'].register('Student Demo','student@example.test','password123','student')
        self.now=1000
        self.app.extensions['typing']._clock=lambda:self.now
        self.client.get('/')
    def login(self,user=None):
        with self.client.session_transaction() as s: s['user_id']=(user or self.user).id
    def post(self,path,data):
        with self.client.session_transaction() as s: token=s['csrf']
        return self.client.post(path,json=data,headers={'X-CSRF-Token':token})
    def test_api_flow(self):
        self.login()
        self.assertEqual(self.client.get('/student/typing').status_code,200)
        s=self.post('/api/typing-sessions',{'level':'beginner','mode':'timed','duration':15})
        self.assertEqual(s.status_code,201)
        self.now+=15
        result=self.post('/api/typing-sessions/'+s.json['id']+'/result',{'typed':s.json['passage'][:5],'wpm':9999})
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json['wpm'],4)
        self.assertEqual(len(self.client.get('/api/test-results').json),1)
    def test_unauthenticated(self):
        self.assertEqual(self.client.get('/api/test-results').status_code,401)
    def test_instructor_forbidden(self):
        teacher=self.app.extensions['accounts'].register('Teacher Demo','teacher@example.test','password123','instructor')
        self.login(teacher)
        self.assertEqual(self.client.get('/api/test-results').status_code,403)
    def test_invalid_and_csrf(self):
        self.login()
        self.assertEqual(self.client.post('/api/typing-sessions',json={}).status_code,400)
        self.assertEqual(self.post('/api/typing-sessions',{'level':'bad'}).status_code,400)

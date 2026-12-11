import tempfile
import unittest
from pathlib import Path
from app import create_app


class TestProgressRoutes(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.app=create_app({'TESTING':True,'DATABASE':str(Path(tmp.name)/'progress.db'),'SECRET_KEY':'test-only'})
        self.client=self.app.test_client()
        accounts=self.app.extensions['accounts']
        self.student=accounts.register('Student One','one@example.test','password123','student')
        self.other=accounts.register('Student Two','two@example.test','password123','student')
        self.teacher=accounts.register('Teacher One','teacher@example.test','password123','instructor')
        self.now=1000
        store=self.app.extensions['typing'];store._clock=lambda:self.now
        s=store.start(self.student.id,'beginner','timed',30);self.now+=30
        store.finish(self.student.id,s['id'],s['passage'][:20])
        self.client.get('/')

    def login(self,user):
        with self.client.session_transaction() as session:session['user_id']=user.id

    def test_page_and_chart(self):
        self.login(self.student)
        page=self.client.get('/student/progress')
        self.assertEqual(page.status_code,200)
        self.assertIn(b'Your typing progress',page.data)
        chart=self.client.get('/student/progress/charts/wpm.png')
        self.assertEqual(chart.status_code,200)
        self.assertEqual(chart.mimetype,'image/png')
        self.assertIn('no-store',chart.headers['Cache-Control'])
        self.assertEqual(self.client.get('/student/progress/charts/unknown.png').status_code,404)

    def test_api_filters_and_isolation(self):
        self.login(self.student)
        self.assertEqual(self.client.get('/api/progress?duration=30').json['summary']['count'],1)
        self.assertEqual(self.client.get('/api/progress?duration=15').json['summary']['count'],0)
        self.assertEqual(self.client.get('/api/progress?mode=bad').status_code,400)
        self.login(self.other)
        self.assertEqual(self.client.get('/api/progress?user_id='+str(self.student.id)).json['summary']['count'],0)

    def test_access(self):
        self.assertEqual(self.client.get('/api/progress').status_code,401)
        self.assertEqual(self.client.get('/student/progress').status_code,302)
        self.login(self.teacher)
        self.assertEqual(self.client.get('/api/progress').status_code,403)
        self.assertEqual(self.client.get('/student/progress').status_code,403)
        self.assertEqual(self.client.get('/student/progress/charts/errors.png').status_code,403)

    def test_coaching_page_and_privacy(self):
        self.login(self.student)
        self.assertIn(b'Keyboard error heatmap',self.client.get('/student/progress').data)
        self.assertTrue(self.client.get('/api/progress').json['coaching']['has_attempts'])
        self.login(self.other)
        self.assertFalse(self.client.get('/api/progress').json['coaching']['has_attempts'])
        self.assertEqual(self.client.get('/api/progress').json['coaching']['focus'],[])

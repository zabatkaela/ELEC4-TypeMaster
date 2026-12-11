import tempfile
import unittest
from pathlib import Path
from app import create_app

class TestClassroomRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(tmp.cleanup)
        cls.app=create_app({'TESTING':True,'DATABASE':str(Path(tmp.name)/'test.db'),'SECRET_KEY':'test-only'})
        a=cls.app.extensions['accounts']
        cls.teacher=a.register('Teacher Demo','teacher@example.test','password123','instructor')
        cls.student=a.register('Student Demo','student@example.test','password123','student')
        cls.other=a.register('Other Teacher','other@example.test','password123','instructor')
    def setUp(self):
        self.client=self.app.test_client();self.client.get('/')
    def login(self,user):
        with self.client.session_transaction() as s:s['user_id']=user.id
    def call(self,method,path,data=None):
        with self.client.session_transaction() as s:token=s['csrf']
        return self.client.open(path,method=method,json={} if data is None else data,headers={'X-CSRF-Token':token})
    def test_class_flow(self):
        self.login(self.teacher)
        self.assertEqual(self.client.get('/classes').status_code,200)
        response=self.call('POST','/api/classes',{'name':'Test class'})
        self.assertEqual(response.status_code,201);c=response.json;url=f"/api/classes/{c['id']}"
        self.assertEqual(self.call('PUT',url,{'name':'Updated class'}).status_code,200)
        self.login(self.student)
        self.assertEqual(self.call('POST','/api/class-memberships',{'code':c['code']}).status_code,201)
        self.assertEqual(self.call('POST','/api/class-memberships',{'code':c['code']}).status_code,409)
        self.assertEqual(self.client.get(url+'/leaderboard').json,[])
        self.assertEqual(self.client.get(url+'/members').status_code,403)
        self.assertEqual(self.client.get(url+'/leaderboard?duration=wrong').status_code,400)
        self.assertEqual(self.call('DELETE',url).status_code,403)
        self.login(self.other)
        self.assertEqual(self.client.get(url+'/members').status_code,403)
        self.login(self.teacher)
        self.assertEqual(len(self.client.get(url+'/members').json),1)
        self.assertEqual(self.call('DELETE',url).status_code,204)
        self.assertEqual(self.client.get(url+'/members').status_code,404)
    def test_unauthenticated(self):
        self.assertEqual(self.client.get('/api/classes').status_code,401)
    def test_validation_and_csrf(self):
        self.login(self.teacher)
        self.assertEqual(self.client.post('/api/classes',json={'name':'Valid name'}).status_code,400)
        self.assertEqual(self.call('POST','/api/classes',{'name':''}).status_code,400)
        self.assertEqual(self.call('POST','/api/classes',[]).status_code,400)

    def test_monthly_endpoint(self):
        self.login(self.teacher)
        c=self.call('POST','/api/classes',{'name':'Monthly class'}).json
        url=f"/api/classes/{c['id']}/monthly?month=2026-12&level=beginner&duration=30"
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.get(url).json['students'],[])
        self.assertEqual(self.client.get(url.replace('2026-12','invalid')).status_code,400)
        self.login(self.student)
        self.assertEqual(self.client.get(url).status_code,403)
        self.call('POST','/api/class-memberships',{'code':c['code']})
        self.assertEqual(self.client.get(url).json['students'][0]['trend'],'No tests')

    def test_monthly_csv_owner_only(self):
        self.login(self.teacher)
        c=self.call('POST','/api/classes',{'name':'Export class'}).json
        url=f"/api/classes/{c['id']}/monthly.csv?month=2026-12&level=beginner&duration=30"
        self.login(self.student)
        self.call('POST','/api/class-memberships',{'code':c['code']})
        self.assertEqual(self.client.get(url).status_code,403)
        print_url=url.replace('/api/classes/','/classes/').replace('/monthly.csv','/monthly-report')
        self.assertEqual(self.client.get(print_url).status_code,403)
        self.login(self.other)
        self.assertEqual(self.client.get(url).status_code,403)
        self.login(self.teacher)
        self.assertIn(b'Monthly class performance',self.client.get(print_url).data)
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.mimetype,'text/csv')
        self.assertIn('attachment',response.headers['Content-Disposition'])
        self.assertIn('no-store',response.headers['Cache-Control'])
        self.assertIn(b'Student Demo',response.data)
        self.assertEqual(self.client.get(url.replace('2026-12','bad')).status_code,400)

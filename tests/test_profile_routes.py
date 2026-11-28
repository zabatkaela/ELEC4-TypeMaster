import tempfile
import unittest
from pathlib import Path
from app import create_app


class TestProfileRoutes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.app = create_app({'TESTING':True,'DATABASE':str(Path(tmp.name)/'profile.db'),'SECRET_KEY':'test-only'})
        self.client = self.app.test_client()
        self.store = self.app.extensions['accounts']
        self.student = self.store.register('Student One','one@example.test','password123','student')
        self.teacher = self.store.register('Teacher One','teacher@example.test','password123','instructor')

    def post(self, client, path, **data):
        client.get('/')
        with client.session_transaction() as session:
            data['csrf'] = session['csrf']
        return client.post(path,data=data)

    def login(self, client, user, password='password123'):
        return self.post(client,'/login',email=user.email,password=password)

    def test_profile_access_and_csrf(self):
        self.assertEqual(self.client.get('/profile').status_code,302)
        self.login(self.client,self.student)
        self.assertEqual(self.client.get('/profile').status_code,200)
        self.assertEqual(self.client.post('/profile',data={'action':'profile'}).status_code,400)
        self.assertIn('no-store',self.client.get('/profile').headers['Cache-Control'])

    def test_both_roles_and_ignored_identity_fields(self):
        for user in (self.student,self.teacher):
            self.login(self.client,user)
            response=self.post(self.client,'/profile',action='profile',name='Updated User',nickname='Nick',bio='<script>alert(1)</script>',user_id=999,role='admin',email='other@example.test')
            self.assertEqual(response.status_code,302)
            page=self.client.get('/profile')
            self.assertIn(b'&lt;script&gt;',page.data)
            self.assertNotIn(b'<script>alert(1)</script>',page.data)
            saved=self.store.get(user.id)
            self.assertEqual((saved.name,saved.nickname,saved.role,saved.email),('Updated User','Nick',user.role,user.email))

    def test_validation(self):
        self.login(self.client,self.student)
        response=self.post(self.client,'/profile',action='profile',name='X',nickname='',bio='')
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.store.get(self.student.id),self.student)
        self.assertEqual(self.post(self.client,'/profile',action='password',current='wrong',new='newpass123',confirm='newpass123').status_code,400)
        self.assertEqual(self.post(self.client,'/profile',action='invalid').status_code,400)

    def test_password_change_revokes_sessions(self):
        self.login(self.client,self.student)
        other=self.app.test_client();self.login(other,self.student)
        self.assertEqual(self.post(self.client,'/profile',action='password',current='password123',new='newpass123',confirm='newpass123').status_code,302)
        self.assertEqual(self.client.get('/profile').status_code,302)
        self.assertEqual(other.get('/profile').status_code,302)
        self.assertEqual(self.login(self.client,self.student).status_code,401)
        self.assertEqual(self.login(self.client,self.student,'newpass123').status_code,302)
        self.assertEqual(self.client.get('/profile').status_code,200)

    def test_password_controls_present(self):
        for path,count in (('/login',1),('/register',2)):
            page=self.client.get(path)
            self.assertEqual(page.data.count(b'class="password-toggle"'),count)
        self.login(self.client,self.student)
        self.assertEqual(self.client.get('/profile').data.count(b'class="password-toggle"'),3)

    def test_simplified_profile_and_theme_control(self):
        for user in (self.student, self.teacher):
            self.login(self.client, user)
            page = self.client.get('/profile')
            self.assertEqual(page.status_code, 200)
            self.assertNotIn(b'<label>Email address', page.data)
            self.assertNotIn(b'<label>Account role', page.data)
            self.assertIn(user.email.encode(), page.data)
            self.assertIn(b'id="theme-toggle"', page.data)
            self.assertIn(b'aria-label="Dark mode"', page.data)
            self.assertIn(b'class="theme-moon"', page.data)
            self.assertIn(b'class="theme-sun"', page.data)

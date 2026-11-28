import tempfile
import unittest
from pathlib import Path
from app import create_app


class TestDashboardRoutes(unittest.TestCase):
    def test_role_pages_and_empty_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=create_app({'TESTING':True,'DATABASE':str(Path(tmp)/'test.db'),'SECRET_KEY':'test-only'})
            client=app.test_client(); accounts=app.extensions['accounts']
            s=accounts.register('Student One','s@example.test','password123','student')
            t=accounts.register('Teacher One','t@example.test','password123','instructor')
            self.assertEqual(client.get('/student').status_code,302)
            for user,path,denied,label in [(s,'/student','/instructor',b'Completed timed tests'),(t,'/instructor','/student',b'Unique enrolled students')]:
                with client.session_transaction() as session:
                    session['user_id']=user.id;session['auth_version']=user.auth_version
                response=client.get(path)
                self.assertEqual(response.status_code,200)
                self.assertIn(label,response.data)
                self.assertNotIn(b'Signed in as',response.data)
                self.assertEqual(client.get(denied).status_code,403)

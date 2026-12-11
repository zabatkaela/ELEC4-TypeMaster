import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app
from services.dictionary import DictionaryError

class TestPipelineRoutes(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.app=create_app({'TESTING':True,'DATABASE':str(Path(tmp.name)/'test.db'),'SECRET_KEY':'test-only'})
        self.client=self.app.test_client()
        self.user=self.app.extensions['accounts'].register('Sample Student','sample@example.test','password123','student')
        self.client.get('/')
    def login(self):
        with self.client.session_transaction() as s: s['user_id']=self.user.id
    def test_private_endpoints(self):
        for path in ('/api/dictionary?word=hello','/api/pipeline-runs/latest'):
            self.assertEqual(self.client.get(path).status_code,401)
    def test_pipeline_page_and_log(self):
        self.login()
        self.assertEqual(self.client.get('/pipeline').status_code,200)
        self.assertIsNone(self.client.get('/api/pipeline-runs/latest').json)
        store=self.app.extensions['typing']; now=[1000]; store._clock=lambda:now[0]
        session=store.start(self.user.id,'beginner','practice',0); now[0]+=15
        store.finish(self.user.id,session['id'],'a')
        response=self.client.get('/api/pipeline-runs/latest')
        self.assertEqual(response.status_code,200); self.assertEqual(len(response.json['stages']),6)
    def test_dictionary_endpoint(self):
        self.login()
        with patch.object(self.app.extensions['dictionary'],'lookup',return_value={'word':'hello','definition':'A greeting.'}):
            response=self.client.get('/api/dictionary?word=hello')
            self.assertEqual(response.status_code,200); self.assertEqual(response.json['word'],'hello')
        with patch.object(self.app.extensions['dictionary'],'lookup',side_effect=DictionaryError('Unavailable',503)):
            self.assertEqual(self.client.get('/api/dictionary?word=hello').status_code,503)

    def test_manual_simulation_endpoint(self):
        with self.client.session_transaction() as session: token=session['csrf']
        url='/api/pipeline-runs/simulate'
        self.assertEqual(self.client.post(url,json={},headers={'X-CSRF-Token':token}).status_code,401)
        self.login()
        self.assertEqual(self.client.post(url,json={}).status_code,400)
        response=self.client.post(url,json={},headers={'X-CSRF-Token':token})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json['pipeline']['stages']),6)
        self.assertIsNone(self.client.get('/api/pipeline-runs/latest').json)
        self.assertEqual(self.app.extensions['typing'].history(self.user.id),[])

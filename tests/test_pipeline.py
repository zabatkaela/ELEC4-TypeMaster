import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from services.accounts import AccountStore
from services.typing_store import TypingStore
from services.typing_engine import TypingEngine, TypingError
from pipeline.acquire import Acquire
from pipeline.validate import Validate
from pipeline.clean import Clean
from pipeline.process import Process
from pipeline.store import Store
from pipeline.serve import Serve
from pipeline.base import PipelineStage

class TestPipeline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        path=str(Path(tmp.name)/'test.db')
        self.user=AccountStore(path).register('Sample Student','sample@example.test','password123','student').id
        self.now=1000
        self.store=TypingStore(path,clock=lambda:self.now)
        self.session=self.store.start(self.user,'beginner','practice',0)
        self.db=self.store._connect(); self.addCleanup(self.db.close)
        self.now+=20
        self.ctx={'db':self.db,'user_id':self.user,'token':self.session['id'],'typed':self.session['passage'][:5], 'clock':lambda:self.now,'engine':TypingEngine()}
    def prepared(self):
        for stage in (Acquire(),Validate(),Clean(),Process()): stage.run(self.ctx)
        return self.ctx
    def test_acquire_positive(self):
        self.assertEqual(Acquire().run(self.ctx)['row']['id'],self.session['id'])
    def test_acquire_negative(self):
        self.ctx['token']='unknown'
        with self.assertRaises(LookupError): Acquire().run(self.ctx)
    def test_acquire_boundary(self):
        self.ctx['typed']=''
        self.assertEqual(Acquire().run(self.ctx)['typed'],'')
    def test_validate_positive(self):
        Acquire().run(self.ctx)
        self.assertEqual(Validate().run(self.ctx)['elapsed'],20)
    def test_validate_negative(self):
        Acquire().run(self.ctx); self.now=1000
        with self.assertRaises(TypingError): Validate().run(self.ctx)
    def test_validate_boundary(self):
        Acquire().run(self.ctx); self.now=1001
        self.assertEqual(Validate().run(self.ctx)['elapsed'],1)
    def test_clean_positive(self):
        self.ctx['typed']=' A\r\nB  '
        self.assertEqual(Clean().run(self.ctx)['typed'],' A\nB  ')
    def test_clean_negative(self):
        self.ctx['typed']=None
        with self.assertRaises(TypingError): Clean().run(self.ctx)
    def test_clean_boundary(self):
        self.ctx['typed']=''
        self.assertEqual(Clean().run(self.ctx)['typed'],'')
    def test_process_positive(self):
        self.prepared()
        self.assertEqual(self.ctx['result']['wpm'],3)
    def test_process_negative(self):
        self.prepared(); self.ctx['elapsed']=0
        with self.assertRaises(TypingError): Process().run(self.ctx)
    def test_process_boundary(self):
        self.ctx['typed']=''; self.prepared()
        self.assertEqual(self.ctx['result']['accuracy'],0)
    def test_store_positive(self):
        self.prepared(); Store().run(self.ctx)
        self.assertEqual(self.db.execute('SELECT count(*) FROM test_results').fetchone()[0],1)
    def test_store_negative(self):
        import sqlite3
        self.prepared(); Store().run(self.ctx)
        with self.assertRaises(sqlite3.IntegrityError): Store().run(self.ctx)
    def test_store_boundary(self):
        self.ctx['typed']=''; self.prepared(); Store().run(self.ctx)
        self.assertEqual(self.db.execute('SELECT total FROM test_results').fetchone()[0],0)
    def test_serve_positive(self):
        self.prepared(); Store().run(self.ctx); Serve().run(self.ctx)
        self.assertEqual(self.ctx['output']['correct'],5)
    def test_serve_negative(self):
        self.ctx['result']={}
        with self.assertRaises(KeyError): Serve().run(self.ctx)
    def test_serve_boundary(self):
        self.ctx['typed']=''; self.prepared(); Store().run(self.ctx); Serve().run(self.ctx)
        self.assertEqual(self.ctx['output']['errors'],{})
    def test_inheritance(self):
        self.assertIsInstance(Clean(),PipelineStage)
        with self.assertRaises(TypeError): PipelineStage()
    def test_run_log_and_duplicate(self):
        self.store.finish(self.user,self.session['id'],self.ctx['typed'])
        run=self.store.last_pipeline(self.user)
        self.assertEqual(run['status'],'done')
        self.assertEqual(len(run['stages']),6)
        with self.assertRaises(FileExistsError): self.store.finish(self.user,self.session['id'],'x')
        run=self.store.last_pipeline(self.user)
        self.assertEqual(run['status'],'failed')
        self.assertEqual(run['stages'][-1]['stage'],'Validate')
        self.assertEqual(len(self.store.history(self.user)),1)

    def test_stage_log_success_and_failure_counts(self):
        from pipeline.runner import execute
        log=[]
        execute(self.ctx, log)
        self.assertEqual(len(log), 6)
        self.assertTrue(all(x['status']=='done' and x['records_out']==1 and x['errors']==0 and x['milliseconds']>=0 for x in log))
        log=[]
        self.ctx['token']='unknown'
        with self.assertRaises(LookupError):
            execute(self.ctx, log)
        self.assertEqual(len(log), 1)
        self.assertEqual((log[0]['status'],log[0]['records_out'],log[0]['errors']), ('failed',0,1))
        self.assertGreaterEqual(log[0]['milliseconds'],0)

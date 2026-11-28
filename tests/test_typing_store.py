import tempfile
import unittest
from pathlib import Path
from services.accounts import AccountStore
from services.typing_store import TypingStore, TypingError

class TestTypingStore(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        path=str(Path(tmp.name)/'test.db')
        accounts=AccountStore(path)
        self.user=accounts.register('Student One','one@example.test','password123','student').id
        self.other=accounts.register('Student Two','two@example.test','password123','student').id
        self.now=1000
        self.store=TypingStore(path,clock=lambda:self.now)
    def test_save_and_history(self):
        session=self.store.start(self.user,'beginner','timed',15)
        self.now+=15
        result=self.store.finish(self.user,session['id'],session['passage'][:10])
        self.assertEqual(result['wpm'],8)
        self.assertEqual(len(self.store.history(self.user)),1)
        self.assertEqual(self.store.history(self.other),[])
        with self.assertRaises(FileExistsError): self.store.finish(self.user,session['id'],'a')
    def test_wrong_owner(self):
        s=self.store.start(self.user,'advanced','timed',60)
        self.now+=60
        with self.assertRaises(LookupError): self.store.finish(self.other,s['id'],'abc')
    def test_early_and_expired(self):
        s=self.store.start(self.user,'intermediate','timed',30)
        self.now+=5
        with self.assertRaises(TypingError): self.store.finish(self.user,s['id'],'a')
        self.now+=50
        with self.assertRaises(TypingError): self.store.finish(self.user,s['id'],'a')
    def test_invalid_settings(self):
        for level,mode,duration in [('bad','timed',30),('beginner','bad',30),('beginner','timed',0),('beginner','timed',True),('beginner','practice',15)]:
            with self.subTest(level=level,mode=mode,duration=duration),self.assertRaises(TypingError): self.store.start(self.user,level,mode,duration)
    def test_practice_boundary(self):
        s=self.store.start(self.user,'beginner','practice',0)
        with self.assertRaises(TypingError): self.store.finish(self.user,s['id'],'')
        self.now+=1
        result=self.store.finish(self.user,s['id'],'')
        self.assertEqual(result['accuracy'],0)

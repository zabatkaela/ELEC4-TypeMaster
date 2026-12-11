import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from services.accounts import AccountStore
from services.classrooms import ClassroomStore, ClassroomError, ClassroomForbidden
from services.typing_store import TypingStore
from services.dictionary import DictionaryService
from services.pipeline_demo import simulate
from scripts.seed_monthly import seed_monthly
from scripts.seed import sample_email


class TestRevisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(tmp.cleanup)
        cls.path=str(Path(tmp.name)/'revision.db')
        a=AccountStore(cls.path)
        cls.teacher=a.register('Teacher','teacher@example.test','password123','instructor').id
        cls.students=[a.register('Student '+str(i),f'student{i}@example.test','password123','student').id for i in range(4)]
        cls.clock=1000
        cls.typing=TypingStore(cls.path,clock=lambda:cls.clock)
        cls.classes=ClassroomStore(cls.path)
        cls.c=cls.classes.create(cls.teacher,'Test class')
        for uid in cls.students[:3]:cls.classes.join(uid,cls.c['code'])
        for uid,previous,current in [(cls.students[0],10,30),(cls.students[1],25,15),(cls.students[3],10,100)]:
            for date,count in [('2026-11-30 23:59:59',previous),('2026-12-01 00:00:00',current)]:
                session=cls.typing.start(uid,'beginner','timed',30);cls.clock+=30
                result=cls.typing.finish(uid,session['id'],session['passage'][:count])
                with cls.classes._db() as db:db.execute('UPDATE test_results SET created_at=? WHERE id=?',(date,result['id']))
        # A practice score and a different duration must not affect the monthly ranking.
        for mode,duration in [('practice',0),('timed',60)]:
            session=cls.typing.start(cls.students[0],'beginner',mode,duration);cls.clock+=duration or 20
            result=cls.typing.finish(cls.students[0],session['id'],session['passage'][:100])
            with cls.classes._db() as db:db.execute('UPDATE test_results SET created_at=? WHERE id=?',('2026-12-02 00:00:00',result['id']))

    def report(self,user=None,month='2026-12'):
        return self.classes.monthly(user or self.teacher,self.c['id'],month,'beginner',30)

    def test_monthly_rank_and_trend(self):
        r=self.report();a,b,c=r['students']
        self.assertEqual((a['rank'],a['wpm'],a['previous_wpm'],a['trend']),(1,12,4,'Improved'))
        self.assertEqual((b['rank'],b['change_wpm'],b['trend']),(2,-4,'Declined'))
        self.assertEqual((c['rank'],c['wpm'],c['trend']),(None,None,'No tests'))
        self.assertEqual(r['summary'],{'active_students':2,'total_students':3,'tests':2,'average_wpm':9,'average_accuracy':100,'improved':1,'declined':1})

    def test_monthly_permissions(self):
        self.assertEqual(self.report(self.students[0]),self.report())
        with self.assertRaises(ClassroomForbidden):self.report(self.students[3])

    def test_monthly_validation_and_year_boundary(self):
        for month in ('2026-13','bad','2026-00','0001-01','9999-12'):
            with self.subTest(month=month),self.assertRaises(ClassroomError):self.report(month=month)
        self.assertEqual(self.report(month='2027-01')['previous_month'],'2026-12')
        self.assertEqual(self.report(month='2027-01')['summary']['active_students'],0)
        self.assertEqual(self.report(month='2026-11')['students'][0]['trend'],'No prior data')

    def test_isolated_pipeline(self):
        before=self.typing.history(self.students[0]);r=simulate()
        self.assertTrue(r['simulation']);self.assertEqual(r['result']['wpm'],24)
        self.assertEqual(r['result']['accuracy'],100)
        self.assertEqual(len(r['pipeline']['stages']),6)
        self.assertTrue(all(s['status']=='done' and s['errors']==0 for s in r['pipeline']['stages']))
        self.assertEqual(self.typing.history(self.students[0]),before)

    @patch('services.dictionary.urlopen')
    def test_dictionary_pronunciation(self, request):
        response=MagicMock();request.return_value.__enter__.return_value=response
        payload=[{'phonetics':[{'audio':'http://invalid.test/audio.mp3'},{'text':'/test/','audio':'//example.test/audio.mp3'}], 'meanings':[{'partOfSpeech':'noun','definitions':[{'definition':'A test.'}]}]}]
        response.read.return_value=json.dumps(payload).encode()
        service=DictionaryService();result=service.lookup('test')
        self.assertEqual(result['audio_url'],'https://example.test/audio.mp3');self.assertEqual(result['phonetic'],'/test/')
        self.assertEqual(service.lookup('test')['audio_url'],result['audio_url'])

    @patch('services.dictionary.urlopen')
    def test_dictionary_without_audio(self,request):
        request.return_value.__enter__.return_value.read.return_value=json.dumps([{'phonetics':[None,{'audio':'javascript:alert(1)'}],'meanings':[{'definitions':[{'definition':'Sample.'}]}]}]).encode()
        self.assertEqual(DictionaryService().lookup('test')['audio_url'],'')

    def test_monthly_seed_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path=str(Path(directory)/'seed.db');AccountStore(path);TypingStore(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE seed_accounts(seed_key TEXT PRIMARY KEY,user_id INTEGER NOT NULL UNIQUE)')
                for n in range(1,21):
                    uid=db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',('Sample',sample_email('student',n),'test-only','student')).lastrowid
                    db.execute('INSERT INTO seed_accounts VALUES(?,?)',(f'student-{n:02d}',uid))
                uid=db.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)',('Real','real@example.test','test-only','student')).lastrowid
            now=datetime(2026,12,11,tzinfo=timezone.utc)
            self.assertEqual(seed_monthly(path,now),40);self.assertEqual(seed_monthly(path,now),0)
            with closing(sqlite3.connect(path)) as db, db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM test_results WHERE user_id=?',(uid,)).fetchone()[0],0)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM test_results').fetchone()[0],40)
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_six_month_history_and_scope(self):
        history=self.report()['history']
        self.assertEqual(len(history),6)
        self.assertEqual(history[0]['month'],'2026-07')
        self.assertIsNone(history[0]['average_wpm'])
        self.assertEqual(history[-2]['average_wpm'],7)
        self.assertEqual(history[-1]['average_wpm'],9)
        self.assertEqual(history[-1]['average_accuracy'],100)
        self.assertEqual(history[-1]['active_students'],2)
        self.assertEqual(history[-1]['tests'],2)
        with self.assertRaises(ClassroomForbidden):
            self.classes.monthly(self.students[0],self.c['id'],'2026-12','beginner',30,owner_only=True)

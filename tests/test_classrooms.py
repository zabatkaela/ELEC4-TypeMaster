import tempfile
import unittest
from pathlib import Path
from services.accounts import AccountStore
from services.typing_store import TypingStore
from services.classrooms import (ClassroomStore,ClassroomError,ClassroomForbidden,
                                 ClassroomMissing,ClassroomConflict)

class TestClassrooms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory(); cls.addClassCleanup(tmp.cleanup)
        cls.path=str(Path(tmp.name)/'class.db')
        a=AccountStore(cls.path)
        cls.teacher=a.register('Teacher One','teacher@example.test','password123','instructor').id
        cls.other=a.register('Teacher Two','other@example.test','password123','instructor').id
        cls.student=a.register('Student One','student@example.test','password123','student').id
        cls.second=a.register('Student Two','second@example.test','password123','student').id
        cls.outsider=a.register('Student Three','third@example.test','password123','student').id
    def setUp(self):
        self.now=1000
        self.typing=TypingStore(self.path,clock=lambda:self.now)
        self.store=ClassroomStore(self.path)
        with self.store._db() as db:
            for table in ('classes','character_errors','test_results','typing_sessions','pipeline_runs'):
                db.execute('DELETE FROM '+table)
        self.c=self.store.create(self.teacher,'Encoding class')
        self.id=self.c['id']
    def test_create_and_list(self):
        self.assertEqual(self.store.list(self.teacher)[0]['name'],'Encoding class')
        self.assertEqual(self.store.list(self.student),[])
        self.assertEqual(self.store.list(self.other),[])
    def test_name_boundary(self):
        self.assertEqual(self.store.rename(self.teacher,self.id,'  A  B  ')['name'],'A B')
        self.assertEqual(len(self.store.rename(self.teacher,self.id,'X'*80)['name']),80)
        for name in ('X','X'*81,None):
            with self.assertRaises(ClassroomError):self.store.rename(self.teacher,self.id,name)
    def test_join_and_duplicate(self):
        self.store.join(self.student,self.c['code'].lower())
        self.assertEqual(self.store.list(self.student)[0]['id'],self.id)
        with self.assertRaises(ClassroomConflict):self.store.join(self.student,self.c['code'])
        self.assertEqual(self.store.members(self.teacher,self.id)[0]['tests'],0)
    def test_invalid_code(self):
        with self.assertRaises(ClassroomError):self.store.join(self.student,'invalid')
        code='FFFFFFFF' if self.c['code']!='FFFFFFFF' else '00000000'
        with self.assertRaises(ClassroomMissing):self.store.join(self.student,code)
    def test_permissions(self):
        with self.assertRaises(ClassroomForbidden):self.store.create(self.student,'Wrong')
        with self.assertRaises(ClassroomForbidden):self.store.join(self.teacher,self.c['code'])
        with self.assertRaises(ClassroomForbidden):self.store.rename(self.other,self.id,'Wrong')
        with self.assertRaises(ClassroomForbidden):self.store.delete(self.other,self.id)
        with self.assertRaises(ClassroomForbidden):self.store.leaderboard(self.outsider,self.id,'beginner',15)
        self.store.join(self.student,self.c['code'])
        with self.assertRaises(ClassroomForbidden):self.store.members(self.student,self.id)
    def attempt(self,student,count,level='beginner',duration=15,mode='timed'):
        s=self.typing.start(student,level,mode,duration);self.now+=duration or 10
        self.typing.finish(student,s['id'],s['passage'][:count])
    def test_leaderboard_and_filters(self):
        for student in (self.student,self.second):self.store.join(student,self.c['code'])
        self.attempt(self.student,10);self.attempt(self.student,20)
        self.attempt(self.second,15);self.attempt(self.outsider,100)
        self.attempt(self.second,100,level='advanced');self.attempt(self.second,100,duration=30)
        self.attempt(self.second,100,duration=0,mode='practice')
        rows=self.store.leaderboard(self.second,self.id,'beginner',15)
        self.assertEqual([r['student_id'] for r in rows],[self.student,self.second])
        self.assertEqual([r['wpm'] for r in rows],[16,12])
        self.assertEqual(self.store.leaderboard(self.teacher,self.id,'beginner',120),[])
        self.assertEqual(len(self.store.members(self.teacher,self.id)),2)
        with self.assertRaises(ClassroomError):self.store.leaderboard(self.teacher,self.id,'bad',15)
    def test_leave_delete_preserve_scores(self):
        self.store.join(self.student,self.c['code']);self.attempt(self.student,10)
        self.store.leave(self.student,self.id)
        self.assertEqual(self.store.list(self.student),[])
        self.store.join(self.student,self.c['code']);self.store.delete(self.teacher,self.id)
        self.assertEqual(self.store.list(self.student),[])
        self.assertEqual(len(self.typing.history(self.student)),1)
        with self.assertRaises(ClassroomMissing):self.store.delete(self.teacher,self.id)

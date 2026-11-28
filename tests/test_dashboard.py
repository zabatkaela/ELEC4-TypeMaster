import tempfile
import unittest
from pathlib import Path
from services.accounts import AccountStore
from services.typing_store import TypingStore
from services.classrooms import ClassroomStore
from services.dashboard import DashboardStore


class TestDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory(); cls.addClassCleanup(tmp.cleanup)
        path=str(Path(tmp.name)/'dash.db'); accounts=AccountStore(path)
        def user(name,role):
            return accounts.register(name,name.lower()+'@example.test','password123',role).id
        cls.s=user('Student','student'); cls.other=user('Outsider','student'); cls.empty=user('Empty','student')
        cls.teacher=user('Teacher','instructor'); cls.other_teacher=user('Other','instructor')
        now=[1000]; typing=TypingStore(path,clock=lambda:now[0]); classrooms=ClassroomStore(path)
        for name in ('Class One','Class Two'):
            classrooms.join(cls.s,classrooms.create(cls.teacher,name)['code'])
        classrooms.join(cls.other,classrooms.create(cls.other_teacher,'Private Class')['code'])
        for student,mode,duration,n in [(cls.s,'timed',30,20),(cls.s,'timed',30,30),(cls.s,'practice',0,30),(cls.other,'timed',30,90)]:
            session=typing.start(student,'beginner',mode,duration);now[0]+=duration or 10
            typing.finish(student,session['id'],session['passage'][:n])
        cls.store=DashboardStore(path)

    def test_student_summary_and_privacy(self):
        data=self.store.report(self.s)
        self.assertEqual(data['summary']['tests'],2)
        self.assertEqual(data['summary']['average_wpm'],10)
        self.assertEqual(data['summary']['best_wpm'],12)
        self.assertEqual(len(data['classes']),2)
        self.assertEqual(len(data['recent']),2)
        self.assertNotIn('Private Class',str(data))

    def test_instructor_scope_and_deduplication(self):
        data=self.store.report(self.teacher)
        self.assertEqual(data['summary']['classes'],2)
        self.assertEqual(data['summary']['students'],1)
        self.assertEqual(data['summary']['tests'],2)
        self.assertEqual(data['summary']['average_wpm'],10)
        self.assertEqual(data['top'][0]['wpm'],12)
        self.assertEqual(len(data['top']),1)
        self.assertNotIn('Outsider',str(data))
        self.assertNotIn('Private Class',str(data))

    def test_empty_and_unknown(self):
        data=self.store.report(self.empty)
        self.assertEqual(data['summary']['tests'],0)
        self.assertIsNone(data['summary']['average_wpm'])
        self.assertEqual(data['recent'],[])
        with self.assertRaises(PermissionError):self.store.report(-1)

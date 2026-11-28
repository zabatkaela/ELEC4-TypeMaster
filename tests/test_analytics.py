import tempfile
import unittest
from pathlib import Path
from services.accounts import AccountStore
from services.typing_store import TypingStore
from services.analytics import ProgressAnalytics, AnalyticsError
from services.progress_charts import render_chart, character_label


class TestAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory(); cls.addClassCleanup(tmp.cleanup)
        cls.path=str(Path(tmp.name)/'analytics.db')
        accounts=AccountStore(cls.path)
        cls.student=accounts.register('Student One','one@example.test','password123','student').id
        cls.other=accounts.register('Student Two','two@example.test','password123','student').id
        cls.now=1000
        store=TypingStore(cls.path,clock=lambda:cls.now)
        def attempt(user,level,mode,duration,n,error=False):
            s=store.start(user,level,mode,duration)
            cls.now+=duration or 10
            text=s['passage'][:n]
            if error:
                text='~'+text[1:]
            return store.finish(user,s['id'],text)
        cls.first=attempt(cls.student,'beginner','timed',30,20,True)
        cls.second=attempt(cls.student,'beginner','timed',30,30)
        attempt(cls.student,'advanced','timed',60,30)
        attempt(cls.student,'beginner','practice',0,10)
        attempt(cls.other,'beginner','timed',30,80)
        cls.analytics=ProgressAnalytics(cls.path)

    def test_summary_and_order(self):
        r=self.analytics.report(self.student,'timed','beginner','30')
        self.assertEqual([x['id'] for x in r['history']],[self.first['id'],self.second['id']])
        self.assertEqual(r['summary']['count'],2)
        self.assertEqual(r['summary']['best_wpm'],12)
        self.assertEqual(r['summary']['average_wpm'],9.8)
        self.assertEqual(r['summary']['average_accuracy'],97.5)
        self.assertEqual(sum(e['count'] for e in r['errors']),1)

    def test_mode_and_privacy(self):
        self.assertEqual(self.analytics.report(self.student)['summary']['count'],3)
        self.assertEqual(self.analytics.report(self.student,'practice')['summary']['count'],1)
        other=self.analytics.report(self.other)
        self.assertEqual(other['summary']['count'],1)
        self.assertEqual(other['summary']['best_wpm'],32)
        self.assertEqual(other['errors'],[])

    def test_empty(self):
        r=self.analytics.report(self.student,'timed','intermediate','15')
        self.assertEqual(r['history'],[])
        self.assertIsNone(r['summary']['average_wpm'])
        self.assertIsNone(r['summary']['best_wpm'])

    def test_invalid_filters(self):
        for args in [('invalid','all','all'),('timed','bad','all'),('timed','all','999'),('practice','all','30')]:
            with self.subTest(args=args), self.assertRaises(AnalyticsError):
                self.analytics.report(self.student,*args)

    def test_limit_and_total(self):
        # Exercise the bounded report without altering the existing fixture.
        original=self.analytics.LIMIT
        try:
            self.analytics.LIMIT=1
            report=self.analytics.report(self.student,'timed','beginner','30')
            self.assertEqual(report['summary']['total_matching'],2)
            self.assertEqual(report['summary']['count'],1)
            self.assertEqual(report['history'][0]['id'],self.second['id'])
            self.assertEqual(report['errors'],[])
        finally:
            self.analytics.LIMIT=original

    def test_real_pngs(self):
        r=self.analytics.report(self.student)
        empty=self.analytics.report(self.student,'timed','intermediate','15')
        for data in (r,empty):
            for metric in ('wpm','accuracy','errors'):
                with self.subTest(metric=metric, count=data['summary']['count']):
                    image=render_chart(data,metric)
                    self.assertTrue(image.startswith(b'\x89PNG\r\n\x1a\n'))
                    self.assertGreater(len(image),1000)
        with self.assertRaises(AnalyticsError):render_chart(r,'bad')
        self.assertEqual(character_label(' '),'Space')

"""Read-only, student-scoped performance summaries from SQLite."""
import sqlite3
from collections import Counter
from contextlib import closing
from services.typing_store import PASSAGES, DURATIONS
from services.coaching import coaching


class AnalyticsError(ValueError):
    """An unsupported analytics filter or chart was requested."""


class ProgressAnalytics:
    LIMIT = 100

    def __init__(self, path):
        self._path = path

    def report(self, user_id, mode='timed', level='all', duration='all'):
        if mode not in ('timed', 'practice') or level not in ('all', *PASSAGES):
            raise AnalyticsError('Choose a valid mode and difficulty.')
        if duration not in ('all', *(str(n) for n in DURATIONS)):
            raise AnalyticsError('Choose a valid duration.')
        if mode == 'practice' and duration != 'all':
            raise AnalyticsError('Practice has no fixed duration. Choose all durations.')
        filters = ['user_id=?', 'mode=?']
        args = [user_id, mode]
        if level != 'all':
            filters.append('level=?')
            args.append(level)
        if duration != 'all':
            filters.append('duration=?')
            args.append(int(duration))
        where = ' AND '.join(filters)
        with closing(sqlite3.connect(self._path, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute('BEGIN')  # a consistent read snapshot
            count = db.execute('SELECT COUNT(*) FROM test_results WHERE '+where, args).fetchone()[0]
            rows = [dict(row) for row in db.execute(
                'SELECT id,level,mode,duration,seconds,wpm,accuracy,correct,incorrect,total,created_at '
                'FROM test_results WHERE '+where+' ORDER BY id DESC LIMIT ?', (*args, self.LIMIT))]
            errors = Counter()
            if rows:
                ids = [row['id'] for row in rows]
                placeholders = ','.join('?' for _ in ids)
                errors.update({r['character']:r['n'] for r in db.execute(
                    'SELECT character,SUM(count) AS n FROM character_errors WHERE result_id IN ('
                    +placeholders+') GROUP BY character', ids)})
        rows.reverse()
        n = len(rows)
        # Average per-attempt accuracy (not character-weighted). Empty attempts count as zero.
        summary = {'count':n, 'total_matching':count,
                   'average_wpm':round(sum(r['wpm'] for r in rows)/n,2) if n else None,
                   'average_accuracy':round(sum(r['accuracy'] for r in rows)/n,2) if n else None,
                   'best_wpm':max((r['wpm'] for r in rows), default=None)}
        top = [{'character':ch, 'count':amount} for ch,amount in
               sorted(errors.items(),key=lambda item:(-item[1],item[0]))[:12]]
        filters = {'mode':mode,'level':level,'duration':duration}
        return {'summary':summary, 'history':rows, 'errors':top,
                'filters':filters, 'coaching':coaching(summary, errors, filters)}

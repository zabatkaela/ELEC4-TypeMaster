"""Read-only dashboard aggregates. Instructor data is scoped to owned classes."""
import sqlite3
from contextlib import closing


class DashboardStore:
    def __init__(self, path):
        self.path = path

    def report(self, user_id):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute('BEGIN')
            user = db.execute('SELECT role FROM users WHERE id=?', (user_id,)).fetchone()
            if user is None:
                raise PermissionError('Account required.')
            if user['role'] == 'student':
                summary = dict(db.execute('''SELECT COUNT(*) AS tests,
                    ROUND(AVG(wpm),2) AS average_wpm, ROUND(AVG(accuracy),2) AS average_accuracy,
                    MAX(wpm) AS best_wpm FROM test_results WHERE user_id=? AND mode='timed' ''', (user_id,)).fetchone())
                recent = [dict(r) for r in db.execute('''SELECT level,duration,wpm,accuracy,created_at
                    FROM test_results WHERE user_id=? AND mode='timed' ORDER BY id DESC LIMIT 5''', (user_id,))]
                classes = [dict(r) for r in db.execute('''SELECT c.name,u.name AS instructor FROM classes c
                    JOIN class_members m ON m.class_id=c.id JOIN users u ON u.id=c.instructor_id
                    WHERE m.student_id=? ORDER BY c.id DESC''', (user_id,))]
                return {'summary':summary, 'recent':recent, 'classes':classes}
            if user['role'] != 'instructor':
                raise PermissionError('Unsupported role.')
            scope = '''WITH enrolled AS (SELECT DISTINCT m.student_id FROM class_members m
                JOIN classes c ON c.id=m.class_id WHERE c.instructor_id=?) '''
            summary = dict(db.execute(scope+'''SELECT (SELECT COUNT(*) FROM classes WHERE instructor_id=?) AS classes,
                (SELECT COUNT(*) FROM enrolled) AS students, COUNT(r.id) AS tests,
                ROUND(AVG(r.wpm),2) AS average_wpm, ROUND(AVG(r.accuracy),2) AS average_accuracy
                FROM enrolled e JOIN test_results r ON r.user_id=e.student_id AND r.mode='timed' ''', (user_id,user_id)).fetchone())
            levels = [dict(r) for r in db.execute(scope+'''SELECT r.level, COUNT(*) AS tests, ROUND(AVG(r.wpm),2) AS average_wpm
                FROM enrolled e JOIN test_results r ON r.user_id=e.student_id AND r.mode='timed' GROUP BY r.level''', (user_id,))]
            classes = [dict(r) for r in db.execute('''SELECT c.name, COUNT(DISTINCT m.student_id) AS students,
                ROUND(AVG(r.wpm),2) AS average_wpm, ROUND(AVG(r.accuracy),2) AS average_accuracy
                FROM classes c LEFT JOIN class_members m ON m.class_id=c.id LEFT JOIN test_results r
                ON r.user_id=m.student_id AND r.mode='timed' WHERE c.instructor_id=? GROUP BY c.id ORDER BY c.id DESC''', (user_id,))]
            top = [dict(r) for r in db.execute(scope+'''SELECT u.name, r.wpm,r.accuracy FROM enrolled e JOIN users u ON u.id=e.student_id
                JOIN test_results r ON r.user_id=u.id WHERE r.mode='timed' AND r.level='beginner' AND r.duration=30 AND r.total>0
                AND r.id=(SELECT x.id FROM test_results x WHERE x.user_id=u.id AND x.mode='timed' AND x.level='beginner'
                AND x.duration=30 AND x.total>0 ORDER BY x.wpm DESC,x.accuracy DESC,x.id ASC LIMIT 1)
                ORDER BY r.wpm DESC,r.accuracy DESC,r.id ASC LIMIT 5''', (user_id,))]
            return {'summary':summary,'classes':classes,'levels':levels,'top':top}

"""Deterministic learning guidance from the student's filtered report."""
from collections import Counter

KEY_ROWS = ('QWERTYUIOP', 'ASDFGHJKL', 'ZXCVBNM', ' ')


def coaching(summary, errors, filters):
    counts = Counter()
    for key, count in errors.items():
        if len(key) == 1 and (key == ' ' or key.upper() in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            counts[key.upper()] += count
    peak = max(counts.values(), default=0)
    keyboard = [[{'key': key, 'label': 'Space' if key == ' ' else key,
                  'count': counts[key], 'intensity': (0 if not counts[key] else
                  3 if counts[key] == peak else 2 if counts[key] * 2 >= peak else 1)}
                 for key in row] for row in KEY_ROWS]
    focus = [{'key': 'Space' if k == ' ' else k, 'count': v}
             for k, v in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:4]]
    n = summary['count']
    accuracy = summary['average_accuracy']
    speed = summary['average_wpm']
    if not n:
        advice = 'Complete a typing exercise to receive personalized guidance.'
        level = 'beginner'
    elif accuracy < 95:
        advice = 'Focus on correct keystrokes before increasing your speed. Aim for at least 95% accuracy.'
        level = filters['level'] if filters['level'] != 'all' else 'beginner'
    elif speed < 35:
        advice = 'Your accuracy is strong. Build speed gradually while keeping your typing accurate.'
        level = filters['level'] if filters['level'] != 'all' else 'beginner'
    else:
        advice = 'Try a more challenging passage while maintaining your accuracy.'
        level = {'beginner': 'intermediate', 'intermediate': 'advanced', 'advanced': 'advanced', 'all': 'intermediate'}[filters['level']]
    return {'keyboard': keyboard, 'focus': focus, 'advice': advice,
            'level': level, 'duration': 30, 'has_attempts': bool(n)}

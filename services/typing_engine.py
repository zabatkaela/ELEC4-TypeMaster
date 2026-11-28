"""Pure Python scoring: case-sensitive, positional comparison."""
from collections import Counter
import math

class TypingError(ValueError):
    """A test submission or configuration is invalid."""

class TypingEngine:
    def score(self, target, typed, seconds):
        if not isinstance(target, str) or not target or not isinstance(typed, str):
            raise TypingError('Expected a passage and typed text.')
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
            raise TypingError('Elapsed time must be positive.')
        if len(typed) > len(target) + 200:
            raise TypingError('Typed text is too long.')
        correct = 0
        errors = Counter()
        for position, actual in enumerate(typed):
            expected = target[position] if position < len(target) else None
            if expected == actual:
                correct += 1
            else:
                errors[expected if expected is not None else '[extra]'] += 1
        total = len(typed)
        return {'gross_wpm': round(total * 12 / seconds, 2),
                'wpm': round(correct * 12 / seconds, 2),
                'accuracy': round(correct * 100 / total, 2) if total else 0.0,
                'correct': correct, 'incorrect': total - correct, 'total': total,
                'errors': dict(errors), 'seconds': round(seconds, 3)}

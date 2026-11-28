from pipeline.base import PipelineStage
from services.typing_engine import TypingError
import math

class Validate(PipelineStage):
    name = 'Validate'
    def run(self, c):
        row = c['row']
        if row['finished']:
            raise FileExistsError('This session was already submitted.')
        elapsed = c['clock']() - row['started']
        if not math.isfinite(elapsed) or elapsed < 1:
            raise TypingError('Wait at least one second before submitting.')
        duration = row['duration']
        if row['mode'] == 'timed':
            if elapsed > duration + 15:
                raise TypingError('Test expired. Start a new test.')
            if elapsed < duration and len(c['typed']) < len(row['passage']):
                raise TypingError('Timed test is still running.')
            elapsed = min(elapsed, duration)
        elif elapsed > 3600:
            raise TypingError('Practice session expired. Start a new one.')
        if len(c['typed']) > len(row['passage']) + 200:
            raise TypingError('Typed text is too long.')
        c['elapsed'] = elapsed
        return c

from pipeline.base import PipelineStage
from services.typing_engine import TypingError

class Acquire(PipelineStage):
    name = 'Acquire'
    def run(self, c):
        if not isinstance(c['token'], str) or not isinstance(c['typed'], str):
            raise TypingError('Invalid submission.')
        row = c['db'].execute('SELECT * FROM typing_sessions WHERE id=? AND user_id=?', (c['token'], c['user_id'])).fetchone()
        if row is None:
            raise LookupError('Typing session not found.')
        c['row'] = row
        return c

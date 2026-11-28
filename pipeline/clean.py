from pipeline.base import PipelineStage
from services.typing_engine import TypingError

class Clean(PipelineStage):
    name = 'Clean / preprocess'
    def run(self, c):
        # Normalize the transport's line endings only. Preserve spelling, spaces and case.
        if not isinstance(c['typed'], str):
            raise TypingError('Expected typed text.')
        c['typed'] = c['typed'].replace('\r\n', '\n').replace('\r', '\n')
        return c

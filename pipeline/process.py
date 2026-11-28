from pipeline.base import PipelineStage

class Process(PipelineStage):
    name = 'Process'
    def run(self, c):
        c['result'] = c['engine'].score(c['row']['passage'], c['typed'], c['elapsed'])
        return c

from pipeline.base import PipelineStage

class Serve(PipelineStage):
    name = 'Serve and visualize'
    def run(self, c):
        # JSON-ready data consumed by the existing result and history UI.
        result = c['result']
        c['output'] = {key: result[key] for key in ('id','seconds','wpm','gross_wpm','accuracy','correct','incorrect','total','errors')}
        return c

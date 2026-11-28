"""Execute the same six stages for real submissions and CLI demonstrations."""
import time
from pipeline.acquire import Acquire
from pipeline.validate import Validate
from pipeline.clean import Clean
from pipeline.process import Process
from pipeline.store import Store
from pipeline.serve import Serve

STAGES = (Acquire, Validate, Clean, Process, Store, Serve)

def execute(context, log):
    for stage_type in STAGES:
        stage = stage_type()
        started = time.perf_counter()
        entry = {'stage':stage.name,'status':'running','records_in':1,'records_out':0,'errors':0}
        try:
            context = stage.run(context)
        except Exception as exc:
            entry.update(status='failed',records_out=0,errors=1,error=type(exc).__name__)
            raise
        else:
            entry.update(status='done', records_out=1)
        finally:
            entry['milliseconds'] = round((time.perf_counter()-started)*10**3,3)
            log.append(entry)
    return context['output']

"use strict";
const run = document.getElementById('run-pipeline');
run.addEventListener('click', async () => {
  const status=document.getElementById('manual-status'), output=document.getElementById('manual-output');
  run.disabled=true; status.textContent='Running all six stages…'; output.replaceChildren();
  try {
    const response=await fetch('/api/pipeline-runs/simulate',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':document.getElementById('manual-pipeline').dataset.csrf},body:'{}'});
    const data=await response.json(); if(!response.ok) throw Error(data.error || 'Run failed.');
    const table=document.createElement('table'); table.className='revision-table';
    const head=table.createTHead().insertRow(); for(const label of ['Stage','Status','In','Out','Errors','Time (ms)']) {const th=document.createElement('th'); th.textContent=label; head.append(th);}
    const body=table.createTBody(); for(const s of data.pipeline.stages) {const row=body.insertRow(); for(const value of [s.stage,s.status,s.records_in,s.records_out,s.errors,s.milliseconds]) row.insertCell().textContent=value;}
    output.append(table); status.textContent=`Simulation ${data.pipeline.status}: ${data.result.wpm} WPM, ${data.result.accuracy}% accuracy. No real scores saved.`;
  } catch(e) {status.textContent=e.message || 'Unable to run pipeline.';} finally {run.disabled=false;}
});

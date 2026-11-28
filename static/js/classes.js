'use strict';
const workspace = document.querySelector('#class-workspace');
const byId = id => document.getElementById(id);
const instructor = workspace.dataset.role === 'instructor';
let selected = null, classes = [], busy = false;
function feedback(message, error = false) {
  const el = byId('class-feedback'); el.textContent = message; el.className = message ? (error ? 'error' : 'notice') : '';
}
async function api(path, method='GET', data={}) {
  const options={method,headers:{'Accept':'application/json'}};
  if(method!=='GET') { options.headers['Content-Type']='application/json'; options.headers['X-CSRF-Token']=workspace.dataset.csrf; options.body=JSON.stringify(data); }
  const response=await fetch(path,options);
  if(response.status===204) return null;
  const result=await response.json().catch(()=>({error:'Unexpected response. Refresh and try again.'}));
  if(!response.ok) throw new Error(result.error || 'Request failed.');
  return result;
}
function element(tag,text,cls) { const node=document.createElement(tag); node.textContent=text; if(cls) node.className=cls; return node; }
function table(target, headers, rows, empty) {
  target.replaceChildren();
  if(!rows.length){target.append(element('p',empty,'muted'));return;}
  const t=element('table','','class-table'), head=t.createTHead().insertRow(), body=t.createTBody();
  headers.forEach(h=>{const th=element('th',h);th.scope='col';head.append(th);});
  rows.forEach(row=>{const tr=body.insertRow();row.forEach(value=>tr.insertCell().textContent=value??'—');});target.append(t);
}
async function loadClasses() {
  classes=await api('/api/classes');const list=byId('class-list');list.replaceChildren();
  if(!classes.length) list.append(element('p',instructor?'No classes yet. Create your first class.':'No classes yet. Ask your instructor for a code.','muted'));
  classes.forEach(c=>{const card=element('article','');card.append(element('h2',c.name),element('p',`${c.member_count} enrolled · ${c.instructor}`,'muted'));
    if(instructor)card.append(element('p',`Code: ${c.code}`,'class-code'));
    const button=element('button','Open class','secondary');button.type='button';button.addEventListener('click',()=>action(async()=>{await openClass(c.id); }));card.append(button);list.append(card);});
}
async function rankings() {
  if(selected===null)return;
  const query=new URLSearchParams({level:byId('ranking-level').value,duration:byId('ranking-duration').value});
  byId('leaderboard').textContent='Loading rankings…';
  try {const rows=await api(`/api/classes/${selected}/leaderboard?${query}`);table(byId('leaderboard'),['Rank','Student','WPM','Accuracy'],rows.map(r=>[r.rank,r.name,r.wpm,`${r.accuracy}%`]),'No qualifying timed tests yet. Try another filter or complete a timed test.');}
  catch(err){byId('leaderboard').textContent='Unable to load rankings.';throw err;}
}
async function openClass(id) {
  const c=classes.find(c=>c.id===id);if(!c)return;selected=id;
  byId('selected-name').textContent=c.name;byId('class-details').hidden=false;
  if(instructor){byId('rename-input').value=c.name;byId('class-members').textContent='Loading students…';
    const rows=await api(`/api/classes/${id}/members`);table(byId('class-members'),['Student','Timed tests','Avg. WPM','Avg. accuracy'],rows.map(r=>[r.name,r.tests,r.average_wpm,r.average_accuracy===null?'—':`${r.average_accuracy}%`]),'No students have joined yet.');}
  await rankings();
}
async function action(fn) {
  if(busy)return;busy=true;feedback('');workspace.querySelectorAll('button').forEach(b=>b.disabled=true);
  try{await fn();}catch(err){feedback(err.message,true);}finally{busy=false;workspace.querySelectorAll('button').forEach(b=>b.disabled=false);}
}
byId('class-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
  const input=byId('class-input');const result=await api(instructor?'/api/classes':'/api/class-memberships','POST',instructor?{name:input.value}:{code:input.value});input.value='';await loadClasses();await openClass(result.id);feedback(instructor?'Class created. Share its code with students.':'You joined the class.');});});
byId('ranking-form').addEventListener('submit',e=>{e.preventDefault();action(rankings);});
if(instructor)byId('rename-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{await api(`/api/classes/${selected}`,'PUT',{name:byId('rename-input').value});await loadClasses();await openClass(selected);feedback('Class name updated.');});});
byId('remove-class').addEventListener('click',()=>{if(selected===null)return;if(!confirm(instructor?'Delete this class and its memberships? Individual typing results will be kept.':'Leave this class? Your personal typing results will be kept.'))return;action(async()=>{await api(`${instructor?'/api/classes':'/api/class-memberships'}/${selected}`,'DELETE');selected=null;byId('class-details').hidden=true;await loadClasses();feedback(instructor?'Class deleted.':'You left the class.');});});
action(loadClasses);

'use strict';
const workspace = document.querySelector('#class-workspace');
const byId = id => document.getElementById(id);
const instructor = workspace.dataset.role === 'instructor';
let selected = null, classes = [], busy = false;
byId('monthly-month').value=new Date().toISOString().slice(0,7);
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
  rows.forEach(row=>{const tr=body.insertRow();row.forEach((value,i)=>{const cell=tr.insertCell();cell.textContent=value??'—';if(headers[i]==='Trend')cell.className='trend-'+String(value).toLowerCase().replaceAll(' ','-');});});target.append(t);
}
// Search and sort the authorized dataset before slicing it into pages.
function filteredPages(items, toolsId, navId, render, choices, searchKeys, trends=false) {
  const tools=byId(toolsId),nav=byId(navId);tools.replaceChildren();tools.hidden=!items.length;
  const search=document.createElement('input');search.type='search';search.placeholder='Search by name';search.setAttribute('aria-label','Search by name');
  const sort=document.createElement('select');sort.setAttribute('aria-label','Sort results');
  choices.forEach(([label],index)=>{const option=element('option',label);option.value=String(index);sort.append(option);});
  const label=element('label','Search');label.append(search);const sortLabel=element('label','Sort by');sortLabel.append(sort);tools.append(label,sortLabel);
  let trend;
  if(trends){trend=document.createElement('select');for(const t of ['All trends','Improved','Declined','Stable','No prior data','No tests'])trend.append(element('option',t));const tl=element('label','Performance');tl.append(trend);tools.append(tl);}
  const update=()=>{const q=search.value.trim().toLowerCase();let rows=items.filter(r=>searchKeys.some(k=>String(r[k]??'').toLowerCase().includes(q))&&(!trend||trend.value==='All trends'||r.trend===trend.value));const compare=choices[Number(sort.value)][1];if(compare)rows.sort(compare);window.paginate(rows,nav,render);};
  search.addEventListener('input',update);sort.addEventListener('change',update);if(trend)trend.addEventListener('change',update);update();
}
const nameOrder=(a,b)=>a.name.localeCompare(b.name);
const highest=key=>(a,b)=>a[key]==null?(b[key]==null?nameOrder(a,b):1):b[key]==null?-1:b[key]-a[key]||nameOrder(a,b);
const lowest=key=>(a,b)=>a[key]==null?(b[key]==null?nameOrder(a,b):1):b[key]==null?-1:a[key]-b[key]||nameOrder(a,b);
async function loadClasses() {
  classes=await api('/api/classes');const list=byId('class-list');list.replaceChildren();
  if(!classes.length) list.append(element('p',instructor?'No classes yet. Create your first class.':'No classes yet. Ask your instructor for a code.','muted'));
  filteredPages(classes,'class-tools','class-pages',page=>{list.replaceChildren();if(!page.length)list.append(element('p',classes.length?'No matching classes.':instructor?'No classes yet. Create your first class.':'No classes yet. Ask your instructor for a code.','muted'));page.forEach(c=>{const card=element('article','');card.append(element('h2',c.name),element('p',`${c.member_count} enrolled · ${c.instructor}`,'muted'));
    if(instructor)card.append(element('p',`Code: ${c.code}`,'class-code'));
    const button=element('button','Open class','secondary');button.type='button';button.addEventListener('click',()=>action(async()=>{await openClass(c.id); }));card.append(button);list.append(card);});},[['Newest first',null],['Name A–Z',nameOrder],['Most enrolled',highest('member_count')]],['name','instructor']);
}
async function rankings() {
  if(selected===null)return;
  const query=new URLSearchParams({level:byId('ranking-level').value,duration:byId('ranking-duration').value});
  byId('leaderboard').textContent='Loading rankings…';byId('ranking-tools').hidden=true;byId('ranking-pages').hidden=true;
  try {const rows=await api(`/api/classes/${selected}/leaderboard?${query}`);filteredPages(rows,'ranking-tools','ranking-pages',page=>table(byId('leaderboard'),['Rank','Student','WPM','Accuracy'],page.map(r=>[r.rank,r.name,r.wpm,`${r.accuracy}%`]),'No matching ranked students.'),[['Rank',null],['Name A–Z',nameOrder],['Accuracy',highest('accuracy')]],['name']);}
  catch(err){byId('leaderboard').textContent='Unable to load rankings.';throw err;}
}
async function openClass(id) {
  const c=classes.find(c=>c.id===id);if(!c)return;selected=id;
  byId('selected-name').textContent=c.name;byId('class-details').hidden=false;
  for(const key of ['leaderboard','ranking-pages','ranking-tools','monthly-summary','monthly-trends','monthly-highlights','monthly-history','monthly-table','monthly-pages','monthly-tools'])byId(key).replaceChildren();
  for(const link of ['monthly-export','monthly-print'].map(byId).filter(Boolean)){link.hidden=true;link.removeAttribute('href');}
  if(instructor){byId('rename-input').value=c.name;byId('class-members').textContent='Loading students…';byId('member-tools').hidden=true;byId('member-pages').hidden=true;
    const rows=await api(`/api/classes/${id}/members`);filteredPages(rows,'member-tools','member-pages',page=>table(byId('class-members'),['Student','Timed tests','Avg. WPM','Avg. accuracy'],page.map(r=>[r.name,r.tests,r.average_wpm,r.average_accuracy===null?'—':`${r.average_accuracy}%`]),'No matching students.'),[['Name A–Z',nameOrder],['Average WPM',highest('average_wpm')],['Accuracy',highest('average_accuracy')],['Most tests',highest('tests')]],['name']);}
  await rankings(); await monthly();
}
async function action(fn) {
  if(busy)return;busy=true;feedback('');workspace.querySelectorAll('button').forEach(b=>b.disabled=true);
  try{await fn();}catch(err){feedback(err.message,true);}finally{busy=false;workspace.querySelectorAll('button').forEach(b=>b.disabled=b.dataset.pageDisabled==='true');}
}
byId('class-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
  const input=byId('class-input');const result=await api(instructor?'/api/classes':'/api/class-memberships','POST',instructor?{name:input.value}:{code:input.value});input.value='';await loadClasses();await openClass(result.id);feedback(instructor?'Class created. Share its code with students.':'You joined the class.');});});
byId('ranking-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{await rankings();await monthly();});});
if(instructor)byId('rename-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{await api(`/api/classes/${selected}`,'PUT',{name:byId('rename-input').value});await loadClasses();await openClass(selected);feedback('Class name updated.');});});
byId('remove-class').addEventListener('click',()=>{if(selected===null)return;if(!confirm(instructor?'Delete this class and its memberships? Individual typing results will be kept.':'Leave this class? Your personal typing results will be kept.'))return;action(async()=>{await api(`${instructor?'/api/classes':'/api/class-memberships'}/${selected}`,'DELETE');selected=null;byId('class-details').hidden=true;await loadClasses();feedback(instructor?'Class deleted.':'You left the class.');});});
function renderMonthlyHighlights(rows){
  const target=byId('monthly-highlights');const best=rows.find(r=>r.rank===1), improved=rows.filter(r=>r.trend==='Improved').sort(highest('change_wpm'))[0], declined=rows.filter(r=>r.trend==='Declined').sort(lowest('change_wpm'))[0];
  for(const [label,row,detail,cls] of [['Highest average WPM',best,best?`${best.wpm} WPM`:'No qualifying tests',''],['Most improved',improved,improved?`+${improved.change_wpm} WPM`:'No recorded improvement','trend-improved'],['Largest decline',declined,declined?`${declined.change_wpm} WPM`:'No recorded decline','trend-declined']]){const card=element('div','','monthly-highlight');card.append(element('span',label,'muted'),element('strong',row?.name??'—'),element('span',detail,cls));target.append(card);}
}
function renderMonthlyHistory(history){
  const target=byId('monthly-history');target.append(element('h3','Class performance over time'),element('p','Up to six UTC months, using the same timed-test filters and current class membership. Missing months are not zero scores.','muted'));const charts=element('div','','month-chart-grid');target.append(charts);
  const max=Math.max(1,...history.map(r=>r.average_wpm??0));
  for(const [heading,key,unit,limit] of [['Average WPM','average_wpm',' WPM',max],['Average accuracy','average_accuracy','%',100]]){
    const section=element('div','','month-chart');section.append(element('h4',heading));
    for(const r of history){const row=element('div','','month-chart-row');row.append(element('span',r.month));const track=element('div','','month-track');if(r[key]!==null){const fill=element('div','','month-fill');fill.style.width=`${Math.max(0,Math.min(100,r[key]/limit*100))}%`;track.append(fill);}row.append(track,element('span',r[key]===null?'No tests':`${r[key]}${unit}`));section.append(row);}
    charts.append(section);
  }
}
async function monthly(){
  if(selected===null)return;
  const summary=byId('monthly-summary'),target=byId('monthly-table'),nav=byId('monthly-pages');summary.replaceChildren();byId('monthly-trends').replaceChildren();byId('monthly-highlights').replaceChildren();byId('monthly-history').replaceChildren();byId('monthly-tools').hidden=true;const exportLink=byId('monthly-export'),printLink=byId('monthly-print');for(const link of [exportLink,printLink].filter(Boolean)){link.hidden=true;link.removeAttribute('href');}target.textContent='Loading monthly analytics…';nav.hidden=true;
  try{
    const query=new URLSearchParams({month:byId('monthly-month').value,level:byId('ranking-level').value,duration:byId('ranking-duration').value});
    const data=await api(`/api/classes/${selected}/monthly?${query}`), s=data.summary;
    for(const [label,value] of [['Active students',`${s.active_students}/${s.total_students}`],['Class avg. WPM',s.average_wpm],['Class avg. accuracy',s.average_accuracy===null?null:s.average_accuracy+'%'],['Timed tests',s.tests],['Improved',s.improved],['Declined',s.declined]]) {const card=element('div','');card.append(element('span',label,'muted'),element('strong',value??'—'));summary.append(card);}
    const trends=byId('monthly-trends');
    for(const name of ['Improved','Declined','Stable','No prior data','No tests']){const count=data.students.filter(r=>r.trend===name).length;const line=element('div','');const label=element('span',`${name} (${count})`);const meter=document.createElement('meter');meter.min=0;meter.max=Math.max(1,s.total_students);meter.value=count;meter.setAttribute('aria-label',name+' students');meter.className='trend-meter trend-'+name.toLowerCase().replaceAll(' ','-');line.append(label,meter);trends.append(line);}
    renderMonthlyHighlights(data.students);renderMonthlyHistory(data.history);
    if(exportLink){exportLink.href=`/api/classes/${selected}/monthly.csv?${query}`;exportLink.hidden=false;exportLink.textContent='Export full monthly CSV';}if(printLink){printLink.href=`/classes/${selected}/monthly-report?${query}`;printLink.hidden=false;}
    filteredPages(data.students,'monthly-tools','monthly-pages',page=>table(target,['Rank','Student','Tests','Avg. WPM','Accuracy','Previous WPM','Change','Trend'],page.map(r=>[r.rank,r.name,r.tests,r.wpm,r.accuracy===null?null:r.accuracy+'%',r.previous_wpm,r.change_wpm===null?null:(r.change_wpm>0?'+':'')+r.change_wpm,r.trend]),'No matching students.'),[['Rank',null],['Name A–Z',nameOrder],['Average accuracy',highest('accuracy')],['Most improved',highest('change_wpm')],['Largest decline',lowest('change_wpm')]],['name'],true);
  }catch(e){target.textContent='Unable to load monthly analytics.';throw e;}
}
byId('monthly-form').addEventListener('submit',e=>{e.preventDefault();action(monthly);});
action(loadClasses);

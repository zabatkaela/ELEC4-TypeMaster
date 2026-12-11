"use strict";
// Paginate already-authorized records without changing existing JSON contracts.
window.paginate = function(items, nav, render, size=10) {
  let page=0; const pages=Math.max(1,Math.ceil(items.length/size));
  function draw(){
    render(items.slice(page*size,(page+1)*size)); nav.replaceChildren(); nav.hidden=items.length<=size;
    if(nav.hidden)return;
    const prev=document.createElement('button'), next=document.createElement('button'), info=document.createElement('span');
    for(const b of [prev,next]){b.type='button';b.className='secondary';}
    prev.textContent='Previous';next.textContent='Next';prev.disabled=page===0;next.disabled=page===pages-1;
    prev.dataset.pageDisabled=String(prev.disabled);next.dataset.pageDisabled=String(next.disabled);
    info.textContent=`${page*size+1}–${Math.min((page+1)*size,items.length)} of ${items.length} · Page ${page+1}/${pages}`;
    info.setAttribute('aria-live','polite');prev.onclick=()=>{if(page>0){page--;draw();}};next.onclick=()=>{if(page<pages-1){page++;draw();}};
    nav.append(prev,info,next);
  } draw();
};

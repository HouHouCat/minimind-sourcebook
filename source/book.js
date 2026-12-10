const root=document.documentElement;
const pages=[...document.querySelectorAll('.page')];
const sideLinks=[...document.querySelectorAll('.toc a')];
const find=document.querySelector('#search');
const side=document.querySelector('.sidebar');
const mobileButton=document.querySelector('.mnav');
const names={home:'全书导读',route:'十天学习路线',run:'实验包与运行说明',sources:'版本与出处'};
let part='t';
const searchText=Object.fromEntries(sideLinks.map(a=>{
  const n=a.dataset.n;
  return [n,(a.textContent+' '+document.querySelector('#t'+n).textContent+' '+[...document.querySelectorAll('#c'+n+' .file')].map(i=>i.textContent).join(' ')).toLowerCase()];
}));
function closeMenu(){side.classList.remove('open');mobileButton.setAttribute('aria-expanded','false')}
function show(){
  const requested=location.hash.slice(1);
  if(requested==='main'){document.querySelector('#main').focus();if(document.querySelector('.page.active'))return}
  const anchor=document.getElementById(requested);
  const target=anchor?.closest('.page')||pages[0];
  pages.forEach(p=>p.classList.toggle('active',p===target));
  const match=/^([tc])(\d\d)$/.exec(target.id);
  if(match)part=match[1];
  for(const a of sideLinks){
    a.href='#'+part+a.dataset.n;
    const selected=!!match&&match[2]===a.dataset.n;
    a.classList.toggle('on',selected);
    if(selected)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
  }
  document.querySelector('#crumb').textContent=match?(part==='c'?'代码精读':'理论教学')+' / '+match[2]+' of 24':names[target.id];
  closeMenu();
  if(anchor && anchor!==target && anchor.closest('.page')){
    const version=anchor.closest('[data-version]');
    if(version)selectVersion(version.closest('.lab-panel'),version.dataset.version);
    for(let el=anchor.parentElement;el && el!==target;el=el.parentElement){
      if(el.tagName==='DETAILS')el.open=true;
    }
    if(anchor.matches('.read-row[data-line]'))selectRow(anchor);
    anchor.scrollIntoView({block:'start'});
  }else window.scrollTo(0,0);
}
function filter(){
  let visible=0;
  for(const a of sideLinks){
    a.hidden=!searchText[a.dataset.n].includes(find.value.trim().toLowerCase());
    if(!a.hidden)visible++;
  }
  document.querySelector('#empty').hidden=visible>0;
  for(const g of document.querySelectorAll('.toc .group')){
    let item=g.nextElementSibling,any=false;
    while(item&&item.matches('a')){any ||= !item.hidden;item=item.nextElementSibling}
    g.hidden=!any;
  }
}
find.addEventListener('input',filter);
mobileButton.addEventListener('click',()=>{const on=side.classList.toggle('open');mobileButton.setAttribute('aria-expanded',String(on))});
document.addEventListener('click',async event=>{
  const a=event.target.closest('a');
  if(a && a.getAttribute('href')===location.hash) {
    if(a.classList.contains('trace-link'))show();
    else closeMenu();
  }
  const choice=event.target.closest('[data-case]');
  if(choice){
    const figure=choice.closest('.figure-card');
    for(const button of figure.querySelectorAll('[data-case]'))button.setAttribute('aria-pressed',String(button===choice));
    for(const board of figure.querySelectorAll('[data-board]'))board.hidden=board.dataset.board!==choice.dataset.case;
  }
  const mode=event.target.closest('[data-mode]');
  if(mode){
    const lab=mode.closest('.lab-panel');
    selectVersion(lab,mode.dataset.mode);
    if(location.hash.startsWith('#'+lab.id+'-'))history.replaceState(null,'','#'+lab.id);
  }
  const row=event.target.closest('.read-row[data-line]');
  if(row)selectRow(row);
  const action=event.target.closest('[data-read]');
  if(action){
    const reading=action.closest('.reading');
    if(action.dataset.read==='notes'){
      const hide=reading.classList.toggle('no-notes');
      action.setAttribute('aria-pressed',String(!hide));
      action.textContent=hide?'显示行注':'隐藏行注';
    }else{
      moveRow(reading,action.dataset.read==='next'?1:-1,true);
    }
  }
  const button=event.target.closest('.copy');if(!button)return;
  const reading=button.closest('.reading');
  const txt=Array.from(reading.querySelectorAll('.code-text'),node=>node.textContent).join('\n');
  let ok=false;
  try{await navigator.clipboard.writeText(txt);ok=true}catch{
    const area=document.createElement('textarea');area.value=txt;document.body.append(area);area.select();
    try{ok=document.execCommand('copy')}catch{}area.remove();button.focus();
  }
  button.textContent=ok?'已复制':'请选中代码复制';setTimeout(()=>button.textContent='复制代码',1600);
});
for(const el of document.querySelectorAll('#kvheads,#batch,#length')){
  el.addEventListener('change',()=>{
    const val=id=>Number(document.getElementById(id).value);
    document.getElementById('kvout').textContent=2*8*val('batch')*val('length')*val('kvheads')*96*2/(1024**2)+' MiB';
  });
}
document.querySelector('#position').addEventListener('input',event=>{
  const t=Number(event.target.value),ids=[1,2,3,4,5,6];
  document.querySelector('#maskout').textContent='读到 ['+ids.slice(0,t+1).join(', ')+']，位置 '+t+(t<5?' 的 logits 预测 '+ids[t+1]+'。':' 没有下一词标签，此行不计损失。');
});
const guessButtons=[...document.querySelectorAll('[data-guess]')];
const guessWords=guessButtons.map(button=>button.textContent);
for(const button of guessButtons){
  button.addEventListener('click',()=>{
    const index=Number(button.dataset.guess);
    for(const choice of guessButtons)choice.setAttribute('aria-pressed',String(choice===button));
    const prefix=guessWords.slice(0,index+1).join(' ');
    const next=guessWords[index+1];
    document.querySelector('#guess-result').textContent=next
      ? `读到「${prefix}」。下一格的正确答案是「${next}」。`
      : `读到「${prefix}」。原句到此为止，这一格没有给出后续答案。`;
  });
}
function selectVersion(lab,mode){
  lab.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
  lab.querySelectorAll('[data-version]').forEach(panel=>panel.hidden=panel.dataset.version!==mode);
}
function selectRow(row){
  const reading=row.closest('.reading');
  const previous=reading.querySelector('.active-line');
  if(previous && previous!==row){
    previous.classList.remove('active-line');
    const oldButton=previous.querySelector('.ln-select');
    oldButton.removeAttribute('aria-current');oldButton.tabIndex=-1;
  }
  row.classList.add('active-line');
  const chosen=row.querySelector('.ln-select');
  chosen.setAttribute('aria-current','step');chosen.tabIndex=0;
  const lines=reading.querySelectorAll('.read-row[data-line]');
  reading.querySelector('[data-read=previous]').disabled=lines[0]===row;
  reading.querySelector('[data-read=next]').disabled=lines[lines.length-1]===row;
}
function moveRow(reading,step,focus){
  const rows=Array.from(reading.querySelectorAll('.read-row[data-line]'));
  const current=reading.querySelector('.active-line');
  const next=rows[Math.max(0,Math.min(rows.length-1,rows.indexOf(current)+step))];
  selectRow(next);
  if(focus)next.querySelector('.ln-select').focus({preventScroll:true});
  next.scrollIntoView({block:'nearest'});
}
document.addEventListener('keydown',event=>{
  if(!event.target.matches('.ln-select') || !['ArrowUp','ArrowDown'].includes(event.key))return;
  event.preventDefault();
  moveRow(event.target.closest('.reading'),event.key==='ArrowDown'?1:-1,true);
});
for(const reading of document.querySelectorAll('.reading')){
  reading.querySelectorAll('.ln-select').forEach(b=>b.tabIndex=-1);
  selectRow(reading.querySelector('.read-row[data-line]'));
}
const detailsState=new Map();
window.addEventListener('beforeprint',()=>{document.querySelectorAll('details').forEach(d=>{detailsState.set(d,d.open);d.open=true})});
window.addEventListener('afterprint',()=>{detailsState.forEach((open,d)=>d.open=open);detailsState.clear()});
root.classList.add('js');show();window.addEventListener('hashchange',show);

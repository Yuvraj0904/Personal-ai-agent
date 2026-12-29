'use strict';
const $ = id => document.getElementById(id);
const message = $('message'), thread = $('thread'), sheet = $('sheet'), details = $('details');
const tools = {
  auto: ['Sparkles','Automatic','Let Gemini choose the tools','What’s on your mind?'],
  get_weather: ['CloudSun','Weather','Check current conditions by city','Enter a city, e.g. Chennai'],
  calculate: ['Calculator','Calculate','Add, subtract, multiply or divide two numbers','Try 4800 * 0.25'],
  web_search: ['Globe','Search web','Find three relevant web results','What are you looking for?'],
  get_current_datetime: ['Clock3','Date & time','Read the local clock'],
  save_note: ['PenLine','Take a note','Save a title and a thought'],
  get_notes: ['NotebookText','Notes','Read notes stored on this device']
};
function node(tag, text, cls) {
  const out = document.createElement(tag);
  if (text) out.textContent = text;
  if (cls) out.className = cls;
  return out;
}
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use = document.createElementNS(svg.namespaceURI,'use');
  use.setAttribute('href','#'+name);
  svg.append(use);
  svg.setAttribute('aria-hidden','true');
  return svg;
}
document.querySelectorAll('[data-icon]').forEach(n => n.replaceWith(icon(n.dataset.icon)));
function button(name, label, run, cls='item') {
  const b=node('button',null,cls);
  b.type='button';
  b.append(icon(name),node('span',label));
  b.onclick=run;
  return b;
}
function read(key, fallback) {
  try {return JSON.parse(localStorage.getItem('afterglow.'+key)) ?? fallback}
  catch {return fallback}
}
function write(key,value){
  try {localStorage.setItem('afterglow.'+key,JSON.stringify(value))}
  catch {notify('Browser storage unavailable. Changes last until you reload.')}
}
let timer, busy=false, tool='auto', remember=read('memory',false);
let chats=read('chats',[]),current=null;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let still=reduced.matches || !read('motion',true);
function notify(text){
  clearTimeout(timer);
  $('toast').textContent=text;
  $('toast').hidden=false;
  timer=setTimeout(()=>$('toast').hidden=true,3800);
}
function greet(){
  const d=new Date();
  $('today').textContent=d.toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'});
  $('greeting').textContent=d.getHours()<12?'Good morning,':d.getHours()<17?'Good afternoon,':'Good evening,';
  $('person').textContent=read('name','Yuvraj');
}
greet();
async function api(path,data) {
  const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
  const result=await res.json();
  if(!res.ok||result.error)throw Error(result.error||'Request unsuccessful.');
  return result;
}
function openSheet(title){
  $('sheetTitle').textContent=title;
  details.replaceChildren();
  if(!sheet.open)sheet.showModal();
  sheet.scrollTop=0;
}
$('close').onclick=()=>sheet.close();
sheet.addEventListener('click',e=>{if(e.target===sheet && e.clientX<sheet.getBoundingClientRect().left)sheet.close()});
function updateMemory(){
  $('memory').setAttribute('aria-pressed',String(remember));
  $('memory').title=remember?'Long-term memory on. Click to disable.':'Long-term memory off. Click to enable.';
}
updateMemory();
$('memory').onclick=()=>{
  remember=!remember;
  write('memory',remember);updateMemory();
  notify(remember?'Mem0 enabled for future Gemini messages.':'Long-term memory off. The current chat still has context.');
};
function resetMode(name='auto'){
  tool=name;
  $('toolLabel').textContent=name==='auto'?'Tools':tools[name][1];
  message.placeholder=tools[name][3];
  $('memory').hidden=name!=='auto';
}
function pick(name){
  if(busy)return notify('Wait for the current reply.');
  sheet.close();
  if(name==='save_note')return editNote();
  if(name==='get_notes')return showNotes();
  if(name==='get_current_datetime')return send('What is the local time?',name);
  resetMode(name);
  window.scrollTo(0,0);
  message.focus({preventScroll:true});
}
function toolMenu(){
  openSheet('Choose a tool');
  for(const [key,[glyph,title,hint]] of Object.entries(tools)){
    const b=button(glyph,title,()=>pick(key));
    b.lastChild.append(node('small',hint));
    if(key===tool)b.append(icon('Check'));
    details.append(b);
  }
  details.append(node('p','Direct tools skip Gemini and long-term memory. Automatic mode sends your message and recent chat to Gemini.','muted'));
}
$('tools').onclick=toolMenu;
for(const [key,[glyph,title,hint]] of Object.entries(tools).slice(1)){
  const b=node('button');
  b.dataset.tool=key;
  b.append(icon(glyph),node('strong',title),node('small',hint),icon('ArrowUpRight'));
  $('grid').append(b);
}
for(const b of document.querySelectorAll('[data-tool]')){
  b.onclick=e=>{
    shatter(b,e);
    if(b.closest('#grid')&&!still)setTimeout(()=>pick(b.dataset.tool),320);
    else pick(b.dataset.tool);
  };
}
function chatView(active){
  document.body.classList.toggle('chatting',active);
  thread.hidden=!active;
  window.scrollTo({top:0,behavior:'instant'});
}
function start(){
  if(busy)return notify('Wait for the current reply.');
  sheet.close();current=null;thread.replaceChildren();message.value='';
  fit();resetMode();chatView(false);greet();
}
$('new').onclick=()=>{start();message.focus()};
document.querySelector('.brand').onclick=e=>{e.preventDefault();start()};
$('history').onclick=()=>{
  openSheet('History');
  details.append(node('p','The last 20 chats are saved in this browser. Removing one leaves notes and Mem0 memories intact.','muted'));
  if(!chats.length)details.append(node('p','No conversations yet.','item'));
  for(const chat of chats){
    const row=node('div',null,'historyRow');
    const b=button('MessageSquare',chat.title,()=>{
      if(busy)return;
      sheet.close();current=chat;resetMode();thread.replaceChildren();chatView(true);
      for(const t of chat.turns){bubble(t.query);answer(t)}
      thread.scrollTop=thread.scrollHeight;
    });
    const del=button('Trash2','',()=>{
      if(busy||!confirm('Remove this chat from this browser?'))return;
      chats=chats.filter(c=>c!==chat);
      write('chats',chats);row.remove();
      if(current===chat){start();$('history').click()}
    },'circle');
    del.setAttribute('aria-label','Remove conversation');
    row.append(b,del);details.append(row);
  }
};
function input(form,label,tag,max){
  let wrap=node('label',label),field=node(tag);
  field.required=true;field.maxLength=max;wrap.append(field);form.append(wrap);
  return field;
}
function editNote(){
  openSheet('New note');
  const form=node('form',null,'sheetform'), title=input(form,'Title','input',120), content=input(form,'Note','textarea',4000);
  const save=node('button','Save note','action'),err=node('p',null,'warn');
  form.append(save,err);details.append(form);title.focus();
  form.onsubmit=async e=>{
    e.preventDefault();save.disabled=true;
    try{await api('note',{title:title.value,content:content.value});if(form.isConnected)showNotes()}
    catch(ex){err.textContent=ex.message;save.disabled=false}
  };
}
async function showNotes(){
  openSheet('Notes');
  const list=node('div','Loading…');
  details.append(button('Plus','New note',editNote,'action'),list);
  try{
    const {notes}=await api('notes');list.replaceChildren();
    if(!notes.length)list.append(node('p','Your notebook is empty.','muted'));
    for(const note of notes){
      const card=node('div',null,'item note');
      card.append(node('strong',note.title),node('p',note.content),node('time',note.created_at));list.append(card);
    }
  }catch{list.textContent='Could not load notes. Check the local server.'}
}
$('notes').onclick=showNotes;
$('settings').onclick=async()=>{
  openSheet('Settings');
  const form=node('form',null,'sheetform'),name=input(form,'Display name','input',18);
  name.value=read('name','Yuvraj');
  form.append(node('button','Update name','action'));
  form.onsubmit=e=>{e.preventDefault();if(name.value.trim()){write('name',name.value.trim());greet();sheet.close()}};
  const state=node('p','Checking connection…','muted');
  details.append(form,button('Waves',still?'Enable motion':'Pause motion',()=>{toggleMotion();$('settings').click()}),
    button('RotateCcw','Replay paper burn',()=>{sheet.close();if(still)toggleMotion();burn()}),state,
    node('p','Chats stay in this browser. Notes are stored in notes.json. Gemini receives recent turns in automatic mode. Enabling Memory also sends messages for fact extraction and retrieval. Display name changes the greeting only.','muted'));
  try{state.textContent=(await api('status')).configured?'Gemini key configured.':'Gemini needs GEMINI_API_KEY in .env. Direct tools are available.'}
  catch{state.textContent='Local server unavailable.'}
};
function bubble(text){
  const n=node('div',text,'bubble mine');thread.append(n);return n;
}
function format(box,text){
  const parts=text.split(/(```[\s\S]*?```|\*\*[^*]+\*\*|https?:\/\/[^\s<>()]+)/g);
  for(const p of parts){
    if(p.startsWith('```'))box.append(node('pre',p.slice(3,-3).replace(/^\w*\n/,'')));
    else if(p.startsWith('**')&&p.endsWith('**'))box.append(node('strong',p.slice(2,-2)));
    else if(/^https?:\/\//.test(p)){const a=node('a',p);a.href=p;a.target='_blank';a.rel='noopener noreferrer';box.append(a)}
    else box.append(p);
  }
}
function answer(t){
  const n=node('div',null,'bubble'),brand=node('div',null,'author');
  const copy=button('Copy','',async()=>{
    try{await navigator.clipboard.writeText(t.answer);notify('Reply copied.')}catch{notify('Select the reply to copy it.')}
  },'');
  copy.setAttribute('aria-label','Copy answer');
  brand.append(icon('mark'),'Afterglow',copy);n.append(brand);
  for(const step of t.steps||[]){
    if(step.result===t.answer)continue;
    const trace=node('details');
    trace.append(node('summary',tools[step.name]?.[1]||step.name),node('pre',step.result));n.append(trace);
  }
  format(n,t.answer);
  for(const warning of t.warnings||[])n.append(node('p',warning,'warn'));
  thread.append(n);
}
function fit(){message.style.height='auto';message.style.height=Math.min(120,message.scrollHeight)+'px'}
message.oninput=fit;
message.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('composer').requestSubmit()}};
$('composer').onsubmit=e=>{e.preventDefault();send(message.value.trim(),tool)};
async function send(query,mode){
  if(!query||busy)return;
  busy=true;$('send').disabled=true;
  const before=current?.turns||[];
  const history=before.slice(-10).flatMap(t=>[{role:'user',content:t.query},{role:'assistant',content:t.answer.slice(0,6000)}]);
  chatView(true);message.value='';fit();resetMode();
  const sent=bubble(query);
  const status=node('div',null,'author');
  const spinner=icon('LoaderCircle');spinner.classList.add('spin');
  status.append(spinner,mode==='auto'?'Thinking…':tools[mode][1]+'…');thread.append(status);thread.scrollTop=thread.scrollHeight;
  try{
    const reply=await api('chat',{query,tool:mode,history,memory:remember});
    status.remove();
    const turn={query,...reply};
    answer(turn);
    current??={title:query.slice(0,65),turns:[]};
    current.turns=[...before,turn].slice(-40);
    chats=[current,...chats.filter(c=>c!==current)].slice(0,20);
    write('chats',chats);
  }catch(ex){
    status.remove();sent.remove();
    if(!before.length)chatView(false);
    if(!message.value){message.value=query;fit();resetMode(mode==='get_current_datetime'?'auto':mode)}
    notify(ex.message||'Could not reach Afterglow.');
  }finally{busy=false;$('send').disabled=false;thread.scrollTop=thread.scrollHeight}
}

// All decorative layers are pointer-transparent. A single clock drives ambient motion.
function surface(canvas){
  const w=canvas.clientWidth, h=canvas.clientHeight, scale=Math.min(devicePixelRatio||1,1.5,1100/(w||1));
  canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
  const g=canvas.getContext('2d');
  g.scale(scale,scale);
  return {g,w,h};
}

// A broken, glowing edge consumes a temporary charcoal sheet.
let burnFrame;
function burn(){
  cancelAnimationFrame(burnFrame);
  const paper=$('paper');clearTimeout(burn.stop);burn.stop=setTimeout(()=>{paper.hidden=true},1900);
  paper.hidden=false;
  const {g,w,h}=surface(paper);
  if(still){paper.hidden=true;return}
  const start=performance.now(), noise=Array.from({length:347},()=>Math.random());
  function paint(now){
    const t=Math.max(0,(now-start)/1450);
    if(t>=1||still){paper.hidden=true;paper.width=1;return}
    g.clearRect(0,0,w,h);
    const edge=new Path2D();
    for(let x=-10;x<w+12;x+=3){
      const y=h*(1.6*t-.31+.27*(x/w-.5)+.041*Math.sin(x/66+5*t)+.013*Math.cos(x/16-8*t))
        +Math.sin(x/5)*5+noise[(x+10)%347]*8;
      if(x===-10)edge.moveTo(x,y);else edge.lineTo(x,y);
      if(noise[(x+10)%313]>.86){
        g.fillStyle='#ffbb76';g.fillRect(x,y-(t*210+x*7)%72,1.6,2.8);
      }
    }
    const cover=new Path2D(edge);cover.lineTo(w+18,h+10);cover.lineTo(-18,h+10);
    g.fillStyle='#171717';g.fill(cover);
    g.shadowColor='#ff652a';g.shadowBlur=10;g.lineWidth=9;g.strokeStyle='#A31C18';g.stroke(edge);
    g.shadowBlur=5;g.lineWidth=2;g.strokeStyle='#ffd190';g.stroke(edge);g.shadowBlur=0;
    burnFrame=requestAnimationFrame(paint);
  }
  paint(start);
}

// A ring of triangles falls away from the point where a tool was selected.
function shatter(b,e){
  if(still)return;
  const r=b.getBoundingClientRect(),x=e.detail?e.clientX-r.left:r.width/2,y=e.detail?e.clientY-r.top:r.height/2;
  const c=node('canvas');c.setAttribute('aria-hidden','true');b.append(c);
  const {g,w,h}=surface(c);
  let ring=Array(15).fill([x,y]),shards=[];
  for(const radius of [h*.42,h,Math.max(w,h)*2]){
    const next=ring.map((_,i)=>{
      const a=(i+.6*Math.random())*2*Math.PI/ring.length,dist=radius*(.8+Math.random()*.4);
      return [x+Math.cos(a)*dist,y+Math.sin(a)*dist];
    });
    for(let i=0;i<ring.length;i++){
      const j=(i+1)%ring.length;
      for(const pts of [[ring[i],next[i],next[j]],[ring[i],next[j],ring[j]]]){
        const a=2*Math.PI*(i+.5)/ring.length;
        shards.push({pts,a,speed:50+100*Math.random(),spin:Math.random()-.5});
      }
    }
    ring=next;
  }
  const start=performance.now();
  function draw(now){
    const t=Math.max(0,(now-start)/680);
    if(t>=1||still){c.remove();return}
    g.clearRect(0,0,w,h);
    for(const p of shards){
      g.save();g.translate(x+Math.cos(p.a)*p.speed*t*t,y+(Math.sin(p.a)*p.speed+80)*t*t);
      g.rotate(p.spin*t*t);g.beginPath();
      for(const pt of p.pts)g.lineTo(pt[0]-x,pt[1]-y);
      g.closePath();g.globalAlpha=(1-t)**2;
      g.fillStyle=p.spin>.15?'#ce443c63':'#ffebd12d';g.fill();
      g.strokeStyle='#ffe4becc';g.lineWidth=.65;g.stroke();g.restore();
    }
    requestAnimationFrame(draw);
  }
  draw(start);
}
const sparks=Array.from({length:55},()=>[Math.random(),Math.random(),Math.random()]);
let sky,cloth,tick,last=0;
function ribbons(time){
  const {g,w,h}=cloth;
  g.clearRect(0,0,w,h);
  for(let i=0;i<90;i++){
    const a=i/90;
    g.beginPath();g.moveTo(-6,h*(.42+.22*a+.18*Math.sin(a*2+time)));
    g.bezierCurveTo(.35*w,h*(.18+1.33*a),.58*w,h*(1.25-a+.22*Math.sin(time)),w+5,h*(.42+.39*Math.sin(time+a*3)));
    g.strokeStyle=i<60?'rgba(98,150,103,.18)':'rgba(196,54,36,.32)';g.stroke();
  }
}
function frame(now){
  if(still||document.hidden)return;
  tick=requestAnimationFrame(frame);
  if(now-last<38)return;
  last=now;
  const {g,w,h}=sky;
  g.clearRect(0,0,w,h);
  if(scrollY<h){
    for(const [x,y,k] of sparks){
      const a=(y+now*(.000025+k*.000032))%1;
      g.fillStyle='rgba(255,158,84,'+(.72*Math.sin(a*Math.PI)*k)+')';
      g.beginPath();g.arc(x*w+Math.sin(now*.0009+20*k)*17,h*(1-.72*a),.65+1.4*k,0,Math.PI*2);g.fill();
    }
  }
  if(scrollY>0)ribbons(now*.00043);
}
function parallax(){
  const k=still?0:Math.min(1,scrollY/innerHeight);
  document.querySelector('.landscape').style.transform='translateY('+k*11+'%) scale('+(1+k*.09)+')';
}
function resize(){
  sky=surface($('embers'));cloth=surface($('silk'));ribbons(0);parallax();
}
function syncMotion(){
  document.documentElement.classList.toggle('still',still);
  $('motion').querySelector('span').textContent=still?'Motion off':'Motion on';
  $('motion').setAttribute('aria-pressed',String(!still));
  cancelAnimationFrame(tick);resize();
  if(!still)tick=requestAnimationFrame(frame);
}
function toggleMotion(){still=!still;write('motion',!still);syncMotion()}
$('motion').onclick=toggleMotion;
addEventListener('scroll',parallax,{passive:true});
addEventListener('resize',resize);
document.addEventListener('visibilitychange',syncMotion);
reduced.addEventListener('change',()=>{still=reduced.matches;syncMotion()});
syncMotion();
burn();

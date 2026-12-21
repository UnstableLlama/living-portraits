'use strict';
const $ = id => document.getElementById(id);
const offline=location.protocol==='file:';
const token = document.querySelector('meta[name=session]').content;
let source, vertical=true, presets, busy=false, demo=true, current='', drag, x=.5, y=.5;
async function post(route, body={}) {
  const response = await fetch(route,{method:'POST',headers:{'X-Portrait':token,'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data=await response.json();
  if(!response.ok) throw Error(data.error || 'Restart Living Portraits.');
}
function ready(){
  $('go').disabled=demo || busy || !source || !$('prompt').value.trim();
}
function draw(){
  if(!presets)return;
  const [a,b]=presets[$('preset').value], w=vertical?b:a,h=vertical?a:b;
  $('tall').setAttribute('aria-pressed',String(vertical));
  $('wide').setAttribute('aria-pressed',String(!vertical));
  $('size').textContent=w+' × '+h+' pixels · '+(a===416?'Try this first on 4 GB GPUs.':'Requires more memory.');
  if(!source)return;
  const c=$('photo'), ctx=c.getContext('2d');
  c.width=w;c.height=h;
  const scale=Math.max(w/source.width,h/source.height);
  ctx.fillStyle='#191829';ctx.fillRect(0,0,w,h);
  ctx.drawImage(source,(w-source.width*scale)*x,(h-source.height*scale)*y,source.width*scale,source.height*scale);
  c.hidden=false;$('empty').hidden=true;$('movie').hidden=true;$('movie').pause();
  $('change').hidden=false;
  $('hint').textContent='Drag to adjust the crop.';
  $('crop').hidden=!demo;
  ready();
}
$('crop').onclick=()=>{
  const a=document.createElement('a');
  a.download='portrait-'+$('photo').width+'x'+$('photo').height+'.png';
  a.href=$('photo').toDataURL('image/png');
  a.click();
};
$('photo').onpointerdown=e=>{
  const c=$('photo'),scale=Math.max(c.width/source.width,c.height/source.height)*Math.min(c.clientWidth/c.width,c.clientHeight/c.height);
  c.setPointerCapture(e.pointerId);
  drag={x:e.clientX,y:e.clientY,dx:x,dy:y,w:scale*source.width,h:scale*source.height};
};
$('photo').onpointermove=e=>{
  if(!drag)return;
  const c=$('photo'),r=Math.min(c.clientWidth/c.width,c.clientHeight/c.height);
  const clamp=v=>Math.max(0,Math.min(1,v));
  if(drag.w-c.width*r>1)x=clamp(drag.dx-(e.clientX-drag.x)/(drag.w-c.width*r));
  if(drag.h-c.height*r>1)y=clamp(drag.dy-(e.clientY-drag.y)/(drag.h-c.height*r));
  draw();
};
$('photo').onlostpointercapture=()=>drag=null;
async function load(file){
  if(!file || busy)return;
  try{
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>25000000)throw Error();
    const im=await createImageBitmap(file);
    if(source)source.close();
    source=im;x=y=.5;vertical=im.height>=im.width;
    $('message').textContent='';draw();
  }catch{$('message').textContent='Choose a JPEG, PNG or WebP under 25 MB.';}
}
$('pick').onclick=$('change').onclick=()=>$('file').click();
$('file').onchange=()=>{load($('file').files[0]);$('file').value='';};
$('stage').ondragover=e=>{e.preventDefault();$('stage').classList.add('over');};
$('stage').ondragleave=()=>$('stage').classList.remove('over');
$('stage').ondrop=e=>{e.preventDefault();$('stage').classList.remove('over');load(e.dataTransfer.files[0]);};
$('prompt').oninput=ready;
document.querySelectorAll('[data-text]').forEach(b=>b.onclick=()=>{$('prompt').value=b.dataset.text;ready();});
$('preset').onchange=draw;
$('wide').onclick=()=>{vertical=false;draw();};
$('tall').onclick=()=>{vertical=true;draw();};
function running(value){
  busy=value;
  document.querySelectorAll('form button:not(#cancel),select,textarea,#change,#pick').forEach(el=>el.disabled=value);
  $('go').hidden=value;$('cancel').hidden=!value;ready();
}
async function status(){
  try{
    const s=offline ? {
      demo:true, busy:false, presets:{preview:[416,256,49],standard:[640,352,73],quality:[832,480,121]}
    } : await (await fetch('/status')).json();
    demo=s.demo;presets=s.presets;
    $('exit').hidden=offline;
    $('mode').textContent=demo?'Preview only':'Local engine';
    if(!$('size').textContent)draw();
    running(s.busy);
    if(busy){
      const sec=Math.max(0,Math.floor(Date.now()/1000-s.start));
      $('message').textContent=s.stage+' · '+Math.floor(sec/60)+'m '+sec%60+'s';
      setTimeout(status,1500);
    }else if(s.error)$('message').textContent=s.error;
    else if(s.result && current!==s.result){
      current=s.result;
      const link='/clip/'+encodeURIComponent(current);
      $('photo').hidden=true;$('empty').hidden=true;
      $('movie').src=link;$('movie').hidden=false;$('movie').muted=true;
      $('movie').play().catch(()=>{});
      $('save').href=link;$('save').download=current;$('save').hidden=false;
      $('hint').textContent='Saved in Clips';$('change').hidden=false;
      $('message').textContent='Your video is ready.';
    }else $('message').textContent=demo?'Interface preview only. No model is running.':s.stage==='Cancelled'?'Render cancelled.':'';
  }catch{$('message').textContent='Connection lost. Reopen the launcher.';$('mode').textContent='Offline';demo=true;ready();}
}
document.querySelector('form').onsubmit=async e=>{
  e.preventDefault();
  if($('go').disabled)return;
  draw();running(true);$('save').hidden=true;
  try{
    await post('/render',{prompt:$('prompt').value,vertical,preset:$('preset').value,image:$('photo').toDataURL().split(',')[1]});
    status();
  }catch(err){running(false);$('message').textContent=err.message;}
};
$('cancel').onclick=async()=>{await post('/cancel');$('message').textContent='Stopping…';};
$('exit').onclick=async()=>{
  if(busy&&!confirm('Stop the current render and quit?'))return;
  await post('/exit');document.body.textContent='Living Portraits closed. You can close this tab.';
};
status();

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
// Store the crop center in source coordinates, independent of output size.
let zoom=1, fitting=false;
function windowSize(c){
  const scale=Math.max(c.width/source.width,c.height/source.height)*zoom;
  return [c.width/(scale*source.width),c.height/(scale*source.height)];
}
function setZoom(percent,u=.5,v=.5){
  if(!source || busy)return;
  const [oldW,oldH]=windowSize($('photo'));
  fitting=false;
  zoom=Math.max(Number($('zoom').min),Math.min(400,Math.round(percent)))/100;
  const [newW,newH]=windowSize($('photo'));
  x+=(u-.5)*(oldW-newW);
  y+=(v-.5)*(oldH-newH);
  drag=null;
  draw();
}
$('zoom').oninput=e=>setZoom(Number(e.target.value));
$('fit').onclick=()=>{fitting=true;drag=null;draw();};
$('reset').onclick=()=>{x=y=.5;setZoom(100);};
$('photo').addEventListener('wheel',e=>{
  if(busy || !source || e.ctrlKey || !e.deltaY)return;
  const c=$('photo'),box=c.getBoundingClientRect();
  const r=Math.min(box.width/c.width,box.height/c.height);
  const u=.5+(e.clientX-box.left-box.width/2)/(c.width*r);
  const v=.5+(e.clientY-box.top-box.height/2)/(c.height*r);
  if(u<0 || u>1 || v<0 || v>1)return;
  e.preventDefault();
  const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?200:1);
  setZoom(zoom*100-Math.sign(delta)*Math.max(1,Math.min(20,Math.abs(delta)*.15)),u,v);
},{passive:false});
function draw(){
  if(!presets)return;
  const [a,b]=presets[$('preset').value], w=vertical?b:a,h=vertical?a:b;
  $('tall').setAttribute('aria-pressed',String(vertical));
  $('wide').setAttribute('aria-pressed',String(!vertical));
  $('size').textContent=w+' × '+h+' pixels · '+(a===416?'Try this first on 4 GB GPUs.':'Requires more memory.');
  if(!source)return;
  const c=$('photo'), ctx=c.getContext('2d');
  c.width=w;c.height=h;
  const fit=Math.min(w/source.width,h/source.height)/Math.max(w/source.width,h/source.height);
  $('zoom').min=Math.min(25,Math.max(1,Math.floor(fit*100)));
  if(fitting){zoom=fit;x=y=.5;}
  const [sw,sh]=windowSize(c);
  // Clamp either edge to the frame, whether the picture is larger or smaller.
  const bound=(center,span)=>{
    const limit=Math.abs(1-span)/2;
    return Math.max(.5-limit,Math.min(.5+limit,center));
  };
  x=bound(x,sw);
  y=bound(y,sh);
  ctx.fillStyle='#000';ctx.fillRect(0,0,w,h);
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(source,w*(.5-x/sw),h*(.5-y/sh),w/sw,h/sh);
  $('zoomBar').hidden=false;
  $('zoom').value=Math.round(zoom*100);
  $('amount').value=$('zoom').value+'%';
  c.hidden=false;$('empty').hidden=true;$('movie').hidden=true;$('movie').pause();
  $('change').hidden=false;
  $('hint').textContent='Drag to move · Scroll to zoom';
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
  if(busy || !e.isPrimary || e.button!==0)return;
  const c=$('photo'),r=Math.min(c.clientWidth/c.width,c.clientHeight/c.height);
  const [sw,sh]=windowSize(c);
  c.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,dx:x,dy:y,sx:sw/(c.width*r),sy:sh/(c.height*r)};
};
$('photo').onpointermove=e=>{
  if(!drag || e.pointerId!==drag.id || busy)return;
  fitting=false;
  x=drag.dx-(e.clientX-drag.x)*drag.sx;
  y=drag.dy-(e.clientY-drag.y)*drag.sy;
  draw();
};
$('photo').onlostpointercapture=()=>drag=null;
async function load(file){
  if(!file || busy)return;
  try{
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>25000000)throw Error();
    const im=await createImageBitmap(file);
    if(source)source.close();
    source=im;x=y=.5;zoom=1;fitting=false;drag=null;vertical=im.height>=im.width;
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
  if(value)$('report').hidden=true;
  document.querySelectorAll('form button:not(#cancel),select,textarea,#change,#pick,#zoom,#fit,#reset').forEach(el=>el.disabled=value);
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
    $('report').hidden=demo || busy || !s.report;
    $('privacy').hidden=demo;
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

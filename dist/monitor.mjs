import load from './vendor/mujoco.js';
import {createPianoSim} from './piano-engine.mjs';
import {PianoAudio} from './piano-audio.mjs';

const $=id=>document.getElementById(id);
const canvas=$('view'), ctx=canvas.getContext('2d'), sound=new PianoAudio();
const status=text=>$('status').textContent=text;
const controls=['tap','sample','record','audio'];
let sim, recording, cursor=0, tapEnd=0, last=0, carry=0, lastDraw=0;
const padNames=['C4','D4','E4','F4','G4'];
const log=[];
function draw(frame){
  const front=$('camera').selectedIndex===1;
  const project=([x,y,z])=>[540+x*4750,front?410-z*3000:500-y*1840-z*2650];
  ctx.fillStyle='#10222c';ctx.fillRect(0,0,1080,540);
  const text=(s,x,y,color='#e6f1f1',size=21)=>{
    ctx.font=size+'px monospace';ctx.fillStyle=color;ctx.fillText(s,x,y);
  };
  text('2804   /   LIVE CONTACT',36,46,'#79ead2',25);
  text('SIM  '+frame.time_s.toFixed(3)+' s',775,46);
  if(recording)text('REC',983,46,'#ff926b');
  function box(g,color){
    const corner=(a,b,c)=>{
      const v=[a*g.size[0],b*g.size[1],c*g.size[2]];
      return project(g.xyz.map((x,i)=>x+v.reduce((sum,u,j)=>sum+u*g.rotation[3*i+j],0)));
    };
    const face=(points,fill)=>{
      ctx.beginPath();
      points.forEach((v,i)=>i?ctx.lineTo(...v):ctx.moveTo(...v));
      ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle='#273e47';ctx.stroke();
    };
    const l=corner(-1,-1,1),r=corner(1,-1,1);
    face([l,r,corner(1,1,1),corner(-1,1,1)],color);
    face([l,r,corner(1,-1,-1),corner(-1,-1,-1)],color==='#e1e6df'?'#99aaa9':color);
  }
  for(const white of [true,false]){
    for(const key of frame.keys.filter(k=>k.white===white)){
      for(const part of key.parts)box(part,key.pressed?'#4cd8b1':white?'#e1e6df':'#192d37');
    }
  }
  frame.pads.forEach((pad,i)=>{
    const [x,y]=project(pad.xyz);
    ctx.fillStyle='#eaac67';ctx.beginPath();ctx.arc(x,y,4750*pad.size[0],0,2*Math.PI);ctx.fill();
    text(padNames[i],x-13,y+5,'#122630',15);
  });
  const s=sim.states.find(k=>k.midi===60);
  text('C4   '+s.depth_mm.toFixed(2)+' mm   '+(s.contact_force_N||0).toFixed(2)+' N',36,453);
  text('PHYSICS EVENTS  '+sim.events.length,760,453,'#79ead2');
  text(log.at(-1)||'Waiting for contact',36,503,'#b2c9d0');
}
function animate(now){
  if(!document.hidden){
    carry+=last?Math.min(.06,(now-last)/1000):0;
    while(carry>=sim.dt){
      sim.advance(sim.time<tapEnd?{60:.85}:{});
      carry-=sim.dt;
      while(cursor<sim.events.length){
        const e=sim.events[cursor++];
        sound.consume(e);
        log.push(e.time_s.toFixed(3)+' s   '+e.name+'   '+e.type+'   '+e.velocity_mm_s.toFixed(1)+' mm/s');
        if(log.length>4)log.shift();
      }
    }
    if(now-lastDraw>=32){draw(sim.cameraFrame());lastDraw=now}
  }
  last=now;requestAnimationFrame(animate);
}
function tap(){tapEnd=sim.time+.24}
function link(id,blob,name){
  const a=$(id);
  if(a.href)URL.revokeObjectURL(a.href);
  a.href=URL.createObjectURL(blob);a.download=name;a.hidden=false;
}
async function finish(session){
  const {stream,dest,chunks,rec,from,start,wasEnabled}=session;
  clearTimeout(session.timer);
  sound.master.disconnect(dest);
  stream.getTracks().forEach(t=>t.stop());
  if(!wasEnabled)sound.disable();
  recording=null;
  $('record').textContent='开始录制';
  $('record').disabled=true;
  const blob=new Blob(chunks,{type:rec.mimeType});
  const events=sim.events.slice(from,session.to);
  const meta={source:'browser-2804-probes',start_s:start,end_s:session.end,events,profile:sim.drive};
  link('events',new Blob([JSON.stringify(meta,null,2)],{type:'application/json'}),'events.json');
  link('save',blob,'TonyBot.webm');
  $('player').src=$('save').href;$('player').hidden=false;
  let message='已录制 '+events.length+' 个物理事件 · '+Math.round(blob.size/1024)+' KB';
  if(location.origin==='http://127.0.0.1:8765'){
    try{
      const r=await fetch('/capture',{method:'POST',headers:{'X-TonyBot':'monitor'},body:blob});
      if(!r.ok)throw Error(r.status);
      message+=' · runs/monitor/'+await r.text();
    }catch{message+=' · 本地保存失败，请点击下载录像'}
  }
  status(message);
  controls.forEach(id=>$(id).disabled=false);
}
function stop(){
  if(recording?.rec.state!=='recording')return;
  recording.end=sim.time;recording.to=cursor;
  recording.rec.stop();
}
async function start(sample){
  const wasEnabled=sound.enabled;
  if(recording)return;
  try{
    if(!window.MediaRecorder||!canvas.captureStream)throw Error('需要支持 MediaRecorder 的浏览器');
    const mimeType=['video/webm;codecs=vp8,opus','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));
    if(!mimeType)throw Error('此浏览器不支持 WebM 录像');
    $('sample').disabled=$('audio').disabled=$('record').disabled=true;
    if(!await sound.enable())throw Error('声音未启动');
    $('player').pause();
    const dest=sound.context.createMediaStreamDestination();
    sound.master.connect(dest);
    const stream=canvas.captureStream(30);
    stream.addTrack(dest.stream.getAudioTracks()[0]);
    const rec=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:1800000});
    const session={stream,dest,rec,chunks:[],from:cursor,start:sim.time,wasEnabled};
    rec.ondataavailable=e=>{if(e.data.size)session.chunks.push(e.data)};
    rec.onstop=()=>finish(session);
    rec.start(500);recording=session;
    $('record').textContent='停止录制';$('record').disabled=false;
    status(sample?'录制中 · 单次 C4 物理触键':'录制中 · 点击单键轻触，最长 120 秒');
    if(sample)setTimeout(()=>{if(recording===session)tap()},550);
    session.timer=setTimeout(stop,sample?3000:120000);
  }catch(e){
    status(e.message);controls.forEach(id=>$(id).disabled=false);
    if(!wasEnabled)sound.disable();
  }
}
$('record').onclick=()=>recording?stop():start(false);
$('sample').onclick=()=>start(true);
$('tap').onclick=tap;
$('audio').onclick=async()=>{
  if(sound.enabled)sound.disable();else await sound.enable();
  $('audio').textContent=sound.enabled?'关闭监听':'开启监听';
};
document.addEventListener('visibilitychange',()=>{
  if(document.hidden){stop();sound.allOff();tapEnd=0;last=0}
});
try{
  const [M,xml,geo,profile]=await Promise.all([load(),fetch('piano-probes.xml').then(r=>r.text()),
    fetch('piano-probes-geometry.json').then(r=>r.json()),fetch('drive2804.json').then(r=>r.json())]);
  sim=createPianoSim(M,xml,geo,profile);
  draw(sim.cameraFrame());requestAnimationFrame(animate);
  controls.forEach(id=>$(id).disabled=false);
  status('实时模拟 · 开启监听后可单键测试。录制会自动开启键音。');
}catch(e){status(e.message)}

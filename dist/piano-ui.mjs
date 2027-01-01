import loadMujoco from './vendor/mujoco.js';
import {createPianoSim} from './piano-engine.mjs';
import {PianoAudio} from './piano-audio.mjs';
const $=id=>document.getElementById(id), fmt=(v,n=2)=>Number.isFinite(v)?v.toFixed(n):'—';
let preset=null;
let M=null,xml=null,manifest=null,sim=null,mode="full",buttons=new Map(),byMidi=new Map(),selected=60,pointers=new Map(),keysHeld=new Set(),timed={},history=[],raf=0,oldClock=0,accum=0,renderClock=0,lastSample=-1,eventsShown=-1;
const sound=new PianoAudio();let audioCursor=0,replayTimers=[],replaying=false,replayGeneration=0;
function stopReplay(){replayGeneration++;for(const timer of replayTimers)clearTimeout(timer);replayTimers=[];if(replaying)sound.allOff();replaying=false;$('scaleReplay').textContent='听实际音阶回放'}
async function enableAudio(){
 try{const ok=await sound.enable();$('audioToggle').setAttribute('aria-pressed',String(ok));$('audioToggle').textContent=ok?'关闭声音':'开启声音';$('audioStatus').textContent=ok?'声音已开启 · 实际按键事件':'声音未启动，请再次点击';return ok}
 catch(err){$('audioStatus').textContent='声音无法启动：'+String(err);return false}
}
$('audioToggle').onclick=async()=>{if(sound.enabled){stopReplay();sound.disable();$('audioToggle').setAttribute('aria-pressed','false');$('audioToggle').textContent='开启声音';$('audioStatus').textContent='声音关闭'}else await enableAudio()};
$('scaleReplay').onclick=async()=>{
 if(replaying){stopReplay();$('audioStatus').textContent='回放停止';return}
 if(!await enableAudio())return;stopReplay();sound.allOff();const generation=replayGeneration;
 try{const response=await fetch('piano-scale-events.json');if(!response.ok)throw Error('训练事件不可用');const d=await response.json();
 if(generation!==replayGeneration||!sound.enabled)return;
 replaying=true;$('scaleReplay').textContent='停止音阶回放';
 const start=performance.now(),first=d.events[0].time_s;
 $('audioStatus').textContent='独立测试真实轨迹 · 600 ms · 回放中';
 for(const e of d.events){replayTimers.push(setTimeout(()=>{sound.consume(e);$('audioStatus').textContent='真实训练事件 '+e.type+' · MIDI '+e.midi+' · '+e.time_s.toFixed(3)+' s';},Math.max(0,(e.time_s-first)*1000-(performance.now()-start))))}
 replayTimers.push(setTimeout(()=>{stopReplay();$('audioStatus').textContent='实际训练音阶回放完成'},(d.events.at(-1).time_s-first)*1000+220));
 }catch(err){stopReplay();$('audioStatus').textContent=String(err)}
};
window.addEventListener('pagehide',()=>{stopReplay();sound.disable()});
document.addEventListener('visibilitychange',()=>{if(document.hidden){stopReplay();sound.allOff()}});
const nominalG=9.80665, clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
const force=()=>Number($('force').value);
function selectedKey(){return sim?.keys.find(k=>k.midi===selected)}
function getState(midi=selected){return byMidi.get(midi)}
function setSelected(midi){if(sim?.probes.size&&!sim.probes.has(midi))return;selected=midi;const k=selectedKey();if(!k)return;$('selectedLabel').textContent=k.name;for(const [n,b] of buttons)b.classList.toggle('selected',n===midi);history=[];lastSample=-1}
function scrollTo(midi){const b=buttons.get(midi);if(b&&!b.disabled){$('keyboard-scroll').scrollLeft=Math.max(0,b.offsetLeft-$('keyboard-scroll').clientWidth*.25);setSelected(midi)}}
function getForces(){
 let f={};for(let v of pointers.values())f[v]=force();for(let v of keysHeld)f[v]=force();
 for(let [key,e] of Object.entries(timed)){if(sim.time<e.until)f[key]=Math.max(f[key]??0,e.force);else delete timed[key]}
 return f;
}
function buildKeys(){
 const el=$('keyboard');el.innerHTML='';buttons.clear();
 const whites=sim.keys.filter(k=>k.white);const xMin=Math.min(...whites.map(k=>k.x_m-k.width_m/2)),xMax=Math.max(...whites.map(k=>k.x_m+k.width_m/2));
 // Standard white centers scaled to ~32px. Preserve black offsets and widths.
 const scale=sim.probes.size?2900:1350, width=Math.ceil((xMax-xMin)*scale)+2;el.style.width=width+'px';el.style.minWidth=width+'px';
 for(const k of sim.keys){
  const b=document.createElement('button');b.type='button';b.className='key'+(k.white?'':' black');b.dataset.midi=k.midi;
  b.style.left=((k.x_m-k.width_m/2-xMin)*scale)+'px';b.style.width=(k.width_m*scale)+'px';
  b.setAttribute('aria-label',k.name+' '+k.midi);b.title=k.name+' · MIDI '+k.midi+(sim.probes.has(k.midi)?' · 指尖探针':'');if(sim.probes.size&&!sim.probes.has(k.midi)){b.disabled=true;b.classList.add("unprobed")}else if(sim.probes.has(k.midi)){b.classList.add("hasProbe")}
  const l=document.createElement('span');l.className='label';l.textContent=sim.probes.has(k.midi)?k.name:k.white?(k.name.startsWith('C')||k.midi===21?k.name:''):'';
  b.append(l);b.addEventListener('pointerdown',e=>{e.preventDefault();setSelected(k.midi);pointers.set(e.pointerId,k.midi);try{b.setPointerCapture(e.pointerId)}catch{}});
  for (const evt of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(evt,e=>{pointers.delete(e.pointerId)});
  b.addEventListener('keydown',e=>{if(e.code==='Space'||e.code==='Enter'){e.preventDefault();if(!e.repeat){setSelected(k.midi);keysHeld.add(k.midi)}}});
  b.addEventListener('keyup',e=>{if(e.code==='Space'||e.code==='Enter'){keysHeld.delete(k.midi);e.preventDefault()}});
  el.append(b);buttons.set(k.midi,b);
 }
 scrollTo(60);
}
function setTag(){
 let s=getState();if(!s)return;
 $('depth').textContent=fmt(s.depth_mm)+' mm';$('vel').textContent=fmt(s.velocity_mm_s,1)+' mm/s';
 $('actualForce').textContent=fmt(sim.probes.size?s.contact_force_N:s.input_force_N)+' N';$('forceType').textContent=sim.probes.size?'实际探针接触法向力':'等效按压参考点';$('trigger').textContent=s.pressed?'NOTE ON':'未触发';
 $('state').textContent=s.input_force_N>1e-5?'施力中':s.depth_mm>.3?'物理回弹中':'静止';
}
function drawLever(){
 const k=selectedKey(),s=getState();if(!k||!s)return;
 // Side profile is a live schematic; displacement at press point is actual.
 const q=Number(s.angle_rad??0),L=k.lever_m,pointZ=k.point_z_m;
 const pivot=260,py=118,sc=1350,front=pivot-L*sc,back=pivot+65;
 const yFront=py+((L*Math.sin(q)+pointZ*(1-Math.cos(q)))*sc);
 const yBack=py-65*Math.sin(q),forceval=s.input_force_N,peak=Math.min(68,forceval*36);
 const mass=Number(k.rear_counterweight_kg)*1000;
 $('lever').innerHTML='<defs><marker id="a" markerWidth="6" markerHeight="6" refX="3" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6Z" fill="#efbc7c"/></marker></defs>'+
  '<path d="M40 172H480" stroke="#395259" stroke-width="2"/><path d="M'+(pivot-22)+' 163L'+pivot+' 128L'+(pivot+22)+' 163Z" fill="#455f64"/>'+
  '<path d="M'+front+' '+yFront+'L'+back+' '+yBack+'" stroke="#e4dfc9" stroke-width="18" stroke-linecap="round"/>'+
  '<circle cx="'+pivot+'" cy="'+py+'" r="8" fill="#4c7473" stroke="#8cd4c9"/>'+
  '<rect x="'+(back-25)+'" y="'+(yBack-24)+'" width="42" height="25" rx="4" fill="#9eb1ad" stroke="#d2d9d6"/>'+
  '<path d="M'+front+' '+(yFront-88)+'v'+peak+'" marker-end="url(#a)" stroke="#efbc7c" stroke-width="3"/>'+
  '<text x="'+front+'" y="'+(yFront-96)+'" text-anchor="middle" fill="#e7b97e" font-size="14">'+fmt(forceval)+' N</text>'+
  '<text x="'+front+'" y="199" text-anchor="middle" fill="#c8d6d4" font-size="14">参考按压点</text>'+
  '<text x="'+pivot+'" y="188" text-anchor="middle" fill="#b7cbca" font-size="13">支点</text>'+
  '<text x="'+back+'" y="'+(yBack-33)+'" text-anchor="middle" fill="#cbd8d5" font-size="14">配重 '+fmt(mass,1)+' g</text>';
 const dip=(k.dip_angle_rad??0);$('keySpecs').textContent='按键 '+k.name+' · 参考力臂 '+fmt(L*1000,1)+' mm · 机械限位 '+fmt(dip*180/Math.PI,1)+'° · 动态剖面非精确比例';
}
function drawChart(){
 let c=$('chart'),ctx=c.getContext('2d'), W=c.width,H=c.height;ctx.clearRect(0,0,W,H);ctx.fillStyle='#142229';ctx.fillRect(0,0,W,H);
 ctx.strokeStyle='#2d4b50';ctx.lineWidth=1;ctx.font='14px system-ui';ctx.fillStyle='#a4bcba';
 for(let n=0;n<=4;n++){let yy=H-32-(H-60)*n/4;ctx.beginPath();ctx.moveTo(44,yy);ctx.lineTo(W-44,yy);ctx.stroke();ctx.fillText((n*2.5).toFixed(1),8,yy+4);ctx.fillText((n*.5).toFixed(1),W-39,yy+4)}
 const time=sim.time;function trace(attr,max,col){ctx.strokeStyle=col;ctx.lineWidth=2.8;ctx.beginPath();let first=true;for(const h of history){const x=44+(W-88)*(h.t-(time-2))/2;const y=H-32-(H-60)*clamp(h[attr]/max,0,1);if(first){ctx.moveTo(x,y);first=false}else ctx.lineTo(x,y)}ctx.stroke()}
 trace('depth',10,'#57d6bd');trace('force',2,'#efbc7c');
 ctx.fillText('−2 s',44,H-9);ctx.fillText('现在',W-80,H-9);
}
function renderEvents(){
 if(eventsShown===sim.events.length)return;eventsShown=sim.events.length;
 const rows=sim.events.slice(-12).reverse();
 $('events').innerHTML=rows.length?rows.map(e=>'<tr><td>'+fmt(e.time_s,3)+' s</td><td>'+e.name+'</td><td>'+e.type+'</td><td>'+fmt(e.velocity_mm_s,1)+' mm/s</td><td>'+fmt(e.depth_mm)+' mm</td></tr>').join(''):'<tr><td colspan="5">尚无按键事件</td></tr>';
}
function motorOptions(){
 if(mode!=='2804')return null;
 return {...preset,spool_radius:+$('radius').value/1000,preload_N:+$('preload').value,
   current_limit_A:+$('amps').value,cable_stiffness:+$('nylon').value};
}
function renderPair(d){
 if(!d)return;
 const [a,b]=d.motors;
 for(const [id,m] of [['flex',a],['extend',b]]){
  $(id).textContent=fmt(m.tension_N)+' N · '+fmt(m.current_A,3)+' A · '+fmt(m.angle_rad*sim.drive.spool_radius*1000)+' mm · '+fmt(m.temperature_C,1)+' °C';
 }
 $('motorState').textContent=getState().name+' · '+(d.motors.some(m=>m.stop)?'卷筒限位':d.motors.some(m=>m.limited)?'输出受限':d.motors.some(m=>m.slack)?'松线':'双线张紧');
 $('pairPower').textContent='指尖净力 '+fmt(d.force_N)+' N · 双电机铜损 '+fmt(a.loss_W+b.loss_W,3)+' W · 累计耗能估计 '+fmt(a.energy_J+b.energy_J,3)+' J';
}
function render(){
 byMidi=new Map(sim.states.map(s=>[s.midi,s]));
 for(const s of sim.states){const b=buttons.get(s.midi);if(!b)continue;b.style.transform='translateY('+Math.min(9,s.depth_mm*.8)+'px)';b.classList.toggle('loaded',s.input_force_N>1e-5);b.classList.toggle('triggered',s.pressed)}
 const s=getState();if(s&&sim.time-lastSample>.02){history.push({t:sim.time,depth:s.depth_mm,force:sim.probes.size?s.contact_force_N:s.input_force_N});lastSample=sim.time}
 if(sim.drive)renderPair(s?.drive);
 history=history.filter(h=>h.t>=sim.time-2);setTag();drawLever();drawChart();renderEvents();
}
function loop(now){
 if(!sim)return;
 if(oldClock===0)oldClock=now;
 accum+=Math.min(.04,(now-oldClock)/1000);oldClock=now;
 const max=50;let n=0;
 while(accum>=sim.dt&&n<max){sim.advance(getForces());while(audioCursor<sim.events.length){const event=sim.events[audioCursor++];if(replaying){if(event.type!=='note_on')continue;stopReplay();$('audioStatus').textContent='回放已停止 · 实时按键'}sound.consume(event)}accum-=sim.dt;n++}
 if(now-renderClock>=25){render();renderClock=now}
 raf=requestAnimationFrame(loop);
}
function test(g,dual=false){
 if(!sim)return;keysHeld.clear();pointers.clear();timed={};const n=dual?60:selected;
 timed[n]={force:g*nominalG/1000,until:sim.time+.65};if(dual){let m=sim.keys.find(k=>k.midi>n&&k.white&&(!sim.probes.size||sim.probes.has(k.midi)))?.midi??(sim.probes.size?60:n-2);timed[m]={force:g*nominalG/1000,until:sim.time+.65};}
 $('force').value=String(g*nominalG/1000);$('forceOut').textContent=fmt(force())+' N';
}
function download(text,name,type){const url=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();URL.revokeObjectURL(url)}
function reset(){if(!M||!xml)return;stopReplay();sound.allOff();audioCursor=0;cancelAnimationFrame(raf);if(sim)sim.close();sim=createPianoSim(M,xml,manifest,motorOptions());if(sim.drive)sim.advance();pointers.clear();keysHeld.clear();timed={};byMidi.clear();history=[];oldClock=0;accum=0;lastSample=-1;eventsShown=-1;buildKeys();render();raf=requestAnimationFrame(loop)}
$('force').oninput=()=>$('forceOut').textContent=fmt(force())+' N';
$('light').onclick=()=>test(mode!=='full'?65:45);$('heavy').onclick=()=>test(mode!=='full'?85:55);$('dual').onclick=()=>test(85,true);$('reset').onclick=reset;$('octave').onchange=()=>scrollTo(+$('octave').value);
document.addEventListener('keydown',e=>{if(e.code==='Space'&&!e.repeat&&!(e.target instanceof HTMLButtonElement)&&!(e.target instanceof HTMLInputElement)&&!(e.target instanceof HTMLSelectElement)){keysHeld.add(selected);e.preventDefault()}});
document.addEventListener('keyup',e=>{if(e.code==='Space')keysHeld.clear()});
window.addEventListener('blur',()=>{pointers.clear();keysHeld.clear()});
$('export').onclick=()=>{if(!sim)return;download(JSON.stringify({schema:'openhand.piano.state.v1',time_s:sim.time,drive:sim.drive,geometry:manifest,keys:sim.states,events:sim.events.slice(-32)},null,2),'OpenHand_piano_state.json','application/json')};
$('exportEvents').onclick=()=>{if(!sim)return;download(['time_s,midi,name,type,depth_mm,velocity_mm_s,input_force_N',...sim.events.map(e=>[e.time_s,e.midi,e.name,e.type,e.depth_mm,e.velocity_mm_s,e.input_force_N].join(','))].join('\n'),'OpenHand_piano_events.csv','text/csv')};
async function loadMode(next){
 stopReplay();sound.allOff();audioCursor=0;cancelAnimationFrame(raf);if(sim){sim.close();sim=null}
 xml=null;mode=next;$('mode').value=mode;$('motorPanel').hidden=mode!=='2804';
 if(mode==='2804'&&!preset)preset=await fetch('drive2804.json').then(r=>r.json());
 if(mode!==next)return;
 if(mode!=='full')selected=60;
 $('engine').textContent='引擎载入中';$('error').hidden=true;
 const root=mode!=='full'?'piano-probes':'piano-model';const geo=mode!=='full'?'piano-probes-geometry.json':'piano-geometry.json';
 const loaded=await Promise.all([fetch(root+'.xml').then(r=>{if(!r.ok)throw Error('model XML unavailable');return r.text()}),fetch(geo).then(r=>{if(!r.ok)throw Error('geometry unavailable');return r.json()})]);
 if(mode!==next)return;
 [xml,manifest]=loaded;
 $('engine').textContent='MuJoCo 4.2 · '+manifest.nv+' DOF';$('modeTag').textContent=mode==='2804'?'5 指 · 10 台 2804':mode!=='full'?'C4—C5 · 5物理指尖探针':'A0—C8 · 88独立按键';
 $('octave').disabled=mode!=='full';$('light').textContent=mode!=='full'?'轻触探针':'45 g 测试';$('heavy').textContent=mode!=='full'?'较强探针':'55 g 测试';reset()
}
$('mode').onchange=async()=>{try{await loadMode($('mode').value)}catch(err){$('engine').textContent='载入失败';$('error').hidden=false;$('error').textContent=String(err)}};
for(const id of ['radius','preload','amps','nylon'])$(id).onchange=reset;
try{M=await loadMujoco();await loadMode(new URLSearchParams(location.search).get('mode')==='2804'?'2804':'full')}catch(err){$('engine').textContent='载入失败';$('error').hidden=false;$('error').textContent=String(err);console.error(err)}

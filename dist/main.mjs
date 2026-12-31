import loadMujoco from './vendor/mujoco.js';
import {createSim,xml} from './physics.mjs';
import {views,sixViews,projector} from './views.mjs';
import {fromFrame,SCHEMA} from './semantic.mjs';
const $=id=>document.getElementById(id), mm=x=>x==null?"—":Math.max(0,x*1000).toFixed(1), num=(x,k=1)=>Number.isFinite(x)?x.toFixed(k):"—", clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const duration=5.4, rate=50, colors={A:"#f7b675",B:"#5de1c7"},phaseNames={settle:"准备",close:"闭合 · 腱绳收紧",lift:"提起 · 外部升降台",stabilize:"稳定阶段",hold:"保持 · 2 秒检验",complete:"实验完成"};
let engine=null,frames={A:[],B:[]},cases={},pairIndex=0,computing=false,playing=false,raf=0,lastClock=0,playStart=0,playPosition=0,noObject=false,dirty=false,generation=0,yaw=-.45,elev=.24,viewMode="iso",ghostBase=true;
const controls=["a","b","mass","radius","x","y","drive","dt"];
function uiValues(){for(const k of controls){if(k==="dt")continue;const n=Number($(k).value);$(k+"v").textContent=k==="a"||k==="b"?n.toFixed(2):n+(k==="mass"?" g":" mm")}}
function params(){let p={mass:+$("mass").value/1000,radius:+$("radius").value/1000,offsetX:+$("x").value/1000,offsetY:+$("y").value/1000,drive:+$("drive").value/1000,dt:+$("dt").value,noObject};return {A:{...p,friction:+$("a").value},B:{...p,friction:+$("b").value}}}
function error(e){$("error").hidden=false;$("error").textContent="计算失败："+(e?.message??e);$("progress").textContent="实验未完成";console.error(e)}
function setButtons(enabled){for(let k of ["play","rewind","step","scrub","export"])$(k).disabled=!enabled}
function stop(){playing=false;cancelAnimationFrame(raf);$("play").textContent="播放"}
function status(id,text,type=""){const el=$("status"+id);el.textContent=text;el.className="status "+type}
function setupCanvas(c){const size=c.getBoundingClientRect(),w=size.width,h=size.height,dpr=Math.min(2,devicePixelRatio||1);if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}const ctx=c.getContext("2d");ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);return [ctx,w,h]}
function renderScene(id,r,p){
 const canvas=$("canvas"+id),[ctx,W,H]=setupCanvas(canvas);
 if(!r||!p||W===0||H===0)return;
 if(viewMode!=="all"){const camera=viewMode==="custom"?{yaw,elev,label:"自定义立体"}:views[viewMode];drawScene(ctx,W,H,id,r,p,camera,false);return}
 const cols=2,rows=3,cw=W/cols,ch=H/rows;
 sixViews.forEach((name,i)=>{
  const x=(i%cols)*cw,y=Math.floor(i/cols)*ch;
  ctx.save();ctx.translate(x,y);ctx.beginPath();ctx.rect(0,0,cw,ch);ctx.clip();
  drawScene(ctx,cw,ch,id,r,p,views[name],true);
  ctx.strokeStyle="#2c4554";ctx.lineWidth=1;ctx.strokeRect(.5,.5,cw-1,ch-1);ctx.restore();
 });
}
function drawScene(ctx,W,H,id,r,p,camera,small){
 const {yaw,elev}=camera,vertical=Math.abs(Math.cos(elev))<1e-8;
 const sc=Math.min((W-(small?12:10))/.245,(H-(small?25:10))/.325);
 const project=projector(W,H,sc,camera,vertical?0:.137);
 let jobs=[];
 function queue(ps,fn){jobs.push({z:ps.reduce((a,v)=>a+project(v)[2],0)/ps.length,fn})}
 function line(a,b,col,w=1,dash=[]){a=project(a);b=project(b);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=col;ctx.lineWidth=w;ctx.setLineDash(dash);ctx.lineCap="round";ctx.stroke();ctx.setLineDash([])}
 function circle(a,rad,col,stroke){a=project(a);ctx.beginPath();ctx.arc(a[0],a[1],rad,0,Math.PI*2);ctx.fillStyle=col;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}}
 function poly(ps,col,border){ctx.beginPath();ps.forEach((p,i)=>{let q=project(p);i?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1])});ctx.closePath();ctx.fillStyle=col;ctx.fill();if(border){ctx.strokeStyle=border;ctx.lineWidth=.7;ctx.stroke()}}
 function Face(ps,col,border){queue(ps,()=>poly(ps,col,border))}
 const vec=(a,b)=>a.map((x,i)=>x+b[i]),lerp=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
 function cylinder(radius,zlo,zhi,origin,rot,fill,stroke,segments=24){
  function point(i,z){let x=radius*Math.cos(i*2*Math.PI/segments),y=radius*Math.sin(i*2*Math.PI/segments);return rot?[origin[0]+rot[0]*x+rot[1]*y+rot[2]*z,origin[1]+rot[3]*x+rot[4]*y+rot[5]*z,origin[2]+rot[6]*x+rot[7]*y+rot[8]*z]:[origin[0]+x,origin[1]+y,origin[2]+z]}
  let a=Array.from({length:segments},(_,i)=>point(i,zlo)),b=Array.from({length:segments},(_,i)=>point(i,zhi));Face(a,fill,stroke);Face(b,fill,stroke);
  for(let i=0;i<segments;i++){let j=(i+1)%segments;Face([a[i],a[j],b[j],b[i]],fill,stroke)}
 }
 function label(p,text,fill="#d5e6eb"){let a=project(p);ctx.font=(small?"600 9px":"600 11px")+" system-ui";ctx.fillStyle=fill;ctx.textAlign="center";ctx.fillText(text,a[0],a[1])}
 const ext=small?.087:.108;
 for(let j=small?-4:-5;j<=(small?4:5);j++){let k=j*.02;line([-ext,k,0],[ext,k,0],"#344858",.7);line([k,-ext,0],[k,ext,0],"#344858",.7)}
 line([-ext,0,0],[ext,0,0],"#647786",1.1);
 const palm=r.palm;
 // External stage rails and simplified chassis, with engine-driven palm position.
 const transparent=vertical&&ghostBase,plateFill=transparent?"rgba(70,109,122,.10)":"#385966",plateEdge=transparent?"rgba(122,161,170,.30)":"#70909a";
 for(let x of [-.035,.035])for(let y of [-.025,.025]){let a=vec(palm,[x,y,.023]),b=vec(palm,[x,y,.060]);queue([a,b],()=>line(a,b,transparent?"#65869255":"#658692",sc*.005))}
 cylinder(.051,.002,.022,palm,null,plateFill,plateEdge);cylinder(.051,.060,.072,palm,null,plateFill,plateEdge);
 cylinder(.014,.022,.060,palm,null,transparent?"#243b4830":"#243b48",transparent?"#78929a66":"#78929a",16);
 if(r.object)cylinder(p.radius,-.037,.037,r.object,r.rotation,id==="A"?"rgba(226,151,80,.60)":"rgba(63,162,193,.60)",id==="A"?"#e7b47a90":"#a4dbec90");
 for(let i=0;i<r.fingers.length;i++){let f=r.fingers[i],pps=f.points,side=i<2?-1:1;
  for(let j=0;j<2;j++){let a=pps[j],b=pps[j+1],m=lerp(a,b,.5);queue([a,b],()=>{line(a,b,"#172c37",sc*.014);line(a,b,"#b3cbd0",sc*.0106);line(a,b,"#d9e8e8",sc*.0026);const o=[side*.003,.0015,0];line(vec(a,o),vec(b,o),"#edb76c",Math.max(1.2,sc*.0015));})}
  for(let p of pps)queue([p],()=>{circle(p,sc*.0055,"#385b66","#b7d4d7");circle(p,sc*.0017,"#c6d9dd")});
  queue([pps[0]],()=>label(vec(pps[0],[side*.011,0,.002]),"F"+(i+1)));
 }
 for(let c of r.contact.cs){queue([c.pos],()=>{circle(c.pos,(small?1.6:3)+Math.min(small?3:6,c.normal*(small?1.4:3)), "#3dd8b6aa","#d5fff3");circle(c.pos,2,"#e3fff8")})}
 jobs.sort((a,b)=>b.z-a.z).forEach(j=>j.fn());
 // The ruler follows every side camera without changing scale.
 if(!vertical&&!small){
  const cx=.097*Math.cos(yaw),cy=-.097*Math.sin(yaw),dx=.007*Math.cos(yaw),dy=-.007*Math.sin(yaw);
  line([cx,cy,0],[cx,cy,.25],"#79929c",1);
  for(let h=0;h<=.25;h+=.05){line([cx-dx,cy-dy,h],[cx,cy,h],"#79929c",1);label([cx+dx*2,cy+dy*2,h],Math.round(h*1000),"#9ab3bf")}
  label([cx+dx*2,cy+dy*2,.268],"mm","#9ab3bf");
  if(r.object){let h=Math.max(0,r.clearance||0);line([r.object[0],r.object[1],0],[r.object[0],r.object[1],h],colors[id],1.6,[3,3]);}
  let p0=project([0,0,0]);ctx.fillStyle="#9ab1bc";ctx.font="10px system-ui";ctx.textAlign="center";ctx.fillText("固定支撑面",p0[0],Math.min(H-6,p0[1]+14));
 }
 // Label explicit view and axis orientations: no mirror ambiguity.
 const heading=camera.en?camera.label+" · "+camera.en:camera.label;
 ctx.font=(small?"600 11px":"600 13px")+" system-ui";ctx.fillStyle="#cfe2e7";ctx.textAlign="left";
 if(small)ctx.fillText(heading,8,15);else ctx.fillText(heading,12,H-16);
 if(camera.right){
   const ax=W-(small?46:55),ay=H-14,l=small?17:22;
   ctx.strokeStyle="#7aaea9";ctx.lineWidth=1.4;ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(ax+l,ay);ctx.moveTo(ax,ay);ctx.lineTo(ax,ay-l);ctx.stroke();
   ctx.fillStyle="#aad4cf";ctx.font=(small?"9":"11")+"px system-ui";ctx.textAlign="left";ctx.fillText(camera.right,ax+l+2,ay+3);ctx.fillText(camera.up,ax-4,ay-l-3);
 }
 if(vertical&&!small){ctx.font="11px system-ui";ctx.fillStyle="#93aab6";ctx.textAlign="left";ctx.fillText(transparent?"底座半透明 · 地面线框":"底座不透明 · 地面线框",12,H-36);}

}
function updateSide(id,r){if(!r)return;const p=cases[id],verdict=r.verdict;
 const v=(x,suffix)=>Number.isFinite(x)?num(x)+suffix:"—";
 $("phase"+id).textContent=(r.t>=5.4-1e-7?"实验完成":phaseNames[r.phase])+" · "+r.t.toFixed(2)+"s";
 $("mu"+id).textContent="μ "+p.friction.toFixed(2);
 $("height"+id).textContent=r.clearance==null?"—":mm(r.clearance)+" mm";$("force"+id).textContent=v(r.contact.normal," N");$("slip"+id).textContent=r.slip==null?"—":(1000*r.slip).toFixed(1)+" mm";
 if(verdict==="held")status(id,"通过：保持成功","pass");else if(verdict==="notHeld")status(id,"未通过","fail");else if(verdict==="empty")status(id,"空抓完成");else status(id,r.t>=3.4?(r.contact.floorForce>.02?"接地":"正在保持"):"进行中");
 const info=r.fingers.map((f,i)=>{let a=f.q[0]*180/Math.PI,b=f.q[1]*180/Math.PI,n=r.contact.cs.filter(c=>c.finger===i).reduce((sum,c)=>sum+c.normal,0);return '<div class="f"><b>F'+(i+1)+'</b> <span class="'+(n>0?"contact":"")+'">'+n.toFixed(1)+'N</span><div class="bar"><i style="width:'+clamp(a/80*100,0,100)+'%"></i></div><div class="bar"><i style="width:'+clamp(b/72*100,0,100)+'%;background:#f7b675"></i></div>'+a.toFixed(0)+'° / '+b.toFixed(0)+'°<br>腱绳 '+f.travel.toFixed(1)+' mm</div>'}).join("");
 $("fingers"+id).innerHTML=info;
 if(verdict==="running")$("summary"+id).innerHTML="共同分支张力 "+num(r.tension)+" N · 物体地面支撑力 "+num(r.contact.floorForce)+" N<br>法向力为与物体接触的所有手指接触力之和。";
 else if(verdict==="empty")$("summary"+id).textContent="没有物体。四指在共同腱绳作用下闭合；无物体接触。";
 else $("summary"+id).innerHTML='<b>'+(verdict==="held"?"符合本实验保持标准":"不符合保持标准")+'</b> · 保持期最大漂移 '+(r.holdMax*1000).toFixed(2)+' mm · 最低离地 '+mm(r.minClear)+' mm<br>地面支撑：'+(r.holdGround?"有":"无")+'；总相对位移 '+(r.slip*1000).toFixed(1)+' mm。';
 renderScene(id,r,p);
}
function chart(){const [ctx,W,H]=setupCanvas($("chart"));if(W<1||H<1)return;const left=44,right=W-18,top=12,bottom=H-28,xx=t=>left+t/duration*(right-left),yy=v=>bottom-clamp(v,0,90)/90*(bottom-top);
 ctx.fillStyle="#2b575344";ctx.fillRect(xx(3.4),top,xx(5.4)-xx(3.4),bottom-top);
 ctx.font="11px system-ui";ctx.fillStyle="#9ab1bc";ctx.textAlign="right";for(let v of [0,20,40,60,80]){ctx.beginPath();ctx.strokeStyle="#2f434f";ctx.moveTo(left,yy(v));ctx.lineTo(right,yy(v));ctx.stroke();ctx.fillText(v, left-6, yy(v)+4)}
 ctx.textAlign="center";for(let t of [0,1,2,3,4,5])ctx.fillText(t+"s",xx(t),bottom+17);ctx.fillText("mm",19,top+7);
 function path(arr,fn,color,dash=[]){ctx.beginPath();ctx.setLineDash(dash);let begun=false;for(let i=0;i<=Math.min(pairIndex,arr.length-1);i++){let r=arr[i],h=fn(r);if(h==null)continue;let x=xx(r.t),y=yy(h);begun?ctx.lineTo(x,y):ctx.moveTo(x,y);begun=true}ctx.strokeStyle=color;ctx.lineWidth=2;ctx.stroke();ctx.setLineDash([])}
 path(frames.A,r=>(r.palm[2]-.12)*1000,"#baccd5",[4,4]);path(frames.A,r=>r.clearance==null?null:r.clearance*1000,colors.A);path(frames.B,r=>r.clearance==null?null:r.clearance*1000,colors.B);
 const r=frames.A[pairIndex];if(r){let t=r.t;ctx.strokeStyle="#b2bec6";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(xx(t),top);ctx.lineTo(xx(t),bottom);ctx.stroke()}
}
function draw(i){pairIndex=clamp(i,0,Math.max(0,frames.A.length-1));$("scrub").value=Math.round(pairIndex*100/rate);const a=frames.A[pairIndex],b=frames.B[pairIndex];if(a){$("time").textContent=Math.min(duration,a.t).toFixed(2)+" s";updateSide("A",a);updateSide("B",b);renderSemantic()}chart()}
function play(){if(!frames.A.length||computing||dirty)return;if(pairIndex>=frames.A.length-1)draw(0);playing=true;$("play").textContent="暂停";playPosition=pairIndex;playStart=performance.now();function tick(now){if(!playing)return;let elapsed=(now-playStart)/1000*rate*Number($("speed").value),idx=Math.floor(playPosition+elapsed);if(idx!==pairIndex)draw(idx);if(pairIndex>=frames.A.length-1){stop();return}raf=requestAnimationFrame(tick)}raf=requestAnimationFrame(tick)}
function waitFrame(){return new Promise(resolve=>requestAnimationFrame(resolve))}
async function run(autoPlay=true){if(!engine||computing)return;let token=++generation;computing=true;dirty=false;stop();$("error").hidden=true;$("run").disabled=true;setButtons(false);for(let k of controls)$(k).disabled=true;for(let k of ["preset","offset","empty"])$(k).disabled=true;
 $("progress").textContent="正在求解 MuJoCo 动力学…";status("A","计算中");status("B","计算中");cases=params();let sims={},next={A:[],B:[]};
 try{
  sims.A=createSim(engine,cases.A);sims.B=createSim(engine,cases.B);const dt=cases.A.dt,skip=Math.round(1/rate/dt),steps=Math.round(duration/dt);
  next.A.push(sims.A.sample());next.B.push(sims.B.sample());
  for(let k=1;k<=steps;k++){
    sims.A.step();sims.B.step();if(k%skip===0||k===steps){next.A.push(sims.A.sample());next.B.push(sims.B.sample())}
    if(k%200===0){$("progress").textContent="物理求解 "+Math.round(k/steps*100)+"%";await waitFrame()}
    if(token!==generation)return;
  }
  frames=next;pairIndex=0;draw(0);$("progress").textContent="求解完成 · "+next.A.length+" 帧 / 实验";setButtons(true);if(autoPlay)requestAnimationFrame(()=>play());
 }catch(e){error(e)}finally{for(let sim of Object.values(sims))sim.close();computing=false;$("run").disabled=false;for(let k of controls)$(k).disabled=false;for(let k of ["preset","offset","empty"])$(k).disabled=false}
}
$("run").onclick=()=>run();$("play").onclick=()=>playing?stop():play();$("rewind").onclick=()=>{stop();draw(0)};$("step").onclick=()=>{stop();draw(pairIndex+1)};$("scrub").oninput=()=>{stop();draw(Math.round(+$("scrub").value/100*rate))};$("speed").onchange=()=>{if(playing){playPosition=pairIndex;playStart=performance.now()}};
for(let k of controls)$(k).addEventListener("input",()=>{uiValues();if(computing)return;stop();dirty=true;setButtons(false);$("progress").textContent="参数已改变 · 点击运行重新计算";});
function preset(mode){const values={a:.08,b:.8,mass:100,radius:30,x:0,y:0,drive:16,dt:.002};if(mode==="offset"){values.x=8;values.y=4}noObject=mode==="empty";for(let k of controls)$(k).value=values[k];uiValues();$("paramnote").textContent=mode==="empty"?"空抓实验：移除物体，观察无接触时的手指运动。":mode==="offset"?"偏心实验：移动圆柱中心，观察各指不同的关节角、接触与支路行程。":"默认：相同的物体、质量和收绳量，仅摩擦系数不同。";run()}
$("preset").onclick=()=>preset("default");$("offset").onclick=()=>preset("offset");$("empty").onclick=()=>preset("empty");
$("export").onclick=()=>{const lines=["case,time_s,phase,friction,mass_kg,radius_m,offset_x_m,offset_y_m,drive_m,dt_s,stage_z_m,object_x_m,object_y_m,object_z_m,bottom_clearance_m,relative_slip_m,normal_sum_N,floor_force_N,tendon_branch_N,finger,prox_deg,dist_deg,branch_travel_mm,contact_normal_N,verdict"];for(let id of ["A","B"]){let p=cases[id];for(let r of frames[id])for(let i=0;i<4;i++){let f=r.fingers[i];lines.push([id,r.t,r.phase,p.friction,p.mass,p.radius,p.offsetX,p.offsetY,r.drive,p.dt,r.palm[2],...(r.object??["","",""]),r.clearance??"",r.slip??"",r.contact.normal,r.contact.floorForce,r.tension,i+1,...f.q.map(x=>x*180/Math.PI),f.travel,r.contact.cs.filter(c=>c.finger===i).reduce((a,c)=>a+c.normal,0),r.verdict].join(","))}}const url=URL.createObjectURL(new Blob([lines.join("\n")],{type:"text/csv"})),a=document.createElement("a");a.href=url;a.download="openhand-v2-lift-experiment.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
let semLast=0;
const semFmt=xs=>xs.map(x=>(Math.abs(x)<.00005?0:x*1000).toFixed(1)).join(", ");
function renderSemantic(force=false){
 if(!frames.A.length)return;
 if(playing&&!force&&pairIndex<frames.A.length-1&&performance.now()-semLast<90)return;
 semLast=performance.now();
 let id=$("semCase").value,r=frames[id][pairIndex],p=cases[id];if(!r||!p)return;
 let scene=fromFrame(r,p);
 $("semExport").disabled=false;$("semTrace").disabled=false;
 $("semanticGrid").innerHTML=scene.views.map(v=>'<article class="semcard"><div class="semhead"><b>'+v.label+' · '+v.name.toUpperCase()+'</b><span>'+r.t.toFixed(2)+' s</span></div>'+
 '<div class="semunits">+u '+v.right+' | +v '+v.up+' | 单位 mm（显示）</div>'+
 (v.object?'<div><b>圆柱</b> 中心 ('+semFmt(v.object.center_uvd_m)+')</div><div>包围框 ['+semFmt(v.object.bbox_uv_m)+']</div>':'<div>无物体</div>')+
 '<div class="semfingers">'+v.fingers.map((f,i)=>'<div><span class="'+(f.contact?'semcontact':'')+'">'+f.id+(f.contact?' ●':' ○')+'</span><small>指尖 '+semFmt(f.tip_uvd_m)+'</small><small>'+scene.sensors.fingers[i].normal_N.toFixed(2)+' N</small></div>').join("")+'</div></article>').join("");
 if($("semanticDetails").open){
  let chosen=scene.views.find(v=>v.name===$("semView").value);
  let out={schema:scene.schema,time_s:scene.time_s,source:scene.source,visibility:scene.visibility,units:scene.units,feature_order:scene.feature_order,position_scale_m:scene.position_scale_m,size_scale_m:scene.size_scale_m,world:scene.world,sensors:scene.sensors,motion:scene.motion,view:chosen};
  $("semJSON").textContent=JSON.stringify(out,(k,v)=>typeof v==="number"?Math.round(v*1e6)/1e6:v,2);
 }
}
function saveSemantic(text,name,mime){
 const url=URL.createObjectURL(new Blob([text],{type:mime})),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("semCase").onchange=()=>renderSemantic(true);$("semView").onchange=()=>renderSemantic(true);
$("semanticDetails").addEventListener("toggle",()=>renderSemantic(true));
$("semExport").onclick=()=>{if(!frames.A.length)return;const scenes=Object.fromEntries(["A","B"].map(id=>[id,fromFrame(frames[id][pairIndex],cases[id])]));saveSemantic(JSON.stringify({schema:SCHEMA,experiments:scenes},null,2),"openhand-sixview-semantic-frame.json","application/json")};
$("semTrace").onclick=()=>{if(!frames.A.length)return;const rows=[];for(let id of ["A","B"])for(let r of frames[id])rows.push(JSON.stringify({experiment:id,...fromFrame(r,cases[id])}));saveSemantic(rows.join("\n")+"\n","openhand-sixview-semantic-trajectory.jsonl","application/x-ndjson")};
function updateViewControls(){
 document.querySelectorAll("[data-view]").forEach(b=>{const selected=b.dataset.view===viewMode;b.classList.toggle("active",selected);b.setAttribute("aria-pressed",String(selected))});
 document.querySelectorAll(".scene").forEach(el=>el.classList.toggle("overview",viewMode==="all"));
 if(viewMode==="all")$("viewinfo").textContent="六视图总览 · 每个实验同时显示六个等比例正交投影，跟随同一时间轴。";
 else if(viewMode==="iso"||viewMode==="custom")$("viewinfo").textContent="立体 · 拖动画面旋转，两实验同步；点击六视图切换到标准正交投影。";
 else {const v=views[viewMode];$("viewinfo").textContent=v.label+" · 从 "+v.eye+" 方向看向原点 · 屏幕向右 "+v.right+"，向上 "+v.up+" · 正交投影";}
}
function selectView(name){
 viewMode=name;if(views[name]){yaw=views[name].yaw;elev=views[name].elev;}
 updateViewControls();if(!computing)draw(pairIndex);
}
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>selectView(b.dataset.view)));
$("ghostBase").addEventListener("change",()=>{ghostBase=$("ghostBase").checked;if(!computing)draw(pairIndex)});
let drag=null;
for(let id of ["A","B"]){
 let c=$("canvas"+id);
 c.addEventListener("pointerdown",e=>{if(viewMode==="all")return;drag={id,x:e.clientX,y:e.clientY};c.setPointerCapture(e.pointerId)});
 c.addEventListener("pointermove",e=>{
  if(!drag||drag.id!==id)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(viewMode!=="custom"&&(Math.abs(dx)+Math.abs(dy)<3))return;
  yaw+=dx*.009;elev=clamp(elev+dy*.009,-Math.PI/2,Math.PI/2);
  viewMode="custom";drag.x=e.clientX;drag.y=e.clientY;updateViewControls();if(!computing)draw(pairIndex);
 });
 c.addEventListener("pointerup",()=>drag=null);c.addEventListener("pointercancel",()=>drag=null);
}
updateViewControls();

const ro=new ResizeObserver(()=>draw(pairIndex));ro.observe($("canvasA"));ro.observe($("canvasB"));ro.observe($("chart"));uiValues();
try{engine=await loadMujoco();$("engine").textContent="MuJoCo 4.2.0 WASM";$("run").disabled=false;$("progress").textContent="引擎已就绪";run()}catch(e){$("engine").textContent="引擎载入失败";error(e)}

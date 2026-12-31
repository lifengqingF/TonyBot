import argparse,time,http.client,threading,socket,json
from pathlib import Path
import torch
from openhand_rl.camera_stream import CameraMonitor
from openhand_rl.piano_p4 import MovingPiano,run_groups
from openhand_rl.piano_thumb_t5 import scenario
from openhand_rl.piano_thumb_t4 import load
parser=argparse.ArgumentParser(description="Actual MuJoCo camera on-demand and deterministic training checks")
parser.add_argument("--p1",type=Path,required=True)
parser.add_argument("--short",type=Path,required=True)
parser.add_argument("--thumb",type=Path,required=True)
args=parser.parse_args()
p=MovingPiano(opposed_thumb=True);m=CameraMonitor(port=0,width=320,height=180,fps=10)
def step_for(seconds):
 stop=time.monotonic()+seconds
 while time.monotonic()<stop:
  p.step();m.observe(p.model,p.data,'test');time.sleep(.01)
def connect():
 c=http.client.HTTPConnection('127.0.0.1',m.server.server_port,timeout=4);c.request('GET','/stream');r=c.getresponse();assert r.status==200;return c,r
def next_frame(r):
 assert r.readline().strip()==b'--frame';hdr={}
 while (line:=r.readline().strip()):
  k,v=line.decode().split(':',1);hdr[k.lower()]=v.strip()
 data=r.read(int(hdr['content-length']));assert data[:2]==b'\xff\xd8';assert r.read(2)==b'\r\n';return float(hdr['x-sim-time'])
def disconnect(c,r):
 sock=r.fp.raw._sock;sock.shutdown(socket.SHUT_RDWR);r.close();c.close()
try:
 m.configure(enabled=True);step_for(.25);assert m.status()['frames']==0
 c,r=connect();step_for(.55);t1=next_frame(r);s1=m.status();assert s1['viewers']==1 and s1['frames']>0
 disconnect(c,r);step_for(.7);s2=m.status();assert s2['viewers']==0 and not s2['renderer_active']
 step_for(.5);s3=m.status();assert s2['frames']==s3['frames'] and s3['sim_time']>s2['sim_time'];assert s3['frame_sim_time'] is None
 c,r=connect();step_for(.4);t2=next_frame(r);assert t2>t1;assert t2>s2['sim_time'];disconnect(c,r);step_for(.5)
 print('disconnect test',json.dumps({'first_frame_sim_time':t1,'reconnect_frame_sim_time':t2,'frames_at_disconnect':s2['frames'],'frames_after_idle':s3['frames'],'sim_time_at_disconnect':s2['sim_time'],'sim_time_after_idle':s3['sim_time'],'active_after_idle':s3['renderer_active']}),flush=True)
finally:m.close()
# Compare actual physical training run, frozen models and exact groups.
torch.set_num_threads(1)
groups,profiles=scenario(20270144,4)
p1=load(args.p1);short=load(args.short);thumb=load(args.thumb)
kw=dict(opposed_thumb=True,thumb_net=thumb,short_net=short,adaptive_geometry=True,adaptive_motion=True,per_key_params=profiles)
a=time.perf_counter();off=run_groups(groups,p1,**kw);offwall=time.perf_counter()-a
m=CameraMonitor(port=0,width=320,height=180,fps=10);m.configure(enabled=True)
consumed=[]
def consumer():
 c,r=connect()
 try:
  while True:consumed.append(next_frame(r))
 except Exception:pass
 finally:r.close();c.close()
t=threading.Thread(target=consumer,daemon=True);t.start()
class Monitor:
 def observe(self,model,data,phase):
  if data.time>3 and m.enabled.is_set():m.configure(enabled=False)
  m.observe(model,data,phase)
try:
 a=time.perf_counter();on=run_groups(groups,p1,**kw,camera_monitor=Monitor());onwall=time.perf_counter()-a
 assert off['success'] and on['success'] and off['events']==on['events'] and off['score']==on['score'] and off['sim_duration_s']==on['sim_duration_s'];assert m.status()['frames']>0
 print('pinned physics comparison',json.dumps({'events':len(off['events']),'presses':len(off['targets']),'identical_events':True,'identical_timestamps':True,'sim_seconds':off['sim_duration_s'],'off_wall_s':offwall,'toggle_wall_s':onwall,'rendered_frames':m.status()['frames'],'received_frames':len(consumed)}),flush=True)
finally:m.close();t.join(timeout=2)

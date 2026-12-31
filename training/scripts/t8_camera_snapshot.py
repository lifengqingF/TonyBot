"""Capture actual current-model training frame, not a prerecorded or drawn view."""
import argparse
from pathlib import Path
import mujoco,numpy as np,torch
from PIL import Image
from openhand_rl.piano_thumb_t8 import cases
from openhand_rl.piano_thumb_t4 import load
from openhand_rl.piano_p4 import run_groups
from openhand_rl.piano_thumb_t6 import analyze
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();torch.set_num_threads(1)
    p1,short,thumb=[load(getattr(a,n)) for n in ('p1','short','thumb')]
    _,_,groups,patterns,params=next(j for j in cases(20270156,2,True) if j[0]=='white_five')
    class Snapshot:
        best=0;meta=None
        def observe(self,model,data,phase):
            if self.best>=5 or phase!='press' or data.time<2.1:return
            keys=set();force=np.zeros(6)
            for k in range(data.ncon):
                names=[model.geom(int(j)).name for j in (data.contact[k].geom1,data.contact[k].geom2)]
                key=next((n for n in names if n.startswith('piano_key_') and 'surface' in n),None)
                if key:
                    mujoco.mj_contactForce(model,data,k,force)
                    if force[0]>.05:keys.add(key.split('_')[2])
            if len(keys)<=self.best or len(keys)<3:return
            model.vis.global_.offwidth=960;model.vis.global_.offheight=540
            renderer=mujoco.Renderer(model,height=540,width=960)
            try:
                cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE
                x=float(data.xpos[int(model.body('moving_palm').id)][0]);cam.lookat[:]=[x,.035,.065]
                cam.distance=.34;cam.azimuth=135;cam.elevation=-38
                renderer.update_scene(data,camera=cam);Image.fromarray(renderer.render()).save(a.out)
                self.meta={'time_s':float(data.time),'keys_in_contact':sorted(keys),'phase':phase};self.best=len(keys)
            finally:renderer.close()
    s=Snapshot();r=run_groups(groups,p1,params=params,opposed_thumb=True,thumb_net=thumb,short_net=short,
        adaptive_motion=True,adaptive_geometry=True,timed_phrases=patterns,global_starts=[2.2,2.2+.56+1.8],
        fast_transition=True,overlap_transition=True,direct_transition=False,repeat_lead=.085,camera_monitor=s)
    print(s.meta,analyze(r),r['failure']);assert r['success'] and s.best==5
if __name__=='__main__':main()

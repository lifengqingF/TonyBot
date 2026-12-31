"""Render two recorded wrist positions plus actual learned tracking/tension trace."""
import argparse,json
from pathlib import Path
import mujoco,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openhand_rl.wrist_antagonist import Wrist,model_xml

def main():
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--xml',type=Path,required=True);a=p.parse_args()
    d=json.loads(a.report.read_text());c=d['cases'][0];tr=c['trace'];j=c['job']
    w=Wrist(**{k:j[k] for k in ('initial','inertia','damping','tau_on','tau_off')})
    a.xml.write_text(model_xml())
    renderer=mujoco.Renderer(w.model,height=540,width=720)
    cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=[0,-.025,-.07];cam.distance=.38;cam.azimuth=115;cam.elevation=-12
    opt=mujoco.MjvOption();opt.flags[mujoco.mjtVisFlag.mjVIS_TENDON]=True
    fig=plt.figure(figsize=(11,7),facecolor='#f4f6f8');grid=fig.add_gridspec(2,2,height_ratios=[1.1,1])
    poses=[max(tr,key=lambda r:r['q']),min(tr,key=lambda r:r['q'])]
    try:
        for i,row in enumerate(poses):
            w.data.qpos[0]=row['q'];mujoco.mj_forward(w.model,w.data)
            renderer.update_scene(w.data,camera=cam,scene_option=opt)
            ax=fig.add_subplot(grid[0,i]);ax.imshow(renderer.render());ax.axis('off')
            ax.set_title(f"Recorded angle: {np.degrees(row['q']):+.1f}°",fontsize=13)
    finally:renderer.close()
    t=np.array([x['t'] for x in tr]);actual=np.degrees([x['q'] for x in tr]);target=np.degrees([x['target'] for x in tr]);tensions=np.array([x['tension_N'] for x in tr])
    ax=fig.add_subplot(grid[1,0]);ax.plot(t,target,'--',label='Target',color='#6e7581');ax.plot(t,actual,label='Measured',color='#167f96');ax.set(xlabel='Simulation time (s)',ylabel='Angle (degrees)',title='Learned angle tracking');ax.legend();ax.grid(alpha=.2)
    ax=fig.add_subplot(grid[1,1]);ax.plot(t,tensions[:,0],label='Tendon A',color='#c33436');ax.plot(t,tensions[:,1],label='Tendon B',color='#3459c7');ax.set(xlabel='Simulation time (s)',ylabel='Tension (N)',title='Antagonistic pull only');ax.legend();ax.grid(alpha=.2)
    fig.suptitle('Isolated tendon-driven wrist | held-out simulation trace',fontsize=16,fontweight='bold');fig.tight_layout(rect=[0,0,1,.94]);fig.savefig(a.out,dpi=130)
if __name__=='__main__':main()

"""Reconstruct and render actual recorded scale states (not live simulation)."""
import argparse,json,torch,numpy as np,mujoco,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
from openhand_rl.piano_tendon_scale import TendonPiano
from openhand_rl.wrist_antagonist import policy_model
from openhand_rl.piano_p4 import ORIGIN
from openhand_rl.piano import _dip_angle

def main():
    a=argparse.ArgumentParser();a.add_argument('--report',type=Path,required=True);a.add_argument('--wrist',type=Path,required=True);a.add_argument('--out',type=Path,required=True);p0=a.parse_args()
    report=json.loads(p0.report.read_text());r=report['rows'][0];tr=r['trace']
    net=policy_model();net.load_state_dict(torch.load(p0.wrist,weights_only=True));net.eval();p=TendonPiano(roll_net=net)
    events={(e['midi'],e['type']):e['time_s'] for e in r['events']};cross=min([x for x in r['cross'] if x[2]>=.012],key=lambda x:abs(x[1]))
    times=[events[64,'key_on']+.08,cross[0],events[65,'key_on']+.035,events[67,'key_on']+.035]
    labels=['E4: middle held','Thumb passes below middle','F4: thumb press','G4: index recovery']
    p.model.vis.global_.offwidth=800;p.model.vis.global_.offheight=480
    renderer=mujoco.Renderer(p.model,height=420,width=720)
    cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE;cam.distance=.30;cam.azimuth=135;cam.elevation=-36
    opt=mujoco.MjvOption();opt.flags[mujoco.mjtVisFlag.mjVIS_TENDON]=True
    fig,axs=plt.subplots(2,2,figsize=(11,8),facecolor='#f5f6f8')
    try:
        for ax,t,label in zip(axs.flat,times,labels):
            row=min(tr,key=lambda x:abs(x['t']-t));p.data.qpos[p.pq]=np.array(row['palm'])-ORIGIN;p.data.qpos[p.roll_q]=row['roll']
            for d in row['digits']:p.data.qpos[p.fq[d['id']]]=d['q']
            for n in p.notes:p.data.qpos[p.qaddr[n]]=0.
            for c in row['contacts']:p.data.qpos[p.qaddr[c['key']]]=_dip_angle(p.geometry[c['key']],max(0.,c['depth']))
            mujoco.mj_forward(p.model,p.data);cam.lookat[:]=[row['palm'][0],.025,.065];renderer.update_scene(p.data,camera=cam,scene_option=opt)
            ax.imshow(renderer.render());ax.axis('off');ax.set_title(f'{label} | {row["t"]:.2f}s',pad=8)
    finally:renderer.close()
    fig.suptitle('C4–C5 scale | recorded physical handoff frames',fontweight='bold',fontsize=17)
    fig.text(.5,.03,f'{report["gap"]*1000:.0f} ms fixed onset clock • recorded MuJoCo states • detached releases • learned axial roll held neutral',ha='center',fontsize=10)
    fig.subplots_adjust(left=.03,right=.97,bottom=.07,top=.87,wspace=.05,hspace=.25);fig.savefig(p0.out,dpi=130)
if __name__=='__main__':main()

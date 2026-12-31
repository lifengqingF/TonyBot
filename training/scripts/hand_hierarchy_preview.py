"""Render recorded free-motion states from the held-out hierarchy test."""
import argparse,json
from pathlib import Path
import mujoco,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openhand_rl.hand_hierarchy import FullHand,hand_model_xml
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--xml',type=Path,required=True);a=p.parse_args()
    r=json.loads(a.report.read_text());c=r['cases'][0];tr=c['trace'];w=FullHand(c['job'])
    a.xml.write_text(hand_model_xml())
    renderer=mujoco.Renderer(w.model,height=540,width=600)
    cam=mujoco.MjvCamera();cam.type=mujoco.mjtCamera.mjCAMERA_FREE;cam.lookat[:]=[0,-.015,-.006];cam.distance=.54;cam.azimuth=115;cam.elevation=8
    opt=mujoco.MjvOption();opt.flags[mujoco.mjtVisFlag.mjVIS_TENDON]=True
    fig,axs=plt.subplots(1,3,figsize=(12,5.7),facecolor='#f3f5f7')
    try:
        for ax,t in zip(axs,[.95,1.97,2.99]):
            row=min(tr,key=lambda v:abs(v['t']-t));w.data.qpos[:]=row['q'];mujoco.mj_forward(w.model,w.data)
            renderer.update_scene(w.data,camera=cam,scene_option=opt);ax.imshow(renderer.render());ax.axis('off')
            ax.set_title(f"t = {row['t']:.2f}s | wrist {np.degrees(row['q'][0]):+.1f}°",fontsize=12)
    finally:renderer.close()
    fig.suptitle('22-DOF hierarchical hand | recorded free-space poses',fontweight='bold',fontsize=17)
    fig.text(.5,.09,'Goal pose → collision-screened trajectory → 21 finger servos + learned antagonistic wrist tension',ha='center',fontsize=11)
    fig.text(.5,.045,'Actual MuJoCo geometry reconstructed from recorded states; no piano or hardware.',ha='center',fontsize=10,color='#536071')
    fig.tight_layout(rect=[0,.12,1,.93]);fig.savefig(a.out,dpi=130)
if __name__=='__main__':main()

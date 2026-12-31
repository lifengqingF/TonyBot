"""Static, separate-data routing test and physical pitch sweep diagnostic."""
from __future__ import annotations
import argparse
from dataclasses import replace
from pathlib import Path
import numpy as np,mujoco,torch
from .piano_spool_tendon import SpoolTendonPiano,SpoolParams
from .wrist_antagonist import policy_model
from .common import json_write,provenance

def static_sweep(p):
    d=mujoco.MjData(p.model);d.qpos[:]=p.data.qpos
    zero=d.qpos[p.pitch_q];base=d.qpos[p.spq].copy()
    raw=[];correct=[]
    for q in (-.23,-.15,0.,.15,.23):
        d.qpos[p.pitch_q]=q;d.qpos[p.spq]=base
        mujoco.mj_forward(p.model,d);raw.append(d.ten_length[p.tids].copy())
        # Only probe data, not actual simulated controller dynamics.
        d.qpos[p.spq]=base-p.wrist_route*(q-zero)/p.spool.spool_radius
        mujoco.mj_forward(p.model,d);correct.append(d.ten_length[p.tids].copy())
    raw=np.array(raw);correct=np.array(correct)
    return dict(pitches_rad=[-.23,-.15,0.,.15,.23],uncorrected_length_mm=(raw*1000).tolist(),geometric_payout_corrected_length_mm=(correct*1000).tolist(),
        max_finger_length_range_mm=float(np.ptp(raw[:,:-2],axis=0).max()*1000),max_corrected_finger_length_range_mm=float(np.ptp(correct[:,:-2],axis=0).max()*1000),
        pitch_tendon_length_range_mm=(np.ptp(raw[:,-2:],axis=0)*1000).tolist())

def physical(p):
    q0=p.data.qpos[p.driven_q[:-1]].copy()
    rows=[]
    for q in (.20,-.18,0.):
        p.set_pitch(q);max_error=0.
        for _ in range(1000):
            p.step();max_error=max(max_error,float(np.max(np.abs(p.data.qpos[p.driven_q[:-1]]-q0))))
        rows.append(dict(target_pitch_rad=q,actual_pitch_rad=float(p.data.qpos[p.pitch_q]),max_finger_error_rad=max_error,
             final_finger_error_rad=float(np.max(np.abs(p.data.qpos[p.driven_q[:-1]]-q0))),drive=p.drive_report()))
    return rows
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--wrist',type=Path,required=True);a.add_argument('--out',type=Path,required=True);args=a.parse_args()
    torch.set_num_threads(1);w=policy_model();w.load_state_dict(torch.load(args.wrist,weights_only=True,map_location='cpu'));w.eval()
    res={}
    for tag,radius,payout in [('uncoupled',0.,False),('coupled',.005,False),('payout',.005,True)]:
        p=SpoolTendonPiano(roll_net=w,driven=(0,1,2,3,4),pitch=True,payout_compensation=payout,
                   spool=replace(SpoolParams(),joint_kp_scale=.12,joint_kd_scale=.18,spool_kp=.04,spool_kd=.003,wrist_route_radius=radius))
        p.start_realism();s=static_sweep(p);phys=physical(p);res[tag]=dict(sweep=s,dynamic=phys)
        print(tag,s['max_finger_length_range_mm'],s['max_corrected_finger_length_range_mm'],[(round(r['actual_pitch_rad'],3),round(r['max_finger_error_rad'],4)) for r in phys],flush=True)
    json_write(args.out,dict(source=provenance(),results=res))
if __name__=='__main__':main()

"""T0 actual articulated thumb geometry, open/opposition and key reach checks.

Independent CMC yaw, flex, and axial roll; metacarpal and two phalanges.
T0 is physical and geometric validation, not trained pinch/object grasp.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import torch
from .piano_p4 import (MovingPiano, FINGERS, THUMB_JOINTS,THUMB_ROOT,THUMB_LENGTHS,
                       THUMB_FLEX_LIMITS,THUMB_OPPOSITION_LIMIT,THUMB_ROLL_LIMIT,
                       model,run_groups,lerp)
from .piano import PianoKeyParams
from .common import json_write,sha256,provenance

def gestures(trace=False):
    p=MovingPiano(opposed_thumb=True);rows=[];phases=[];wrong=nonpad=inter=0;peak=0.
    def move(name,cmd):
        nonlocal wrong,nonpad,inter,peak
        src={d:p.data.qpos[p.fq[d]].copy() for d in cmd}
        w=b=c=0
        for i in range(700):
            for d,q in cmd.items():p.set_digit(d,lerp(src[d],q,min(1.,(i+1)*p.dt/.4)))
            p.step();wi,bi,ci,fi=p.contacts({});w+=wi;b+=bi;c+=ci;peak=max(peak,fi)
            if trace and i%10==0:
                rows.append({"t":p.data.time,"phase":name,"palm":p.palm_pose().tolist(),
                  "digits":[{"id":d,"q":p.data.qpos[p.fq[d]].tolist(),
                    "links":[p.data.xpos[x].tolist() for x in p.links[d]]+[p.data.site_xpos[p.tip[d]].tolist()]} for d in FINGERS]})
        wrong+=w;nonpad+=b;inter+=c
        t=p.data.site_xpos[p.tip[0]].copy();i=p.data.site_xpos[p.tip[1]].copy()
        pad_orientation=p.data.geom_xmat[p.pad[0]].reshape(3,3)
        phases.append({"name":name,"thumb_q_actual_deg":(p.data.qpos[p.fq[0]]*180/np.pi).tolist(),
            "thumb_tip_m":t.tolist(),"index_tip_m":i.tolist(),"tip_gap_mm":float(np.linalg.norm(t-i)*1000),
            "pad_normal_world":pad_orientation[:,2].tolist(),"wrong_contacts":w,"nonpad_contacts":b,"finger_collisions":c})
    # Make clearance for independent thumb motion, without disabling collisions.
    park={d:p.park_pose(d) for d in range(1,5)}
    for q in park.values():q[0]=-.30
    move("four_digits_park",park)
    move("thumb_abduction",{0:np.array([.35,-.48,0.,.10,.10])})
    move("thumb_opposition_and_roll",{0:np.array([-.25,0.,.25,.40,.20])})
    t=p.data.site_xpos[p.tip[0]].copy()
    for gap in (.024,.018,.014):
        move(f"index_approach_{int(gap*1000)}mm",{1:p.inverse(1,t+np.array([gap,0.,0.]))})
    # Return the index to its raised position before opening the thumb again.
    move("index_release",{1:park[1]})
    move("thumb_open_again",{0:np.array([.35,-.48,0.,.10,.10])})
    success=bool(wrong==nonpad==inter==0 and phases[5]["tip_gap_mm"]<=14.2 and
        abs(phases[2]["thumb_q_actual_deg"][2])>=13.)
    return {"success":success,"phases":phases,"wrong_contacts":wrong,"nonpad_contacts":nonpad,
        "finger_collisions":inter,"max_finger_collision_force_N":peak,
        "scope":"Elevated hand; thumb CMC yaw/flex/roll, MCP/IP; thumb/index noncontact opposition approach. Not yet object pinch/grasp.","trace":rows}

def reach_dev(net):
    # Distinct white and black reach goals with both wrist yaw signs.
    notes=(50,51,60,61,65,66,73,74)
    results=[]
    for i,n in enumerate(notes):
        yaw=(1 if i%2==0 else -1)*(.16+.025*(i%4))
        # This is model reach verification with existing P1 policy, not T1 training.
        r=run_groups([[(0,n,yaw,.11)]],net,opposed_thumb=True,digits=FINGERS)
        results.append({"note":n,"yaw_rad":yaw,**{k:v for k,v in r.items() if k!="trace"}})
    return results

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--policy",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    p=a.parse_args();p.out.mkdir(parents=True,exist_ok=True)
    net=model();net.load_state_dict(torch.load(p.policy,weights_only=True,map_location="cpu"));net.eval();torch.set_num_threads(1)
    hand=MovingPiano(opposed_thumb=True)
    checks=gestures(trace=True);rows=checks.pop("trace")
    reaches=reach_dev(net)
    out={"schema":"openhand.piano.thumb.t0.v1","policy_sha256":sha256(p.policy),"actuators":int(hand.model.nu),
         "thumb_joint_names":THUMB_JOINTS,"thumb_root_m":THUMB_ROOT.tolist(),"link_lengths_m":THUMB_LENGTHS,
         "thumb_opposition_limit_deg":THUMB_OPPOSITION_LIMIT*180/np.pi,"thumb_roll_limit_deg":THUMB_ROLL_LIMIT*180/np.pi,
         "thumb_flex_limits_deg":(np.asarray(THUMB_FLEX_LIMITS)*180/np.pi).tolist(),
         "model_scope":"Three CMC rotations plus MCP/IP, asymmetric pad, simplified rigid-link geometry; not medically calibrated.",
         "gesture":checks,"reach_dev":reaches,"reach_successes":sum(r["success"] for r in reaches),
         "provenance":provenance()}
    json_write(p.out/"T0_Report.json",out)
    json_write(p.out/"T0_Gesture_Trace.json",{"schema":"openhand.piano.thumb.t0.gesture.v1","trace":rows})
    (p.out/"Thumb_Hand_Model.xml").write_text(hand.xml,encoding="utf-8")
    print("gesture",checks["success"],"gap",[(x["name"],x["tip_gap_mm"]) for x in checks["phases"]],"reach",out["reach_successes"],"/",len(reaches),flush=True)
if __name__=="__main__":main()

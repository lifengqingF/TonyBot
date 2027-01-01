"""H: independent thumb and arm dynamics. No live pose feedback."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from .reduced18 import P, R, pair, thumb
from .reduced18_drive import DT, Drive, Servo, add, drives, ramp
from .reduced18_train import digest, sources


def hinge(body, name, axis, limits, spring, damping):
    add(body, "joint", name=name, axis=axis, range=limits,
        stiffness=str(spring), damping=str(damping))


def link(world, pos, end, mass, balance, euler="0 0 0"):
    body = add(world, "body", pos=pos, gravcomp=str(balance), euler=euler)
    add(body, "geom", type="capsule", fromto="0 0 0 "+end, mass=str(mass),
        size=".005" if mass<.05 else ".018", contype="0", conaffinity="0")
    return body


def template(kind, balance=.95, slow=False):
    root = ET.Element("mujoco")
    add(root,"compiler",angle="radian",autolimits="true")
    add(root,"option",timestep=str(DT),integrator="implicitfast")
    world = add(root,"worldbody")
    if kind=="thumb":
        base = link(world,"0 0 0","0 .036 0",.012,0)
        hinge(base,"op","0 0 1","-.95 .95",.035,.002)
        hinge(base,"abd","-1 0 0","-.75 1.25",.04,.002)
        hinge(base,"pronation","0 1 0","-.6 .6",0,.0002)
        mid = link(base,"0 .036 0","0 .025 0",.007,0)
        hinge(mid,"mcp","-1 0 0","0 1.8",.04,.001)
        tip = link(mid,"0 .025 0","0 .020 0",.006,0)
        hinge(tip,"ip","-1 0 0","0 1.2",0,.0004)
        add(tip,"site",name="B",pos="0 .020 0")
        eq = add(root,"equality")
        for a,b,r in [("pronation","op",.6),("ip","mcp",.65)]:
            add(eq,"joint",joint1=a,joint2=b,polycoef=f"0 {r} 0 0 0",solref=".002 1")
        specs = [(9,3.,{"op":.008}),(10,3.,{"mcp":.0074,"ip":.004}),
                 (11,3.,{"abd":.007})]
        # Columns map desired independent modes to the five passive hinges.
        basis = np.array([[1,0,0],[0,0,1],[.6,0,0],[0,1,0],[0,.65,0]])
    elif kind=="arm":
        upper = link(world,"0 0 0",".32 0 0",.15,balance,"0 .9 0")
        hinge(upper,"yaw","-.78332691 0 .62160997","-1 1",.05,.15)
        hinge(upper,"pitch","0 -1 0","-.7 1.4",0,.3)
        hinge(upper,"roll","1 0 0","-1 1",.04,.06)
        fore = link(upper,".32 0 0",".32 0 0",.12,balance,"0 -1.5 0")
        hinge(fore,"elbow_hinge","0 -1 0","-1.5 1",0,.1)
        hinge(fore,"turn","1 0 0","-1.5 1.5",.03,.012)
        hand = link(fore,".32 0 0",".08 0 0",.30,balance)
        hinge(hand,"wrist","0 -1 0","-1.2 1.2",.035,.01)
        hinge(hand,"dev","0 0 1","-.6 .6",.035,.01)
        add(hand,"site",name="B",pos="0 0 0")
        specs = [(12+i,p,{name:r}) for i,(name,p,r) in enumerate(zip(
            ["yaw","pitch","roll","elbow_hinge","turn","wrist","dev"],
            [2.,2.795,2.,1.417,1.5,1.5,1.5],[.025,.025,.015,.025,.012,.012,.012]))]
        basis = np.eye(7)
    else:
        raise ValueError(kind)
    if slow:
        if kind!="arm":
            raise ValueError("slow profile is arm-only")
        specs = [(index,p,route) for (index,_,route),p in
                 zip(specs,[2.5,4.5,2.5,3.5,2.5,2.5,2.5])]
    return root,specs,basis


def assembly(kind, balance=.95, slow=False):
    root,specs,basis = template(kind,balance,slow)
    drives(root,specs)
    m = mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
    return m, specs, basis


def plan(kind, modes, slow=False):
    """Offline nominal equilibrium from commanded pose only, before actual plant creation."""
    m,specs,basis = assembly(kind,slow=slow)
    d = mj.MjData(m)
    n = len(basis)
    d.qpos[:n] = basis @ modes
    mj.mj_forward(m,d)
    h = -d.ten_length[::2]
    # Remove cable forces from inverse statics. Only gravity and joint springs
    # need balancing at rest. Nominal arm uses ideal 95% passive support.
    effort = basis.T @ (d.qfrc_bias[:n]-d.qfrc_gravcomp[:n]+m.jnt_stiffness[:n]*d.qpos[:n])
    radii = np.array([sum(radius*basis[m.joint(j).id,i] for j,radius in route.items())
                      for i,(_,_,route) in enumerate(specs)])
    delta = effort/radii
    angle,_,_,ok = pair(delta,h,np.array([s[1] for s in specs]))
    # Compensate known 25% residual servo droop.
    return angle+.25*R*delta/.075, bool(ok.all()), d.site("B").xmat.reshape(3,3)[:,0].copy()


def reach(kind, modes, target, balance=.95, slow=False):
    goal, static_ok, direction = plan(kind,modes,slow)
    initial = plan(kind,np.zeros(len(modes)),slow)[0]
    m,_,basis = assembly(kind,balance,slow)
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    drive, servo = Drive(m,d), Servo(m.nu)
    motion = 0.
    prev = d.qpos[:len(basis)].copy()
    speed = 0.
    limits = 0.
    duration, width = (5.,2.8) if slow else (2.5,1.4)
    for i in range(round(duration/DT)):
        if i%2==0:
            desired = initial+(goal-initial)*ramp(i*DT,.2,width)
            request = servo.command(drive.sensors(0.),desired)
        drive.apply(request)
        mj.mj_step(m,d)
        q = d.qpos[:len(basis)]
        motion += float(abs(q-prev).sum())
        prev[:] = q
        lo,hi = m.jnt_range[:len(basis)].T
        limits = max(limits,float(np.maximum(lo-q,q-hi).max()))
        if i*DT>=duration-.2:
            speed = max(speed,float(abs(d.qvel[:len(basis)]).max()))
    mj.mj_forward(m,d)
    pos = d.site("B").xpos
    axis = d.site("B").xmat.reshape(3,3)[:,0]
    error = float(np.linalg.norm(pos-target)*1000)
    angle = float(np.degrees(np.arccos(np.clip(axis@direction,-1.,1.))))
    faults = [name for name,fail in [
        ("position",error>5),("direction",angle>5),("unsettled",speed>.1),
        ("travel",drive.peak["rad"]>P["spool_limit"]),("joint",limits>.005),
        ("slack",drive.peak["slack_steps"]>0),("static",not static_ok)] if fail]
    warnings = d.warning.number.tolist()
    if any(warnings) or abs(d.time-duration)>1e-6 or not np.isfinite(d.qpos).all():
        faults.append("physics")
    return dict(kind=kind, slow=slow, warnings=warnings, balance=balance if kind=="arm" else 0, modes=list(modes),
                target_m=list(target), actual_m=pos.tolist(), error_mm=error,
                direction_deg=angle, excursion_rad=motion, max_limit_error_rad=limits,
                final_window_rad_s=speed, drive=drive.peak, faults=faults, passed=not faults)


def cases(kind):
    if kind=="arm-check":
        for x in [.33,.425,.475,.55]:
            elbow = 2*np.arccos(np.hypot(x,.1)/.64)
            pitch = np.arctan2(-.1,x)-elbow/2
            yield reach("arm",[0.,pitch+.9,0.,elbow-1.5,0.,-pitch-elbow,0.],[x,0.,-.1],.95,True)
        return
    slow = kind=="arm-slow"
    if slow:
        kind = "arm"
    if kind=="thumb":
        for case in thumb():
            yield reach(kind,case["angles_rad"],[(70.5-case["palm_shift_mm"])/1000,.05,-.03])
    else:
        for balance in [.95,.9,.8]:
            for x in [.3,.4,.5,.6]:
                elbow = 2*np.arccos(np.hypot(x,.1)/.64)
                pitch = np.arctan2(-.1,x)-elbow/2
                yield reach(kind,[0.,pitch+.9,0.,elbow-1.5,0.,-pitch-elbow,0.],[x,0.,-.1],balance,slow)
        yield reach(kind,[.1,.12,.08,-.24,.2,-.48,.1],
                    spatial_target(),.95,slow)


def spatial_target():
    # Independent nominal forward geometry of the off-plane wrist centre.
    y,p,r,e = .1,-.78,.08,1.26
    x = .32*(1+np.cos(e))
    z = .32*np.sin(e)
    a,b,c = x*np.cos(p)-z*np.cos(r)*np.sin(p),-z*np.sin(r),x*np.sin(p)+z*np.cos(r)*np.cos(p)
    return [a*np.cos(y)-b*np.sin(y),a*np.sin(y)+b*np.cos(y),c]


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind",choices=["thumb","arm","arm-slow","arm-check"])
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    with args.output.open("x",encoding="utf8",newline="\n") as f:
        rows = list(cases(args.kind))
        json.dump(dict(sources={**sources(),Path(__file__).name:digest(Path(__file__))},
                       rows=rows),f,indent=2,allow_nan=False)
        for row in rows:
            print(row["balance"],round(row["error_mm"],2),round(row["direction_deg"],2),row["faults"])

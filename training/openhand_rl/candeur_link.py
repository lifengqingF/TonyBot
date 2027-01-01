"""Passive pitch/elbow differential and evaluator-only pad kinematics."""
import numpy as np
import mujoco as mj

AXES = ("pitch","elbow_hinge","wrist")
ROTORS = ("shoulder_pitch","elbow","wrist_pitch")
# shoulder/elbow sectors, uncoupled spring rates, coupling winding ratio
BUILDS = {"link":(.042,1.9,1.5,.65),"long":(.055,1.55,1.15,.68),
          "softarm":(.055,1.25,.75,.70)}


def fit(root,pose):
    radius,k1,k2,ratio = BUILDS[pose]
    for axis,rate in zip(AXES,(k1,k2)):
        j = root.find(f".//joint[@name='{axis}']")
        bias = float(j.get("springref"))*float(j.get("stiffness"))
        j.set("stiffness",str(rate))
        j.set("springref",str(bias/rate))
    count = 0
    for tendon in root.findall("./tendon/fixed"):
        name = tendon.get("name")
        if name.startswith("passive_pitch_elbow_hinge_"):
            # Retain fixture rate and lever tolerances. 60 mm shoulder sector.
            k = float(tendon.get("stiffness"))/484.963*12500
            tendon.set("stiffness",str(k))
            tendon.set("springlength","-1.5 -0.0016")
            for j,factor in zip(tendon,(1,ratio),strict=True):
                j.set("coef",str(float(j.get("coef"))*.060/.025*factor))
            count += 1
        elif name.startswith(("shoulder_pitch_","elbow_")):
            j = tendon.find("joint[@joint='pitch']")
            if j is None:
                j = tendon.find("joint[@joint='elbow_hinge']")
            j.set("coef",str(float(j.get("coef"))*radius/.025))
            # Fixed 4.5 N each side to retain tension at .5 A.
            tendon.set("springlength",f"-1.5 {-4.5/float(tendon.get('stiffness'))}")
            count += 1
    if count!=6:
        raise ValueError("unexpected differential topology")


def record(p,ms,config):
    m,d = p.model,p.data
    row = dict(ms=ms)
    ids = [m.joint(n).dofadr[0] for n in AXES]
    row["q"] = [float(d.joint(n).qpos[0]) for n in AXES]
    row["rotors"] = [float(d.joint(n).qpos[0]) for n in ROTORS]
    row["amps"] = [float(d.ctrl[j]) for j in (12,14,16)]
    row["spring_Nm"] = d.qfrc_spring[ids].tolist()
    row["gravity_bias_Nm"] = d.qfrc_bias[ids].tolist()
    row["branch_N"] = {m.tendon(i).name:float(max(0,m.tendon_stiffness[i]*(d.ten_length[i]-m.tendon_lengthspring[i,1])))
        for i in range(m.ntendon) if m.tendon(i).name.startswith(("passive_pitch","shoulder_pitch_","elbow_","wrist_pitch_"))}
    for pad,n in (("middle",75),("little",78),("little",79)):
        g = m.geom(pad+"_pad").id
        r = 1000*m.geom_size[g,0]
        xyz = 1000*d.geom_xpos[g]
        k = p.geometry[n]
        # Positive = inside the chosen rest-surface approach envelope.
        edge = 55-xyz[1]-r if k.white else xyz[1]-55-r
        lateral = k.width_m*500-abs(xyz[0]-k.x_m*1000)
        jac = np.zeros((3,m.nv))
        mj.mj_jacGeom(m,d,jac,None,g)
        row[str(n)] = dict(xyz_mm=xyz.tolist(),front_mm=float(edge),center_margin_mm=float(lateral),
            above_mm=float(xyz[2]-r-k.top_z_m*1000),J_mm_rad=(1000*jac[:,ids]).tolist())
    if config.get("piece",{}).get("segment") in ("entry13","bar13","index13","hold13") and 4800<=ms<=7000:
        names = ["yaw","turn","dev","middle_spread_hinge","little_spread_hinge","ring_spread_hinge"]
        cols = [m.joint(n).dofadr[0] for n in names]
        jacobians = {}
        for name in ("middle","little","ring"):
            jac = np.zeros((3,m.nv))
            mj.mj_jacGeom(m,d,jac,None,m.geom(name+"_pad").id)
            jacobians[name] = (1000*jac[:,cols]).tolist()
        row["span"] = dict(names=names,J=jacobians,speed=d.qvel[cols].tolist(),
            angles_rad=[float(d.joint(n).qpos[0]) for n in names],
            spool_rad=[float(d.joint(n).qpos[0]) for n in ("middle_spread","little_spread","shoulder_yaw","wrist_deviation")])
    config.setdefault("pitch_audit",[]).append(row)

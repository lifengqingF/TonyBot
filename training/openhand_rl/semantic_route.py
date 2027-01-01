"""M17 counterwound short sectors and real straight spans between guide eyes."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from .semantic_passive import hardware

NAMES = ("wrist_pitch_pull","wrist_pitch_return")


def vector(x):
    return " ".join(map(str,x))


def compile_pose(root):
    m = mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    return m,d


@dataclass(frozen=True)
class Route:
    base: str
    offset_mm: float
    yaw: float = 1.

    def mount(self,xml):
        root = ET.fromstring(hardware(self.base,"balanced").mount(xml))
        world = root.find("worldbody")
        rotor = world.find("body[@name='wrist_pitch']")
        upper,lower,hand = [world.find(f".//joint[@name='{x}']/..")
                            for x in ("yaw","elbow_hinge","wrist")]
        # The installation is defined in CAD at neutral, never updated at runtime.
        m,d = compile_pose(root)
        pivot = d.xanchor[m.joint("yaw").id].copy()
        axis = d.xaxis[m.joint("yaw").id].copy()
        hub = pivot+np.array([0.,-.100,0.])
        rotor.set("pos",vector(hub))
        preload = []
        for sign,name in zip((1,-1),NAMES):
            t = root.find(f"./tendon/fixed[@name='{name}']")
            preload.append(-float(t.get("springlength").split()[1]))
            t.tag = "spatial"
            for j in list(t):
                t.remove(j)
            t.set("springlength","0 2")
            t.set("width",".0004")
            t.set("rgba","0 0 0 0")
            y = sign*.003
            z = sign*self.offset_mm*.001
            guides = [(rotor,[-sign*.005,0,0]),
                      (world,hub+[-sign*.005,.060,0]),
                      (world,pivot+axis*y),
                      (upper,[.035,y,0]),
                      (upper,[.28,y,z]),
                      (upper,[.32,y,z]),
                      (lower,[.04,y,z]),
                      (lower,[.275,0,sign*.012]),
                      (hand,[0,0,sign*.012])]
            for i,(body,point) in enumerate(guides):
                label = f"{name}_{i}"
                ET.SubElement(body,"site",name=label,pos=vector(point),size=".0004",group="5")
                ET.SubElement(t,"site",site=label)
        m,d = compile_pose(root)
        for name,extension in zip(NAMES,preload):
            t = root.find(f"./tendon/spatial[@name='{name}']")
            neutral = d.ten_length[m.tendon(name).id]
            t.set("springlength",f"0 {neutral-extension}")
        return ET.tostring(root,encoding="unicode")


class Trace:
    def __init__(self,m):
        self.ids = [m.tendon(n).id for n in NAMES]
        self.columns = ("wrist_pitch","yaw","pitch","roll","elbow_hinge","turn","wrist","dev")
        self.q = [m.joint(n).qposadr[0] for n in self.columns]
        self.v = [m.joint(n).dofadr[0] for n in self.columns]
        self.indices = []
        for t in self.ids:
            start = m.ten_J_rowadr[t]
            lookup = {m.ten_J_colind[i]:i for i in range(start,start+m.ten_J_rownnz[t])}
            self.indices.extend(lookup.get(v,-1) for v in self.v)
        self.indices = np.asarray(self.indices)
        self.rows = []
        self.neutral = m.tendon_length0[self.ids]
        self.k = m.tendon_stiffness[self.ids]
        self.rest = m.tendon_lengthspring[self.ids,1]

    def before(self,d):
        self.position = d.qpos[self.q].copy()
        self.speed = d.qvel[self.v[0]]

    def sample(self,d):
        length = d.ten_length[self.ids]
        excursion = (length-self.neutral)*1000
        tension = self.k*np.maximum(0,length-self.rest)
        q = self.position
        residual = excursion-np.array([1,-1])*(5*q[0]-12*q[6])
        self.rows.append(np.r_[excursion,tension,d.ten_velocity[self.ids]*1000,
                              residual,np.where(self.indices>=0,d.ten_J[self.indices],0.)*1000,
                              q,d.ctrl[16],self.speed])

    def finish(self):
        rows = np.asarray(self.rows)
        labels = [kind+"_"+side for kind in ("delta_mm","N","mm_s","residual_mm")
                  for side in ("pull","return")]
        labels += [axis+"_"+side+"_mm" for side in ("pull","return") for axis in self.columns]
        labels += [axis+"_rad" for axis in self.columns]+["current_A","motor_rad_s"]
        return dict(neutral_m=self.neutral.tolist(),limits={key:[float(col.min()),float(col.max())]
                    for key,col in zip(labels,rows.T,strict=True)},columns=labels,
                    sample_ms=10,trace=rows[::20].round(7).tolist())

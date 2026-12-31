"""Native MuJoCo model construction from V2's versioned MJCF, with virtual cameras."""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import mujoco

ROOT = Path(__file__).resolve().parent
WEB_DEFAULTS = json.loads((ROOT / "model_defaults.json").read_text())
CAMERAS = ("front", "back", "left", "right", "top", "bottom")
CAMERA_SPEC = {
    # Position, screen right, screen up. MuJoCo looks along local -Z.
    "front": ((0, -.50, .137), (1, 0, 0), (0, 0, 1)),
    "back": ((0, .50, .137), (-1, 0, 0), (0, 0, 1)),
    "left": ((-.50, 0, .137), (0, -1, 0), (0, 0, 1)),
    "right": ((.50, 0, .137), (0, 1, 0), (0, 0, 1)),
    "top": ((0, 0, .55), (1, 0, 0), (0, 1, 0)),
    "bottom": ((0, 0, -.35), (1, 0, 0), (0, -1, 0)),
}
DURATION = 5.4
LIFT_START = 1.7
HOLD_START = 3.4
LIFT_GOAL = .08
TENSION_CAP = 18.
MAX_DRIVE = .020
RADIUS = .037 # Cylinder half-height in V2 model.
def vector(values):
    return " ".join(f"{float(v):.12g}" for v in values)

@dataclass(frozen=True)
class Scenario:
    friction: float = WEB_DEFAULTS["friction"]
    mass: float = WEB_DEFAULTS["mass"]
    radius: float = WEB_DEFAULTS["radius"]
    offset_x: float = WEB_DEFAULTS["offsetX"]
    offset_y: float = WEB_DEFAULTS["offsetY"]
    stiffness_scale: float = 1.
    force_noise: float = 0. # standard deviation, N, of hypothetical per-finger signals
    force_dropout: float = 0.
    vision_noise: float = 0. # standard deviation in pixel intensities
    no_object: bool = False

    def json(self):
        return asdict(self)

def sample_scenario(rng: np.random.Generator) -> Scenario:
    # Explicitly assumed distributions, not physical measurements.
    return Scenario(
        friction=float(rng.uniform(.18, 1.05)),
        mass=float(rng.uniform(.05, .26)),
        radius=float(rng.uniform(.027, .034)),
        offset_x=float(rng.uniform(-.007, .007)),
        offset_y=float(rng.uniform(-.004, .004)),
        stiffness_scale=float(rng.uniform(.85, 1.15)),
        force_noise=float(rng.uniform(.00, .05)),
        force_dropout=float(rng.uniform(0, .02)),
        vision_noise=float(rng.uniform(0, 2.)),
    )

def validate(p: Scenario):
    if not (.01 <= p.friction <= 1.5 and .025 <= p.mass <= .60 and .021 <= p.radius <= .038):
        raise ValueError(f"Scenario outside supported pilot ranges: {p}")
    if abs(p.offset_x) > .013 or abs(p.offset_y) > .010 or not (.5 <= p.stiffness_scale <= 1.7):
        raise ValueError(f"Scenario outside supported geometry/stiffness range: {p}")
    if not(0 <= p.force_dropout <= 1 and 0 <= p.force_noise <= 1 and 0 <= p.vision_noise <= 20):
        raise ValueError("Unsupported sensor noise/dropout.")

def make_xml(p: Scenario, dt: float = .002, image_size: int = 64, camera_images: bool = True) -> str:
    validate(p)
    root = ET.fromstring((ROOT / "model_t.xml").read_text())
    root.find("option").set("timestep", str(dt))
    root.find("default/geom").set("friction", f"{p.friction} .0002 .0001")
    world = root.find("worldbody")
    obj = world.find("body[@name='object']")
    if p.no_object:
        world.remove(obj)
    else:
        obj.set("pos", vector((p.offset_x, p.offset_y, RADIUS)))
        geom = obj.find("geom")
        geom.set("mass", str(p.mass))
        geom.set("size", vector((p.radius, RADIUS)))
    for i in range(4):
        for suffix in ("a", "b"):
            joint = root.find(f".//joint[@name='j{i}{suffix}']")
            joint.set("stiffness", str(float(joint.get("stiffness")) * p.stiffness_scale))
    if camera_images:
        # This affects only visual rendering; ground collision remains active.
        world.find("geom[@name='floor']").set("group", "3")
        for name in CAMERAS:
            pos, right, up = CAMERA_SPEC[name]
            ET.SubElement(world, "camera", name=name, pos=vector(pos), xyaxes=vector(right+up),
                          projection="orthographic", fovy=".32")
        visual = ET.SubElement(root, "visual")
        ET.SubElement(visual, "global", offwidth=str(max(image_size,64)), offheight=str(max(image_size,64)))
        ET.SubElement(visual, "quality", shadowsize="128", offsamples="0")
        # Fixed neutral illumination; no labels or solver contact markers in learner observations.
        ET.SubElement(world, "light", pos=".15 -.22 .40", dir="-.3 .3 -1", diffuse=".9 .9 .9")
    return ET.tostring(root, encoding="unicode")

def smooth(x):
    x = float(np.clip(x, 0, 1))
    return x*x*(3-2*x)

def stage_command(t):
    return LIFT_GOAL*smooth((t-LIFT_START)/1.3)

def reference_drive(t, target=.016):
    return target*smooth((t-.25)/1.2)

def drive_motor(data: mujoco.MjData, command: float, stage: float) -> float:
    tension = float(np.clip(1200*(command-data.ten_length[0]),0,TENSION_CAP))
    data.ctrl[0] = stage # Independent external stage, not a second gripper actuator.
    data.ctrl[1] = 4*tension # fixed tendon coordinate is the mean over branches.
    return tension

class Plant:
    """State and contact access shared by the environment, parity test, and evaluation."""
    def __init__(self,p: Scenario,dt=.002,image_size=64,camera_images=True):
        self.p=p
        self.model=mujoco.MjModel.from_xml_string(make_xml(p,dt,image_size,camera_images))
        self.data=mujoco.MjData(self.model)
        m=self.model
        self.palm=int(m.body("palm").id)
        self.object=None if p.no_object else int(m.body("object").id)
        self.obj_geom=None if p.no_object else int(m.geom("cylinder").id)
        self.floor=int(m.geom("floor").id)
        self.stage_q=int(m.jnt_qposadr[m.joint("stage_z").id])
        self.stage_v=int(m.jnt_dofadr[m.joint("stage_z").id])
        self.pads={int(m.geom(f"pad{i}{suffix}").id):i for i in range(4) for suffix in ("a","b")}
        self.joints=[int(m.jnt_qposadr[m.joint(f"j{i}{suffix}").id]) for i in range(4) for suffix in ("a","b")]
        mujoco.mj_forward(m,self.data)
    def pose(self):
        if self.object is None:return None,None,None
        obj=self.data.xpos[self.object].copy()
        palm=self.data.xpos[self.palm].copy()
        rot=self.data.xmat[self.object].reshape(3,3)
        clearance=float(obj[2]-(abs(rot[2,2])*RADIUS+self.p.radius*np.hypot(rot[2,0],rot[2,1])))
        return obj,palm,clearance
    def contacts(self):
        n=np.zeros(4); shear=np.zeros(4);floor=0.
        if self.object is None:return n,shear,floor
        raw=np.zeros(6)
        for j in range(self.data.ncon):
            c=self.data.contact[j]
            a,b=int(c.geom1),int(c.geom2)
            other=b if a==self.obj_geom else a if b==self.obj_geom else None
            if other is None:continue
            mujoco.mj_contactForce(self.model,self.data,j,raw)
            normal=max(0.,float(raw[0]))
            if other==self.floor:floor+=normal
            elif other in self.pads:
                i=self.pads[other]
                n[i]+=normal;shear[i]+=np.hypot(raw[1],raw[2])
        return n,shear,floor

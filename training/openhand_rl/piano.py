"""Independent weighted piano-key mechanics for future robotic finger training.

SI units internally. This is a reduced-order key lever / counterweight model,
not a calibrated full acoustic piano action (no hammer escapement, strings or
dampers). Key events are silent telemetry, not synthesized music.
"""
from __future__ import annotations
import argparse
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import time
from xml.etree import ElementTree as ET
import mujoco
import numpy as np

from .common import json_write

G = 9.81
FIRST_MIDI = 21  # A0
LAST_MIDI = 108  # C8
WHITE_PITCH_M = .0235
WHITE_GAP_M = .001
BLACK_WIDTH_M = .0128
KEY_FRONT_M = 0.0
BLACK_FRONT_M = .055
PIVOT_Y_M = .140
PIVOT_Z_M = .035
WHITE_TOP_M = .040
BLACK_TOP_M = .052
KEY_THICKNESS_M = .010
WEIGHT_ARM_M = .055
WEIGHT_Z_M = -.006
PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
WHITE_CLASSES = {0, 2, 4, 5, 7, 9, 11}


def _vec(x) -> str:
    return " ".join(f"{v:.10g}" for v in x)


def note_name(midi: int) -> str:
    return PITCH_NAMES[midi % 12] + str(midi // 12 - 1)


def is_white(midi: int) -> bool:
    return midi % 12 in WHITE_CLASSES


@dataclass(frozen=True)
class PianoKeyParams:
    """Assumptions calibrated to static down/up force at the reference point."""
    downweight_g: float = 50.0
    upweight_g: float = 25.0
    dip_mm: float = 10.0
    press_mm: float = 7.5
    release_mm: float = 3.0
    white_key_mass_kg: float = .035
    black_key_mass_kg: float = .022
    damping_Nm_s_per_rad: float = .0015
    spring_Nm_per_rad: float = .005

    def validate(self) -> None:
        v = np.asarray(list(asdict(self).values()), dtype=np.float64)
        if not np.all(np.isfinite(v)):
            raise ValueError("piano parameters must be finite")
        if not (0.0 < self.upweight_g <= self.downweight_g <= 1000.0):
            raise ValueError("require 0 < upweight <= downweight <= 1000 grams")
        if not 0 < self.release_mm < self.press_mm < self.dip_mm <= 20.0:
            raise ValueError("require 0 < release < press < dip <= 20 mm")
        if min(self.white_key_mass_kg, self.black_key_mass_kg) <= 0 or min(self.damping_Nm_s_per_rad, self.spring_Nm_per_rad) < 0:
            raise ValueError("key mass must be positive and damping/stiffness nonnegative")

    @property
    def balance_g(self) -> float:
        return (self.downweight_g + self.upweight_g) / 2

    @property
    def friction_g(self) -> float:
        return (self.downweight_g - self.upweight_g) / 2


@dataclass(frozen=True)
class KeyGeometry:
    midi: int
    name: str
    white: bool
    x_m: float
    width_m: float
    front_y_m: float
    length_m: float
    top_z_m: float
    reference_y_m: float
    pivot_y_m: float
    pivot_z_m: float
    # Wider front and narrower/notched rear for white keys. Each part:
    # local x center (relative to key), y center from pivot, half width, half length.
    parts: tuple[tuple[float, float, float, float], ...]

    @property
    def lever_m(self) -> float:
        return self.pivot_y_m - self.reference_y_m

    @property
    def point_z_m(self) -> float:
        return self.top_z_m - self.pivot_z_m


def _all_centers() -> dict[int, float]:
    whites = [n for n in range(FIRST_MIDI, LAST_MIDI + 1) if is_white(n)]
    xs = {n: (i - (len(whites) - 1) / 2) * WHITE_PITCH_M for i, n in enumerate(whites)}
    for n in range(FIRST_MIDI, LAST_MIDI + 1):
        if not is_white(n):
            xs[n] = .5 * (xs[n - 1] + xs[n + 1])
    return xs


def piano_geometry(first: int = FIRST_MIDI, last: int = LAST_MIDI, *, centered: bool = True) -> list[KeyGeometry]:
    """Ordered chromatic subset; 88-key full layout has 52 white + 36 black keys.

    Black keys sit in the gaps between natural key fronts; white rear sections
    are notched to avoid overlap. All lengths are meters.
    """
    if not FIRST_MIDI <= first <= last <= LAST_MIDI:
        raise ValueError("range must be a nonempty subset of MIDI 21..108")
    xs = _all_centers()
    offset = .5 * (xs[first] + xs[last]) if centered else 0.
    result = []
    for n in range(first, last + 1):
        white = is_white(n)
        if white:
            front_y, reference_y, top_z, width = KEY_FRONT_M, .015, WHITE_TOP_M, WHITE_PITCH_M - WHITE_GAP_M
            lo, hi = -width/2, width/2
            # Neighbor geometry is based on the full keyboard, also at subset edges.
            if n > FIRST_MIDI and not is_white(n - 1):
                lo = -WHITE_PITCH_M/2 + BLACK_WIDTH_M/2 + WHITE_GAP_M/2
            if n < LAST_MIDI and not is_white(n + 1):
                hi = WHITE_PITCH_M/2 - BLACK_WIDTH_M/2 - WHITE_GAP_M/2
            parts = ((0., (BLACK_FRONT_M + front_y)/2 - PIVOT_Y_M, width/2, (BLACK_FRONT_M-front_y)/2),
                     ((lo+hi)/2, (PIVOT_Y_M + BLACK_FRONT_M)/2 - PIVOT_Y_M,
                      (hi-lo)/2, (PIVOT_Y_M - BLACK_FRONT_M)/2))
        else:
            front_y, reference_y, top_z, width = BLACK_FRONT_M, .070, BLACK_TOP_M, BLACK_WIDTH_M
            parts = ((0., (PIVOT_Y_M+front_y)/2-PIVOT_Y_M, width/2, (PIVOT_Y_M-front_y)/2),)
        result.append(KeyGeometry(n, note_name(n), white, xs[n]-offset, width, front_y,
                                  PIVOT_Y_M-front_y, top_z, reference_y, PIVOT_Y_M, PIVOT_Z_M, parts))
    return result


def _depth(key: KeyGeometry, q: float) -> float:
    return key.lever_m * math.sin(q) + key.point_z_m * (1-math.cos(q))


def _dip_angle(key: KeyGeometry, dip_m: float) -> float:
    lo, hi = 0., math.pi/4
    for _ in range(50):
        mid = (lo + hi)/2
        if _depth(key, mid) < dip_m:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def append_piano(worldbody: ET.Element, keys: list[KeyGeometry], params: PianoKeyParams = PianoKeyParams(),
                 *, probe_notes: Iterable[int] = (), origin_m=(0., 0., 0.),
                 prefix="piano", per_key_params: Mapping[int,PianoKeyParams] | None = None) -> dict[int, dict[str, float]]:
    """Append articulated piano keys to an MJCF worldbody for later hand integration.

    The keys have collision type=1, affinity=2. Set the robotic finger or probe
    geoms' collision type to include bit 2 and affinity to include bit 1.
    The hidden rear counterweights and case are noncolliding.
    """
    params.validate()
    if not keys:
        raise ValueError("no keys")
    notes = {k.midi for k in keys}
    overrides={} if per_key_params is None else dict(per_key_params)
    if not set(overrides)<=notes:raise ValueError("unknown per-key parameter override")
    for profile in overrides.values():
        profile.validate()
        if (profile.dip_mm,profile.press_mm,profile.release_mm)!=(params.dip_mm,params.press_mm,params.release_mm):
            raise ValueError("per-key override must keep common event thresholds/dip")
    probe_notes = tuple(probe_notes)
    if not set(probe_notes) <= notes:
        raise ValueError("probe notes must exist in the keyboard")
    ox, oy, oz = map(float, origin_m)
    stats = {}
    for key in keys:
        n = key.midi
        profile=overrides.get(n,params)
        name = f"{prefix}_key_{n}"
        b = ET.SubElement(worldbody, "body", name=name, pos=_vec((ox+key.x_m, oy+key.pivot_y_m, oz+key.pivot_z_m)))
        qmax = _dip_angle(key, profile.dip_mm*1e-3)
        # Rotational friction is the front-reference equivalent of static
        # friction = (downweight-upweight)/2. The force difference is not a spring trick.
        friction_torque = profile.friction_g / 1000 * G * key.lever_m
        ET.SubElement(b, "joint", name=f"{name}_hinge", type="hinge", axis="1 0 0",
                      range=_vec((0., qmax)), limited="true", solreflimit=".003 1",
                      solimplimit=".99 .999 .0001", margin="0", solreffriction=".002 1", solimpfriction=".999 .9999 .0001", frictionloss=f"{friction_torque:.10g}",
                      damping=f"{profile.damping_Nm_s_per_rad:.10g}", stiffness=f"{profile.spring_Nm_per_rad:.10g}")
        mfront = profile.white_key_mass_kg if key.white else profile.black_key_mass_kg
        total_area = sum(4*part[2]*part[3] for part in key.parts)
        front_moment = 0.
        for i, (x, y, hw, hl) in enumerate(key.parts):
            mass = mfront * 4*hw*hl / total_area
            front_moment += mass*y
            ET.SubElement(b, "geom", name=f"{name}_surface_{i}", type="box",
                          pos=_vec((x, y, key.point_z_m-KEY_THICKNESS_M/2)),
                          size=_vec((hw, hl, KEY_THICKNESS_M/2)), mass=f"{mass:.10g}",
                          rgba=".92 .92 .89 1" if key.white else ".08 .09 .10 1",
                          friction=".55 .01 .001", contype="1", conaffinity="2")
        # Balance force is gravitational, achieved by a real rear mass. With
        # positive key depression, front masses assist and rear masses return.
        rear_mass = ((profile.balance_g / 1000)*key.lever_m-front_moment)/WEIGHT_ARM_M
        ET.SubElement(b, "geom", name=f"{name}_counterweight", type="box",
                      pos=_vec((0., WEIGHT_ARM_M, WEIGHT_Z_M)),
                      size=_vec((min(key.width_m/2, .008), .014, .009)),
                      mass=f"{rear_mass:.10g}", rgba=".48 .46 .39 1", contype="0", conaffinity="0")
        ET.SubElement(b, "site", name=f"{name}_reference", type="sphere", size=".001",
                      rgba="1 .7 .2 .45", pos=_vec((0., -key.lever_m, key.point_z_m)))
        stats[n] = {"rear_counterweight_kg": rear_mass, "front_key_mass_kg": mfront,
                    "balance_force_N": profile.balance_g/1000*G,
                    "friction_force_N": profile.friction_g/1000*G,
                    "friction_torque_Nm": friction_torque,
                    "dip_angle_rad": qmax}
        if n in probe_notes:
            # A passive, independently force-driven finger-tip surrogate. It
            # travels vertically and presses the key through actual collisions.
            rad = .004
            pr = ET.SubElement(worldbody,"body",name=f"{prefix}_probe_{n}",gravcomp="1",
                               pos=_vec((ox+key.x_m,oy+key.reference_y_m,oz+key.top_z_m+rad+.003)))
            ET.SubElement(pr,"joint",name=f"{prefix}_probe_{n}_slide",type="slide",
                          axis="0 0 -1",range="0 .022",limited="true",damping=".075",
                          solreflimit=".003 1",solimplimit=".99 .999 .0001")
            ET.SubElement(pr,"geom",name=f"{prefix}_probe_{n}_pad",type="sphere",size=f"{rad:g}",
                          mass=".018",rgba=".75 .62 .43 1",contype="2",conaffinity="1",
                          friction=".65 .01 .001",solref=".004 1")
    left = min(k.x_m-k.width_m/2 for k in keys)-.015
    right = max(k.x_m+k.width_m/2 for k in keys)+.015
    ET.SubElement(worldbody,"geom",name=f"{prefix}_case",type="box",
                  pos=_vec((ox+(left+right)/2,oy+.105,oz+.009)),
                  size=_vec(((right-left)/2,.117,.009)),rgba=".18 .16 .14 1",
                  contype="0",conaffinity="0")
    return stats


def build_piano_xml(first=FIRST_MIDI,last=LAST_MIDI,params=PianoKeyParams(),probe_notes=(),dt=.001,per_key_params=None):
    if not .0002 <= dt <= .005:
        raise ValueError("dt must be .2..5 milliseconds")
    keys=piano_geometry(first,last)
    root=ET.Element("mujoco",model="weighted_piano_keyboard")
    ET.SubElement(root,"compiler",angle="radian",autolimits="true")
    ET.SubElement(root,"option",timestep=f"{dt:g}",gravity="0 0 -9.81",integrator="implicitfast",
                  cone="elliptic",solver="Newton",iterations="40")
    world=ET.SubElement(root,"worldbody")
    ET.SubElement(world,"light",pos="0 -.2 1",dir="0 .1 -1")
    stats=append_piano(world,keys,params,probe_notes=tuple(probe_notes),per_key_params=per_key_params)
    return ET.tostring(root,encoding="unicode"),keys,stats


class Piano:
    """Physics step, contact force sensors, silent threshold-trigger events.

    'applied_force_N' is the requested external vertical force (calibration
    load, not inferred contact). 'contact_force_N' comes from MuJoCo contact
    solutions, for physical finger probes or later robot finger geoms.
    """
    def __init__(self,first=FIRST_MIDI,last=LAST_MIDI,params=PianoKeyParams(),probe_notes=(),dt=.001,augment_xml=None,per_key_params=None):
        self.params=params
        self.probe_notes=tuple(probe_notes)
        self.xml,self.keys,self.weight_stats=build_piano_xml(first,last,params,self.probe_notes,dt,per_key_params=per_key_params)
        if augment_xml is not None:
            self.xml=augment_xml(self.xml,self.keys)
        self.model=mujoco.MjModel.from_xml_string(self.xml)
        self.data=mujoco.MjData(self.model)
        self.dt=float(self.model.opt.timestep)
        self.notes=[k.midi for k in self.keys]
        self.geometry={k.midi:k for k in self.keys}
        self.index={n:i for i,n in enumerate(self.notes)}
        self.joint={n:int(self.model.joint(f"piano_key_{n}_hinge").id) for n in self.notes}
        self.qaddr={n:int(self.model.jnt_qposadr[j]) for n,j in self.joint.items()}
        self.daddr={n:int(self.model.jnt_dofadr[j]) for n,j in self.joint.items()}
        self.body={n:int(self.model.body(f"piano_key_{n}").id) for n in self.notes}
        self.refsite={n:int(self.model.site(f"piano_key_{n}_reference").id) for n in self.notes}
        self.key_geoms={}
        for n in self.notes:
            for i in range(len(self.geometry[n].parts)):
                self.key_geoms[int(self.model.geom(f"piano_key_{n}_surface_{i}").id)]=n
        self.probe_daddr={n:int(self.model.jnt_dofadr[self.model.joint(f"piano_probe_{n}_slide").id]) for n in self.probe_notes}
        self.probe_geom={int(self.model.geom(f"piano_probe_{n}_pad").id):n for n in self.probe_notes}
        self._pressed={n:False for n in self.notes}
        self._applied={n:0. for n in self.notes}
        self._contact={n:0. for n in self.notes}
        self.events=[]
        self.reset()

    def reset(self,settle_s=.12):
        mujoco.mj_resetData(self.model,self.data)
        self._pressed={n:False for n in self.notes}
        self._applied={n:0. for n in self.notes}
        self._contact={n:0. for n in self.notes}
        self.events=[]
        mujoco.mj_forward(self.model,self.data)
        for _ in range(round(settle_s/self.dt)):
            mujoco.mj_step(self.model,self.data)
        self.data.time=0.
        mujoco.mj_forward(self.model,self.data)

    def depth_m(self,n):
        return _depth(self.geometry[n],float(self.data.qpos[self.qaddr[n]]))

    def velocity_m_s(self,n):
        k=self.geometry[n];q=float(self.data.qpos[self.qaddr[n]])
        return (k.lever_m*math.cos(q)+k.point_z_m*math.sin(q))*float(self.data.qvel[self.daddr[n]])

    def _contacts(self):
        sums={n:0. for n in self.notes};f=np.zeros(6)
        for i,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2)
            n=self.key_geoms.get(a,self.key_geoms.get(b))
            if n is not None:
                mujoco.mj_contactForce(self.model,self.data,i,f)
                sums[n]+=max(0.,float(f[0]))
        return sums

    def step(self,forces_N: Mapping[int,float] | None = None, *, probe_forces_N: Mapping[int,float] | None = None, steps=1):
        forces_N={} if forces_N is None else forces_N
        probe_forces_N={} if probe_forces_N is None else probe_forces_N
        if not set(forces_N)<=set(self.notes) or not set(probe_forces_N)<=set(self.probe_notes):
            raise ValueError("unknown key/probe")
        if steps<1 or not all(np.isfinite(v) and v>=0 for v in [*forces_N.values(),*probe_forces_N.values()]):
            raise ValueError("steps positive and downward force nonnegative finite")
        self._applied={n:float(forces_N.get(n,0.)) for n in self.notes}
        start=len(self.events)
        for _ in range(steps):
            self.data.qfrc_applied[:]=0
            # Apply downward force at the actual current reference site. This
            # gives the correct moment arm and leaves inertia/gravity to MuJoCo.
            for n,f in forces_N.items():
                mujoco.mj_applyFT(self.model,self.data,np.array([0.,0.,-f]),np.zeros(3),
                                 self.data.site_xpos[self.refsite[n]],self.body[n],self.data.qfrc_applied)
            for n,f in probe_forces_N.items():
                self.data.qfrc_applied[self.probe_daddr[n]]+=f
            mujoco.mj_step(self.model,self.data)
            self._contact=self._contacts()
            for n in self.notes:
                depth=self.depth_m(n)*1000
                vel=self.velocity_m_s(n)*1000
                if not self._pressed[n] and depth>=self.params.press_mm:
                    self._pressed[n]=True
                    # No MIDI sound. Velocity is an explicit heuristic, not a
                    # measurement of real hammer speed or acoustic loudness.
                    self.events.append({"type":"key_on","midi":n,"time_s":float(self.data.time),
                                        "depth_mm":depth,"velocity_mm_s":vel,
                                        "velocity_0_127":int(np.clip(round(127*max(0.,vel)/500),1,127))})
                elif self._pressed[n] and depth<=self.params.release_mm:
                    self._pressed[n]=False
                    self.events.append({"type":"key_off","midi":n,"time_s":float(self.data.time),
                                        "depth_mm":depth,"velocity_mm_s":vel,"velocity_0_127":0})
        return self.events[start:]

    def snapshot(self,notes: Iterable[int] | None=None):
        if notes is None:
            notes=self.notes
        keys=[]
        for n in notes:
            k=self.geometry[n]
            keys.append({"midi":n,"name":k.name,"white":k.white,
                         "depth_mm":self.depth_m(n)*1000,"velocity_mm_s":self.velocity_m_s(n)*1000,
                         "hinge_angle_rad":float(self.data.qpos[self.qaddr[n]]),
                         "reference_pos_m":self.data.site_xpos[self.refsite[n]].tolist(),
                         "applied_force_N":self._applied[n],"contact_force_N":self._contact[n],
                         "pressed":self._pressed[n]})
        return {"time_s":float(self.data.time),"keys":keys,
                "probes":[{"midi":n,"travel_mm":float(self.data.qpos[self.model.jnt_qposadr[self.model.joint(f'piano_probe_{n}_slide').id]])*1000}
                          for n in self.probe_notes]}

    def manifest(self):
        return {"schema":"openhand.piano.geometry.v1","units":"m, kg, N, rad; depth and velocity telemetry in mm and mm/s",
                "model":"gravity-balanced hinged key, rear counterweight, static joint friction, damping, weak return spring; reduced-order",
                "params":asdict(self.params),"dt_s":self.dt,"nv":int(self.model.nv),"nq":int(self.model.nq),
                "probes":[{"midi":n,"body_name":f"piano_probe_{n}","joint_name":f"piano_probe_{n}_slide",
                           "pad_geom_name":f"piano_probe_{n}_pad","joint_id":int(self.model.joint(f"piano_probe_{n}_slide").id),
                           "qpos_address":int(self.model.jnt_qposadr[self.model.joint(f"piano_probe_{n}_slide").id]),
                           "dof_address":self.probe_daddr[n]} for n in self.probe_notes],
                "keys":[{**asdict(k),"lever_m":k.lever_m,"point_z_m":k.point_z_m,
                         "joint_name":f"piano_key_{k.midi}_hinge","body_name":f"piano_key_{k.midi}",
                         "reference_site_name":f"piano_key_{k.midi}_reference",
                         "joint_id":self.joint[k.midi],"qpos_address":self.qaddr[k.midi],"dof_address":self.daddr[k.midi],
                         "body_id":self.body[k.midi],"reference_site_id":self.refsite[k.midi],
                         "surface_geom_ids":[int(self.model.geom(f"piano_key_{k.midi}_surface_{i}").id) for i in range(len(k.parts))],
                         **self.weight_stats[k.midi]} for k in self.keys]}


def demo(out: Path,first=FIRST_MIDI,last=LAST_MIDI,params=PianoKeyParams()):
    """Export reproducible weighted-key geometry and isolated press/release traces."""
    out.mkdir(parents=True,exist_ok=True)
    chosen=[n for n in (60,64) if first<=n<=last]
    if len(chosen)<2:
        chosen=list(range(first,min(first+2,last+1)))
    # In full keyboards, use physical probe contacts, independent on both notes.
    p=Piano(first,last,params,probe_notes=chosen)
    json_write(out/"piano_geometry.json",p.manifest())
    (out/"piano_weighted.xml").write_text(p.xml,encoding="utf-8")
    rows=[]
    t0=time.perf_counter()
    for i in range(1600):
        t=i*p.dt
        # Two isolated force tests, including overlap, not a song/sequence.
        loads={}
        if .10<=t<.65:loads[chosen[0]]=.72
        if len(chosen)>1 and .28<=t<.95:loads[chosen[1]]=.66
        events=p.step(probe_forces_N=loads)
        if i%10==0 or events:
            row=p.snapshot(chosen)
            row["probe_input_force_N"]={str(n):loads.get(n,0.) for n in chosen}
            row["events"]=list(events)
            rows.append(row)
    elapsed=time.perf_counter()-t0
    trace={"schema":"openhand.piano.trace.v1","notes":chosen,"frames":rows,"events":p.events,
           "benchmark":{"physics_steps":1600,"seconds_wall":elapsed,"steps_per_s":1600/elapsed,
                        "nv":int(p.model.nv),"nu":int(p.model.nu)},
           "note":"Independent silent mechanical presses through physical probes. Geometry from model, not camera sensing."}
    json_write(out/"piano_demo_trace.json",trace)
    print(json.dumps({"keys":len(p.keys),"events":p.events,"benchmark":trace["benchmark"]},ensure_ascii=False))
    return trace


def export_profiles(out: Path,params=PianoKeyParams()):
    """Native and WASM portable profiles; no Python-specific model features."""
    out.mkdir(parents=True,exist_ok=True)
    profiles=[("piano_88",21,108,()),("piano_local_13",60,72,()),
              ("piano_local_13_5probes",60,72,(60,62,64,65,67))]
    for name,first,last,probes in profiles:
        p=Piano(first,last,params,probe_notes=probes)
        (out/(name+".xml")).write_text(p.xml,encoding="utf-8")
        json_write(out/(name+"_geometry.json"),p.manifest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--first",type=int,default=FIRST_MIDI);p.add_argument("--last",type=int,default=LAST_MIDI)
    p.add_argument("--downweight-g",type=float,default=50.);p.add_argument("--upweight-g",type=float,default=25.)
    p.add_argument("--dip-mm",type=float,default=10.)
    p.add_argument("--export-profiles",action="store_true")
    args=p.parse_args()
    params=PianoKeyParams(args.downweight_g,args.upweight_g,args.dip_mm)
    demo(args.out,args.first,args.last,params)
    if args.export_profiles:
        export_profiles(args.out,params)


if __name__=="__main__":
    main()

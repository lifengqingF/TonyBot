"""Fixed base registration and evaluator-only clearance for the historical rig."""
import math
import xml.etree.ElementTree as ET
import mujoco as mj
from .reduced18_case_boundary import BOXES

ARM = ("upper_arm_shell", "forearm_shell", "wrist_adapter")


def install(xml, setback):
    if not 0 <= setback <= 10:
        raise ValueError("setback outside screen")
    root = ET.fromstring(xml)
    shoulder = root.find(".//joint[@name='yaw']/..")
    position = list(map(float, shoulder.get("pos").split()))
    position[1] -= setback*.001
    shoulder.set("pos", " ".join(map(str, position)))
    for name, body in zip(ARM, (shoulder, shoulder.find("body"), shoulder.find("body/body"))):
        g = body.find("geom")
        if g.get("type")!="capsule" or float(g.get("size"))!=.018:
            raise ValueError("unexpected arm geometry")
        g.set("name",name)
    return ET.tostring(root,encoding="unicode")


def tip_gap(point,lo,hi,radius):
    """Signed endpoint sphere to box. Required translation is along negative Y."""
    x,y,z = point
    dx,dy,dz = [max(a-v,v-b,0.) for v,a,b in zip(point,lo,hi)]
    distance = math.hypot(dx,dy,dz)
    if not distance:
        distance = max(max(a-v,v-b) for v,a,b in zip(point,lo,hi))
    transverse = math.hypot(dx,dz)
    shift = (max(0.,y-lo[1]+math.sqrt(max(0.,radius**2-transverse**2)))
             if distance<radius and transverse<radius else 0.)
    return distance-radius,shift


class Survey:
    def __init__(self,m,rail):
        self.tip = m.geom("wrist_adapter").id
        self.radius, self.half = m.geom_size[self.tip,:2]*1000
        self.pairs = {}
        self.steps = 0
        self.min_tip = [1e6]
        self.required = [0.]
        self.check = bool(rail)
        if rail:
            for name in BOXES:
                for g in range(m.ngeom):
                    if m.geom_contype[g]&2:
                        self.pairs[g,m.geom(name).id] = [1e6]

    def sample(self,m,d,ms):
        self.steps += 1
        j = self.tip
        # MuJoCo fromto may reverse capsule local z. Pick the keyboard end.
        axis = d.geom_xmat[j,2::3]
        x,y,z = d.geom_xpos[j]*1000 + (self.half if axis[1]>0 else -self.half)*axis
        lo,hi = BOXES["front_rail"]
        dist,shift = tip_gap((x,y,z),lo,hi,self.radius)
        if dist < self.min_tip[0]:
            self.min_tip = [dist,ms,x,y,z]
        if shift>self.required[0]:
            self.required = [shift,ms]
        for (a,b),record in self.pairs.items():
            gap = mj.mj_geomDistance(m,d,a,b,2.,None)*1000
            if gap<record[0]:
                record[:] = [gap,ms]

    def report(self,m):
        return dict(samples=self.steps,tip_mm_ms_xyz=self.min_tip,
                    additional_tip_setback_mm_ms=self.required,
                    gaps_mm_ms={m.geom(a).name+"/"+m.geom(b).name:v
                                for (a,b),v in self.pairs.items()})

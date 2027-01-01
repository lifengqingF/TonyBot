"""Reduced-order two-port Bowden model. All line forces are passive MuJoCo elements."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
import numpy as np
from .semantic_passive import hardware
from .semantic_mass import neutral,ARM
from .reduced18_drive import DT


@dataclass(frozen=True)
class Housing:
    base: str
    yaw: float
    index: bool = False
    drag_scale: float = 1.
    trim: bool = False
    housing_k: float = 12000.
    liner_clearance: float = .00010
    moving_kg: float = .0015
    fitted: bool = False

    def bends(self,axis,suffix):
        if self.fitted and axis=="wrist_pitch":
            # Fixed neutral bend sensitivities from bowden_layout.derivatives.
            values = ((-.21187,-1.11182,.15990,.46033,-.14756) if suffix=="pull"
                      else (.21713,-1.14042,-.15733,.42129,.15583))
            return dict(zip(ARM[:5],values))
        return {x:1. for x in (("elbow_hinge","dev","wrist") if axis=="index_flex"
                               else ("elbow_hinge",))}

    @property
    def axes(self):
        return ("wrist_pitch","index_flex") if self.index else ("wrist_pitch",)

    @property
    def extra(self):
        return 2*len(self.axes)

    def mount(self,xml):
        root = ET.fromstring(hardware(self.base,"balanced").mount(xml))
        world = root.find("worldbody")
        first = list(world).index(world.find("body[@name='thumb_opposition']"))
        # Two 0.82 m housings per motor. Lump installed mass at link centers.
        for joint in ("yaw","elbow_hinge"):
            b = world.find(f".//joint[@name='{joint}']/..")
            inertial = b.find("inertial")
            mass = .009*len(self.axes)
            inertial.set("mass",str(float(inertial.get("mass"))+mass))
            diag = np.fromstring(inertial.get("diaginertia"),sep=" ")
            diag += mass*np.array([.014**2,.32**2/12+.014**2/2,.32**2/12+.014**2/2])
            inertial.set("diaginertia"," ".join(map(str,diag)))
        if self.index:
            wrist = world.find(".//joint[@name='wrist']/..").find("geom")
            wrist.set("mass",str(float(wrist.get("mass"))+.005))
        for axis in self.axes:
            finger = axis=="index_flex"
            for suffix in ("pull","return"):
                name = axis+"_"+suffix
                slide = "core_"+name
                body = ET.Element("body",name=slide,pos="0 0 0")
                world.insert(first,body)
                ET.SubElement(body,"inertial",pos="0 0 0",mass=str(self.moving_kg),
                              diaginertia="1e-8 1e-8 1e-8")
                ET.SubElement(body,"joint",name=slide,type="slide",axis="1 0 0",
                              range="-.03 .03",damping=".35",
                              frictionloss=str(self.drag_scale*(.48 if finger else .20)),
                              solreffriction=".002 1",solimpfriction=".99 .999 .001")
                distal = root.find(f"./tendon/fixed[@name='{name}']")
                proximal = ET.SubElement(root.find("tendon"),"fixed",name="in_"+name)
                radius = distal[0].get("coef")
                assert distal[0].get("joint")==axis
                distal[0].set("joint",slide)
                distal[0].set("coef","1")
                ET.SubElement(proximal,"joint",joint=axis,coef=radius)
                ET.SubElement(proximal,"joint",joint=slide,coef="-1")
                # Local inner-wall path residual at a precurved housing.
                # Both lines change together with signed bend angle.
                for j,slope in self.bends(axis,suffix).items():
                    ET.SubElement(proximal,"joint",joint=j,coef=str(-self.liner_clearance*slope))
                k = float(distal.get("stiffness"))
                preload = -k*float(distal.get("springlength").split()[1])
                # Keep two half-line springs in series with housing compliance.
                for branch,rate in ((proximal,2*k),(distal,1/(.5/k+1/self.housing_k))):
                    branch.set("stiffness",str(rate))
                    branch.set("springlength",f"-1.5 {-preload/rate}")
        if self.trim:
            for joint,shift in zip(ARM,bias(self.index)):
                j = world.find(f".//joint[@name='{joint}']")
                j.set("springref",str(float(j.get("springref"))+shift/float(j.get("stiffness"))))
        return ET.tostring(root,encoding="unicode")


def bias(index):
    # Offline fixed trim from a separate neutral design assembly.
    from .reduced18_margin_model import bench
    result = []
    def measure(xml):
        stock = hardware("reference","balanced").mount(xml)
        loaded = Housing("reference",1.,index).mount(xml)
        result.extend(neutral(ET.fromstring(loaded))-neutral(ET.fromstring(stock)))
        return stock
    bench(20295400,42,.675,support=measure)
    return result


class HousingTrace:
    def __init__(self,m,fixture):
        self.names = [a+"_"+s for a in fixture.axes for s in ("pull","return")]
        self.ids = [m.tendon(n).id for n in self.names]
        self.src = [m.tendon("in_"+n).id for n in self.names]
        self.v = [m.joint("core_"+n).dofadr[0] for n in self.names]
        self.q = [m.joint("core_"+n).qposadr[0] for n in self.names]
        self.axis = [m.joint(n).qposadr[0] for n in ARM]
        self.slopes = np.array([[fixture.bends(axis,suffix).get(j,0.) for j in ARM]
                                for axis in fixture.axes for suffix in ("pull","return")])
        self.fixture = fixture
        self.rows = []
        self.m = m

    def before(self,d):
        m = self.m
        self.speed = d.qvel[self.v].copy()
        self.x = d.qpos[self.q].copy()
        self.angles = d.qpos[self.axis].copy()
        self.current = d.ctrl[[16,0]].copy()
        self.rotor = d.qvel[m.jnt_dofadr[m.actuator_trnid[[16,0],0]]].copy()

    def sample(self,d):
        m = self.m
        tension = np.maximum(0,m.tendon_stiffness*(d.ten_length-m.tendon_lengthspring[:,1]))
        a,b = tension[self.src],tension[self.ids]

        h = self.fixture
        common = -1000*h.liner_clearance*(self.slopes@self.angles)
        self.rows.append(np.r_[a,b,b*1000/h.housing_k,1000*self.x,1000*self.speed,
                              1000*d.ten_velocity[self.ids],common,self.current,self.rotor])

    def finish(self):
        rows = np.array(self.rows)
        keys = [n+"_"+x for x in ("in_N","out_N","housing_mm","stroke_mm","core_mm_s","out_mm_s")
                for n in self.names]+[n+"_residual_mm" for n in self.names]+["M17_A","M1_A",
                                      "M17_rad_s","M1_rad_s"]
        return dict(columns=keys,limits={k:[float(x.min()),float(x.max())]
                     for k,x in zip(keys,rows.T,strict=True)},sample_ms=10,
                    trace=rows[::round(.010/DT)].round(7).tolist())

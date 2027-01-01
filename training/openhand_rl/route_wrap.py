"""Finite radius elbow sheave, frictionless spatial tendon experiment."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
from .semantic_route import Route,compile_pose,NAMES,vector


@dataclass(frozen=True)
class Sheave(Route):
    radius_mm: float = 6.
    trim: bool = False

    def mount(self,xml):
        root = ET.fromstring(super().mount(xml))
        upper = root.find(".//joint[@name='yaw']/..")
        m,d = compile_pose(root)
        extensions = []
        for sign,name in zip((1,-1),NAMES):
            t = root.find(f"./tendon/spatial[@name='{name}']")
            extensions.append(d.ten_length[m.tendon(name).id]-float(t.get("springlength").split()[1]))
            # Separate grooves on two coaxial ideal free pulleys. Set outer
            # tangent using a sidesite on the convex side of the elbow.
            y = sign*.003
            ET.SubElement(upper,"geom",type="cylinder",name=name+"_pulley",
                          fromto=vector([.32,y-.001,0,.32,y+.001,0]),
                          size=str(self.radius_mm*.001),contype="0",conaffinity="0",
                          mass="0",group="5",rgba="0 0 0 0")
            eye = upper.find(f"site[@name='{name}_5']")
            eye.set("pos",vector([.33,y,-.010]))
            t.remove(t[5])
            t.insert(5,ET.Element("geom",geom=name+"_pulley",sidesite=name+"_5"))
        m,d = compile_pose(root)
        for name,extension in zip(NAMES,extensions):
            root.find(f"./tendon/spatial[@name='{name}']").set("springlength",
                f"0 {d.ten_length[m.tendon(name).id]-extension}")
        if self.trim:
            # Offset only the known neutral torque. No live compensation.
            joint = root.find(".//joint[@name='elbow_hinge']")
            delta = 2*2.5*self.radius_mm*.001/float(joint.get("stiffness"))
            joint.set("springref",str(float(joint.get("springref"))+delta))
        return ET.tostring(root,encoding="unicode")

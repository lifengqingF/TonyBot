"""Assumed physical front boundary for the rejected open-front path."""
import xml.etree.ElementTree as ET

# mm bounds in the fixed piano frame, resting white key top z=40
BOXES = {"front_rail":((-225,-36,0),(225,-6,35)),
         "key_bed":((-225,-6,0),(225,130,12))}


def enclose(xml):
    root = ET.fromstring(xml)
    world = root.find("worldbody")
    for name,(lo,hi) in BOXES.items():
        pos = " ".join(str((a+b)/2000) for a,b in zip(lo,hi))
        size = " ".join(str((b-a)/2000) for a,b in zip(lo,hi))
        ET.SubElement(world,"geom",type="box",name=name,pos=pos,size=size,
                      contype="1",conaffinity="2",rgba=".20 .14 .10 1",
                      friction=".55 .01 .001",solref=".003 1")
    return ET.tostring(root,encoding="unicode")

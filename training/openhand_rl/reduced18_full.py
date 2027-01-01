"""H: fixed-base eighteen-rotor assembly. No runtime pose constraints."""
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from .piano import Piano,PianoKeyParams
from .reduced18_drive import DT,add
from .reduced18_group_bench import mount as ordinary
from .reduced18_thumb_bench import mount as thumb
from .reduced18_thumb_arm import attach
from .reduced18_groups import HAND

DIGITS = (*HAND,"thumb")
# Distinct green, red, blue, magenta, cyan pigments.
PIGMENT = [".01 1 .01 1","1 .01 .01 1",".01 .01 1 1","1 .01 1 1",".01 1 1 1"]


def build(xml,keys,offset,gap,stiffness):
    fingers = ET.fromstring(ordinary(xml,keys,0,[gap]*4,stiffness))
    def mount(root,body,pos):
        # Same horizontal neutral frame as the thumb-arm bench.
        palm = ET.Element("body",name="mount",euler="0 0 0")
        specs = attach(root,palm,[offset+.0235,-.048,.045+gap])
        upper = root.find(".//joint[@name='yaw']/..")
        for geom in upper.iter("geom"):
            geom.set("contype","130")
            geom.set("conaffinity","253")
        # Fixed mechanical bias for extra distal mass. No runtime adjustment.
        for joint,k,b,load in zip(upper.iter("joint"),
                [1.5,65.,8.,42.,3.,7.,.55],[.7,2.,.4,1.,.08,.1,.04],
                [0.,.69,0.,.435,0.,.122,0.]):
            joint.set("stiffness",str(k))
            joint.set("damping",str(b))
            joint.set("springref",str(load/k))
        for i,name in enumerate(DIGITS):
            if i<4:
                digit = fingers.find(f"./worldbody/body[@name='{name}_link0']")
                digit.set("pos",f"{(i-1)*.0235} 0 .014")
            else:
                digit = body
                digit.set("pos","-.043 -.004 0")
                digit.find(".//geom[@name='pad']").set("name","thumb_pad")
            for j,geom in enumerate(digit.iter("geom")):
                geom.set("contype",str(2|(4<<i)))
                geom.set("conaffinity",str(253^(4<<i)))
                if geom.get("name")==name+"_pad":
                    geom.set("rgba",PIGMENT[i])
                    if i<4:
                        geom.set("solref",".003 1")
                        geom.set("size",".0065")
                else:
                    geom.set("name",name+f"_bone{j}")
            for joint in digit.iter("joint"):
                joint.set("solreflimit",".0015 1")
                joint.set("solimplimit",".99 .999 .0001")
            distal = digit.find("body/body")
            pad = distal.find("geom[@name='"+name+"_pad']")
            distal.remove(pad)
            backing = add(distal,"body",name=name+"_cushion",pos=pad.get("pos"))
            add(backing,"joint",name=name+"_compression",type="slide",axis="0 0 1",
                range="-.0002 .003",stiffness="800",damping="3",solreflimit=".0015 1")
            pad.set("pos","0 0 0")
            pad.set("priority","1")
            pad.set("solref",".003 1")
            pad.set("solimp",".55 .70 .001")
            backing.append(pad)
            palm.append(digit)
        return specs
    root = ET.fromstring(thumb(xml,keys,0,gap,stiffness,mount))
    for tag in ["worldbody","tendon","actuator"]:
        src,dst = fingers.find(tag),root.find(tag)
        if tag=="worldbody":
            for actuator in fingers.find("actuator"):
                dst.append(src.find(f"body[@name='{actuator.get('name')}']"))
        else:
            dst[:0] = list(src)
    for tendon in root.find("tendon"):
        if "_flex_" in tendon.get("name") and not tendon.get("name").startswith("thumb"):
            tendon.set("springlength",f"-1.5 {-4.8/stiffness}")
        if tendon.get("name").startswith(("wrist_deviation","shoulder_yaw")):
            tendon.set("springlength",f"-1.5 {-5./stiffness}")
    return ET.tostring(root,encoding="unicode")


def bench(seed):
    rng = np.random.default_rng(seed)
    cfg = dict(offset=rng.uniform(-.001,.001),gap=rng.uniform(.004,.005),
               stiffness=rng.uniform(1300,1500))
    down = rng.uniform(46,54)
    piano = Piano(57,71,PianoKeyParams(downweight_g=down),dt=DT,
                  augment_xml=lambda xml,keys:build(xml,keys,**cfg))
    piano.reset(0)
    return piano,dict(seed=seed,down=down,**cfg)


def camera(model):
    model.vis.quality.offsamples = 0
    model.vis.global_.fovy = 26
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.lookat[:] = [.025,.022,.05]
    cam.distance,cam.azimuth,cam.elevation = .30,90.,-48.
    return cam


def layout(p):
    return {name:np.round(p.data.geom(name+"_pad").xpos*1000,2).tolist() for name in DIGITS}

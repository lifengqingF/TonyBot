"""H: two-rotor index on the existing weighted keyboard."""
import xml.etree.ElementTree as ET
import numpy as np
from .piano import Piano, PianoKeyParams
from .reduced18_drive import DT, Drive, Servo, add, drives, ramp


def digit(xml, keys, offset, gap, preload, stiffness):
    root = ET.fromstring(xml)
    key = next(k for k in keys if k.midi == 60)
    pos = f"{key.x_m-offset} {key.reference_y_m-.088} {key.top_z_m+.005+gap}"
    parent = root.find("worldbody")
    routing = {}
    for i,(length, spring, radius) in enumerate(zip(
            [.045,.025,.018], [.12,.075,.05], [.015,.0075,.003])):
        parent = add(parent, "body", name=f"link{i}", pos=pos)
        if i == 0:
            add(parent, "joint", name="spread", axis="0 0 -1", stiffness=".04",
                damping=".002", range="-.52 .52")
        routing[f"bend{i}"] = radius
        add(parent, "joint", name=f"bend{i}", axis="-1 0 0", stiffness=str(spring),
            damping=str([.003,.001,.0004][i]), range=["-.55 1.35","0 2.1","0 1.35"][i])
        add(parent, "geom", name=f"bone{i}", type="capsule", size=".003",
            fromto=f"0 0 0 0 {length-.005} 0", mass=str([.008,.005,.003][i]),
            contype="2", conaffinity="1")
        pos = f"0 {length} 0"
    add(parent, "geom", name="pad", type="sphere", size=".005", pos=pos,
        mass=".003", contype="2", conaffinity="1", solref=".003 1")
    drives(root, [(1,preload,routing),(2,1.5,{"spread":.007})], stiffness)
    return ET.tostring(root, encoding="unicode")


def bench(seed, preload=3.5):
    rng = np.random.default_rng(seed)
    offset = rng.choice([-1,1]) * rng.uniform(.012,.017)
    gap = rng.uniform(.0035,.0045)
    down = rng.uniform(46,54)
    stiffness = rng.uniform(1300,1500)
    p = Piano(59,62,PianoKeyParams(downweight_g=down),dt=DT,
              augment_xml=lambda xml,keys: digit(xml,keys,offset,gap,preload,stiffness))
    p.reset(0)
    return p, dict(seed=seed, offset_m=float(offset), gap_m=gap,
                   downweight_g=down, stiffness=stiffness, preload=preload)


def trial(seed, policy, preload=3.5):
    p, config = bench(seed, preload)
    m,d = p.model,p.data
    drive, servo = Drive(m,d), Servo(2)
    # Known fixture offset. No measured pose or key state used to steer.
    side = 1.53*np.arcsin(config["offset_m"]/.088)
    amplitude, start, release = policy
    peak = depth = 0.
    bad = set()
    request = np.zeros(2)
    bones = {m.geom(f"bone{i}").id for i in range(3)}
    for i in range(round(.7/DT)):
        if i%2 == 0:
            t = i*DT
            goal = np.array([amplitude*(ramp(t,start,.09)-ramp(t,release,.065)),
                             side*ramp(t,.015,.13)])
            request = servo.command(drive.sensors(sum(p._contact.values())),goal)
        drive.apply(request)
        p.step()
        peak = max(peak,sum(p._contact.values()))
        depth = max(depth,p.depth_m(60)*1000)
        if any(n != 60 and f > 0 for n,f in p._contact.items()):
            bad.add("wrong_contact")
        if any(bones.intersection(c.geom) for c in d.contact):
            bad.add("nonpad")
    if peak > 4:
        bad.add("force")
    if drive.peak["rad"] > 5:
        bad.add("travel")
    if any(p._pressed.values()) or max(p._contact.values()) > .01:
        bad.add("unreleased")
    times = [round(e["time_s"]*1000,3) for e in p.events]
    if [(e["midi"],e["type"]) for e in p.events] != [(60,"key_on"),(60,"key_off")]:
        bad.add("sequence")
    else:
        if abs(times[0]-300)>20 or abs(times[1]-460)>20:
            bad.add("timing")
        if not 140 <= round(times[1]-times[0],3) <= 180:
            bad.add("hold")
    return dict(config=config, policy=policy, events=p.events, times_ms=times, peak_N=peak,
                depth_mm=depth, drive=drive.peak, faults=sorted(bad), passed=not bad)

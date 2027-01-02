"""Offline axial backing coupon. SI units, no score or plant input."""
import json
import sys
from math import pi,cos,sin

MASS = .003
GAP = .00065
K = 1200.


def spring(x,k):
    return 800*x+k*max(0.,x-GAP)


def energy(x,k):
    return 400*x*x+.5*k*max(0.,x-GAP)**2


def test_cycle(k,damping=3.):
    # Displacement-controlled load cycle to 1.2 mm and back in 80 ms.
    dt = .00001
    work = peak = x = v = dissipated = max_x = rebound = 0.
    for i in range(8000):
        angle = (i+.5)*2*pi/8000
        disp = .0006*(1-cos(angle))
        rate = .0006*2*pi/.08*sin(angle)
        f = spring(disp,k)+damping*rate
        work += f*rate*dt
        peak = max(peak,f)
    # Independent step load and unload. No motor or piano in this test.
    history = []
    for i in range(10000):
        force = .8 if i<5000 else 0.
        v += (force-spring(x,k)-damping*v)*dt/MASS
        x += v*dt
        dissipated += damping*v*v*dt
        max_x = max(max_x,x)
        if i>=5000:
            rebound = min(rebound,x)
        if i%50==49:
            history.append([(i+1)*dt*1000,force,x*1000,v,energy(x,k)*1000])
    return dict(k=k,damping=damping,loop_mJ=work*1000,peak_N=peak,
                static_mm=[1000*(f/800 if f<=800*GAP else (f+k*GAP)/(800+k))
                           for f in (.55,.8,1.2)],
                step_peak_mm=max_x*1000,rebound_mm=rebound*1000,
                step_loss_mJ=dissipated*1000,step_ms_N_mm_mps_mJ=history)


if __name__=="__main__":
    with open(sys.argv[1],"x") as out:
        json.dump([test_cycle(k,d) for k,d in [(0.,3.),(K,3.),(.75*K,2.25),(1.25*K,3.75)]],out)


def backing(xml):
    # A scalar dead-zone elastic element inside the pad, no new routing or drive.
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    assert root.find('.//joint[@name="index_compression"]') is not None
    spring = ET.SubElement(root.find("tendon"),"fixed",name="index_backing",
                           stiffness=str(K),springlength=f"-1 {GAP}")
    ET.SubElement(spring,"joint",joint="index_compression",coef="1")
    return ET.tostring(root,encoding="unicode")


def pad_drive(model,data,radius,cap,base):
    # Only the last coordinate is the internal compression bumper. Keep
    # every pre-existing transmission and balance branch in the slack audit.
    j = model.tendon("index_backing").id
    a = model.tendon_adr[j]
    if (j!=model.ntendon-1 or model.tendon_num[j]!=1 or
            model.wrap_objid[a]!=model.joint("index_compression").id or
            model.wrap_prm[a]!=1 or model.tendon_stiffness[j]!=K):
        raise ValueError("unexpected backing routing")

    class BackedDrive(base):
        def tensions(self):
            return super().tensions()[:j]

    return BackedDrive(model,data,radius,cap)

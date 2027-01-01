"""M11 passive seat/preload experiment. SI unless marked. No plant feedback."""
import xml.etree.ElementTree as ET
from .reduced18_drive import KT,R,P

# Differential spring seat offset (rad), common preload per line (N), trim flag
CASES = dict(edge=(.042,4.46,True),stock=(0.,4.5,False),light=(0.,4.1,False),loose=(0.,3.7,False),
             raw=(.0672,4.5,False),small=(.042,4.5,True),seat=(.0672,4.5,True),
             lean=(.0672,4.1,True),over=(.126,4.5,True))
K = .04
ARM = .007


def trim(case):
    offset,_,enable = CASES[case]
    return K*offset*R/(KT*ARM) if enable else 0.


def mount(xml,case):
    if case=="stock":
        return xml
    root = ET.fromstring(xml)
    j = root.find(".//joint[@name='abd']")
    offset,preload,_ = CASES[case]
    if (float(j.get("stiffness"))!=K or float(j.get("springref","0"))!=0.
            or j.get("axis")!="-1 0 0" or float(j.get("damping"))!=.002):
        raise ValueError("unexpected abduction axis")
    j.set("springref",str(-offset))
    for suffix,sign in (("pull",1),("return",-1)):
        b = root.find(f"./tendon/fixed[@name='thumb_abduction_{suffix}']")
        route = {x.get("joint"):float(x.get("coef")) for x in b}
        if route!={"thumb_abduction":sign*R,"abd":-sign*ARM}:
            raise ValueError("unqualified M11 routing")
        k = float(b.get("stiffness"))
        if abs(float(b.get("springlength").split()[1])*k+4.5)>1e-8:
            raise ValueError("unexpected line tension")
        b.set("springlength",f"-1.5 {-preload/k}")
    return ET.tostring(root,encoding="unicode")


def energy(q,theta,omega,k,case):
    offset,preload,_ = CASES[case]
    delta = k*(R*theta-ARM*q)
    pull,ret = max(0.,preload+delta),max(0.,preload-delta)
    return [pull,ret,500*(pull**2+ret**2)/k,500*K*(q+offset)**2,
            500*P["inertia"]*omega**2,1000*ARM*(pull-ret),-1000*K*(q+offset)]


class Trace:
    """Offline only. Exact linear route at the start of each physics bin."""
    def __init__(self,drive,case):
        m = drive.m
        self.case = case
        self.k = float(m.tendon_stiffness[m.tendon("thumb_abduction_pull").id])
        self.j = m.joint("abd").qposadr[0]
        self.r,self.v = drive.q[10],drive.v[10]
        self.lo,self.hi,self.minimum,self.maximum = 10.,-10.,100.,0.
        self.rows = []

    def sample(self,i,d,loop):
        q,theta,w = map(float,(d.qpos[self.j],d.qpos[self.r],d.qvel[self.v]))
        data = energy(q,theta,w,self.k,self.case)
        self.lo,self.hi = min(self.lo,q),max(self.hi,q)
        self.minimum = min(self.minimum,*data[:2])
        self.maximum = max(self.maximum,*data[:2])
        ms = i*.5
        if 380<=ms<=740 or 3080<=ms<=3570 or i%40==0 or i==15099:
            self.rows.append([ms,q,theta,w,*data,float(d.ctrl[10]),float(loop.amps[10])])

    def report(self):
        return dict(case=self.case,seat_rad=CASES[self.case][0],preload_N=CASES[self.case][1],
                    trim_A=trim(self.case),k=self.k,q_range=[self.lo,self.hi],
                    min_N=self.minimum,max_N=self.maximum,trace=self.rows)

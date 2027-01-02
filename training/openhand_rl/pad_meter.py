"""Optional diagnostic. No reference to piano depth, contacts or force arrays."""
import xml.etree.ElementTree as ET
import numpy as np


def recessed(xml):
    # Non-musical bench only. Replace both cap sections before compilation.
    tree = ET.fromstring(xml)
    key = tree.find(".//body[@name='piano_key_74']")
    for j in range(2):
        g = key.find(f"geom[@name='piano_key_74_surface_{j}']")
        size = g.get("size").split()
        pos = g.get("pos").split()
        assert abs(float(size[2])-.005)<1.e-6
        size[2],pos[2] = ".001","-.012"
        g.set("size"," ".join(size))
        g.set("pos"," ".join(pos))
    return ET.tostring(tree,encoding="unicode")


class Meter:
    def __init__(self,m,seed):
        self.pad = m.body("index_cushion").id
        self.base = m.body_parentid[self.pad]
        self.neutral = m.body_pos[self.pad].copy()
        self.rng = np.random.default_rng(seed+310000)
        self.offset = self.rng.uniform(-.035,.035)
        self.gain = self.rng.uniform(.95,1.05)
        self.filtered = self.play = 0.
        self.rows = []
        self.metadata = dict(moving_g=float(m.body_mass[self.pad]*1000),
                             k=float(m.joint("index_compression").stiffness[0]))

    def sample(self,i,d,foc,request):
        if i%2 or not 6400<=i*.5<=7000:
            return
        # Relative Hall gap transducer on backing and slider. Position stays here.
        R = d.xmat[self.base].reshape(3,3)
        travel = (R[:,2]@(d.xpos[self.pad]-d.xpos[self.base])-self.neutral[2])*1000
        self.play = float(np.clip(self.play,travel-.012,travel+.012))
        self.filtered += (1-np.exp(-1/1.5))*(self.gain*self.play-self.filtered)
        mm = round((self.offset+self.filtered+self.rng.normal(0,.012))/.01)*.01
        iq = round(float(foc.tracked[:,0].mean()+self.rng.normal(0,.002)),3)
        t = i*.5
        self.rows.append([t,t+3,mm,round(foc.last_code*16384/(2*np.pi))%16384,iq,
                          float(request[0]),float(foc.last_stamp),foc.trip_us is None])

    def report(self):
        return dict(meta=self.metadata,rows=self.rows)

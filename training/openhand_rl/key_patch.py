"""D5 pre-performance optical characterization. No dynamic policy adaptation."""
import numpy as np
import mujoco as mj
from .candeur_reference import RailCamera,plane
from .reduced18_visual_policy import ramp


class PaintedFront:
    """Direct image adapter only. Two 6 mm dots on the actual moving key."""
    def __init__(self,m,provider,seed,*,corridor=False):
        self.corridor = corridor
        self.m,self.groups = m,provider.groups
        self.key = m.geom("piano_key_74_surface_0").id
        self.rail = RailCamera(m,provider,seed,True,2)
        self.cals = provider.cals
        self.rng = np.random.default_rng(seed+753)
        self.grid = (np.indices((25,25)).reshape(2,-1).T-12+.5)/2
        _,half,z = m.geom_size[self.key]
        self.local = np.array([[x,.006-half,z] for x in (-.005,.005)])

        if corridor:
            self.local = np.array([[.004,.010-half,z],[.005,.016-half,z]])

    def capture(self,d,ms):
        # Hidden transform or ray depths never leave the image generator.
        rot = d.geom_xmat[self.key].reshape(3,3)
        centers = d.geom_xpos[self.key]+self.local@rot.T
        normal = rot[:,2]
        marks = []
        for cam in self.cals:
            origin = np.array(cam.origin_m)
            for center in centers:
                uv = np.floor(cam.project(center)[0]*2)/2+self.grid
                rays = np.column_stack([uv,np.full(len(uv),cam.focal_px)])@cam.axes
                rays /= np.linalg.norm(rays,axis=1)[:,None]
                scale = ((center-origin)@normal)/(rays@normal)
                distance = np.linalg.norm(origin+scale[:,None]*rays-center,axis=1)
                mask = (scale>0)&(distance<(.002 if self.corridor else .003))
                pts = uv[mask]
                obs = None
                if (len(pts)>=12 and np.max(abs(pts-uv[312]))<5.8 and
                        np.all(abs(pts)<[159.,79.])):
                    ids = np.full(len(pts),-1,np.int32)
                    mj.mj_multiRay(self.m,d,origin,rays[mask].ravel(),self.groups,True,-1,
                                   ids,np.empty(len(ids)),None,len(ids),2.)
                    if self.corridor:
                        # Require a clear annulus outside the painted center.
                        pts = pts[distance[mask]<.00175]
                    if len(pts)>=12 and np.all(ids==self.key):
                        obs = (np.rint((pts.mean(0)*2+self.rng.normal(0,.08,2))*8)/16).tolist()
                marks.append(obs)
        return ms,marks,self.rail.capture(d,ms)[1]


def displacement(cals,stamp,receipt,dots,refs,corridor=False):
    """Only observed centroids and surveyed frame. Return mm or reject."""
    if (len(cals)!=3 or len(dots)!=6 or not 0<=receipt-stamp<=45 or
            not all(np.shape(p)==(2,) and np.isfinite(p).all() for p in dots)):
        return None
    datum = plane(cals,refs,True)
    if datum is None:
        return None
    coords = []
    for j in (0,1):
        views = list(zip(cals,dots[j::2]))
        rays = np.array([c.ray(p) for c,p in views])
        mat = np.eye(3)-rays[:,:,None]*rays[:,None,:]
        if np.linalg.cond(mat.sum(0))>150:
            return None
        point = np.linalg.solve(mat.sum(0),np.einsum("ijk,ik->j",mat,[c.origin_m for c,_ in views]))
        if max(np.linalg.norm(c.project(point)[0]-p) for c,p in views)>1:
            return None
        coords.append(point*1000)
    a,b = coords
    if corridor:
        if (max(abs(a[0]+19.5),abs(b[0]+18.5),abs(a[1]-10),abs(b[1]-16))>2
                or abs(a[2]-b[2])>1.5 or abs(b[1]-a[1]-6)>1.5):
            return None
    elif (abs(b[0]-a[0]-10)>1.5 or abs(a[2]-b[2])>1.5 or
            abs((a[0]+b[0])/2+23.5)>2 or max(abs(a[1]-6),abs(b[1]-6))>2):
        return None
    return float(datum[0]-(a[2]+b[2])/2)


class Ramp:
    """Separate commissioning run. Fit no constants and never enter score mode."""
    def __init__(self,cals,corridor=False):
        self.corridor = corridor
        self.cals = cals
        self.pending = []
        self.rows = []
        self.last = None
        self.trip = None
        self.amps = -.05

    def deliver(self,ms):
        while self.pending and self.pending[0][0]<=ms:
            due,(s,marks,refs),command = self.pending.pop(0)
            value = displacement(self.cals,s,ms,marks,refs,self.corridor)
            valid = (due==ms and (self.last is None or s==self.last+20)
                     and value is not None and -1.5<=value<=12.)
            self.rows.append([s,ms,command,value,valid,marks,refs])
            if not valid and self.trip is None:
                self.trip = ms
            self.last = s
        if 6500<=ms<=7800 and (self.last is None or ms-self.last>65) and self.trip is None:
            self.trip = ms

    def current(self,ms,authorized):
        if not authorized:
            return -.05
        target = -.05+.45*(ramp(ms,6630,400)-ramp(ms,7170,400))
        if self.trip is not None:
            target = -.05
        self.amps += float(np.clip(target-self.amps,-.002,.002))
        return self.amps

class Corridor(Ramp):
    """Slow probe only. Require preflight visibility history and guard annulus."""
    def __init__(self,cals):
        super().__init__(cals,True)
        self.monitor = []
        self.window = []

    def deliver(self,ms):
        before = len(self.rows)
        super().deliver(ms)
        if len(self.rows)>before and self.rows[-1][4]:
            self.window.append(self.rows[-1][0])
        if ms==6620 and (len(self.window)<10 or self.window[-1]<6560):
            self.trip = self.trip or ms

    def current(self,ms,authorized):
        if not authorized:
            return -.05
        target = -.05+.415*(ramp(ms,6630,390)-ramp(ms,7180,280))
        if self.trip is not None:
            target = -.05
        # Fast bounded unload, no instantaneous reversal.
        self.amps += float(np.clip(target-self.amps,-.005,.002))
        return self.amps

    def record(self,ms,request,amps):
        # 1 mA shunt resolution assumption for the local FOC estimate.
        if 6400<=ms<=7900:
            self.monitor.append([ms,float(request),round(float(amps),3)])

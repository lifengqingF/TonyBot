"""Optional cameras with residual mount error and a painted index link."""
from dataclasses import dataclass
import numpy as np
import mujoco as mj


@dataclass(frozen=True)
class Optics:
    offset_mm: float
    tilt_deg: float
    centroid_sigma: float
    gain: float
    rgb_sigma: float
    strip: tuple  # oblique view blocked columns, right endpoint excluded


PROFILES = {"minus":Optics(-.25,-.1,.15,.8,4.,(145,158)),
            "plus":Optics(.25,.1,.15,1.1,4.,(158,171))}


def outline(xy):
    """Major axis of the visible painted region modulo 180 degrees."""
    if len(xy)<8:
        return dict(status="missing",samples=len(xy))
    center = xy.mean(0)
    centered = xy-center
    values,basis = np.linalg.eigh(centered.T@centered)
    if values[-1]<3*values[0] or values[-1]<=0:
        return dict(status="ambiguous",samples=len(xy))
    x,y = basis[:,-1]
    return dict(status="visible",samples=len(xy),center_px=center.round(1).tolist(),
                extent_px=(np.ptp(xy,axis=0)+1).tolist(),
                axis_deg=round(float(np.degrees(np.arctan2(y,x))%180),1))


class OpticsBench:
    def __init__(self,m,cams,profile,seed):
        self.settings = PROFILES[profile]
        self.rng = np.random.default_rng(seed+931)
        self.m = m
        self.link = m.geom("index_bone0").id
        m.geom_rgba[self.link] = [1.,1.,.01,1.]
        for cam in cams:
            cam.lookat[0] += self.settings.offset_mm*.001
            cam.elevation += self.settings.tilt_deg
        self.samples = []

    def image(self,image,i):
        s = self.settings
        pixels = image*s.gain+self.rng.normal(0,s.rgb_sigma,image.shape)
        if i==2:
            pixels[:,slice(*s.strip)] = 0
        return np.clip(pixels,0,255).astype(np.uint8)

    def mask(self,pts,i):
        if i!=2:
            return pts
        lo,hi = self.settings.strip
        return pts[(pts[:,0]+159.5<lo)|(pts[:,0]+159.5>=hi)]

    def rendered(self,image):
        r,g,b = image[::2,::2].astype(np.int16).transpose(2,0,1)
        y,x = np.where((r>b+45)&(g>b+45)&(abs(r-g)<35))
        return outline(np.column_stack((2*x-159.5,2*y-79.5)))

    def direct(self,d,provider,i):
        c = provider.cals[i]
        uv,z = c.project(d.geom_xpos[self.link])
        radius = self.m.geom_rbound[self.link]
        bound = radius*(c.focal_px+np.linalg.norm(uv))/(z-radius)+1
        u,v = uv+[159.5,79.5]
        x,y = np.meshgrid(*(np.arange(max(0,2*np.floor((a-bound)/2)),min(w,a+bound),2)
                            for a,w in ((u,320),(v,160))))
        pts = self.mask(np.column_stack((x.ravel()-159.5,y.ravel()-79.5)),i)
        n = len(pts)
        if not n:
            return outline(pts)
        vectors = np.column_stack((pts,np.full(n,c.focal_px)))@provider.rotation[i]
        vectors /= np.linalg.norm(vectors,axis=1)[:,None]
        hits = np.full(n,-1,np.int32)
        mj.mj_multiRay(self.m,d,provider.origin[i],vectors.ravel(),provider.groups,True,-1,
                       hits,np.empty(n),None,n,2.)
        return outline(pts[hits==self.link])

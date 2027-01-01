"""Version 1. Knowledge shared by recognition and the motor policy. No physics imports."""
from dataclasses import dataclass
from itertools import combinations
import math
import numpy as np

LABELS = ("index","middle","ring","little","thumb")
VIEWS = ("front","upper","oblique")


@dataclass(frozen=True)
class Calibration:
    view: str
    width: int
    height: int
    focal_px: float
    origin_m: tuple
    axes: tuple  # rows: camera right, down, forward in surveyed world coordinates

    def project(self,xyz):
        local = (np.asarray(xyz)-self.origin_m)@np.asarray(self.axes).T
        return self.focal_px*local[..., :2]/local[..., 2:3],local[..., 2]

    def ray(self,uv):
        d = np.array((*uv,self.focal_px))@np.asarray(self.axes)
        return d/np.linalg.norm(d)


@dataclass(frozen=True)
class Feature:
    label: str
    status: str
    center_px: tuple|None = None
    extent_px: tuple|None = None
    area_px: int = 0
    axis_deg: float|None = None
    confidence: float = 0.
    occlusion: str = "unknown"


@dataclass(frozen=True)
class View:
    name: str
    capture_ms: int
    features: tuple


@dataclass(frozen=True)
class Packet:
    receipt_ms: int
    views: tuple
    schema: str = "tonybot.fingertips.v1"


def feature(label,xy,rng,noise=.05,quantum=.125):
    """Visible silhouette only. Completeness is an image heuristic, not ground truth."""
    n = len(xy)
    if n<12:
        return Feature(label,"missing",area_px=n)
    extent = np.ptp(xy,axis=0)+1
    if extent.max()>18:
        return Feature(label,"ambiguous",area_px=n)
    center = xy.mean(axis=0)
    z = xy-center
    xx,yy = (z*z).mean(axis=0)
    cross = z[:,0]@z[:,1]/n
    eccentric = math.hypot(xx-yy,2*cross)/max(xx+yy,1e-9)
    axis = round(math.degrees(.5*math.atan2(2*cross,xx-yy)),1) if eccentric>.25 else None
    fill = n/float(np.prod(extent))
    partial = fill<.58 or eccentric>.4 or n<40
    confidence = round(min(1.,n/40)*min(1.,fill/.65),3)
    measured = np.rint((center+rng.normal(0,noise,2))/quantum)*quantum
    return Feature(label,"visible",tuple(map(float,measured)),tuple(map(int,extent)),
                   n,axis,confidence,"partial" if partial else "likely_clear")


def validate(packet,last):
    try:
        return _validate(packet,last)
    except (AttributeError,TypeError,ValueError,OverflowError):
        return "invalid"


def _validate(packet,last):
    if not isinstance(packet,Packet) or type(packet.views)!=tuple:
        return "invalid"
    if any(type(t)!=int or t<0 for t in (packet.receipt_ms,*(v.capture_ms for v in packet.views))):
        return "invalid"
    if packet.schema!="tonybot.fingertips.v1" or tuple(v.name for v in packet.views)!=VIEWS:
        return "views"
    ts = packet.views[0].capture_ms
    if any(v.capture_ms!=ts for v in packet.views):
        return "mixed"
    if last is not None and ts<=last:
        return "order"
    if not 0<=packet.receipt_ms-ts<=45:
        return "age"
    for view in packet.views:
        if tuple(f.label for f in view.features)!=LABELS:
            return "identity"
        seen = []
        for f in view.features:
            if not isinstance(f,Feature) or type(f.area_px)!=int or not 0<=f.area_px<=320*160:
                return "invalid"
            if type(f.confidence) not in (float,int) or not math.isfinite(f.confidence):
                return "invalid"
            if f.status in ("missing","ambiguous"):
                if any(x is not None for x in (f.center_px,f.extent_px,f.axis_deg)) or f.confidence!=0:
                    return "invalid"
                continue
            if f.status!="visible" or f.center_px is None or f.extent_px is None:
                return "invalid"
            if (type(f.extent_px)!=tuple or len(f.extent_px)!=2 or
                    any(type(w)!=int for w in f.extent_px) or
                    type(f.center_px)!=tuple or any(type(x) not in (int,float) for x in f.center_px) or
                    (f.axis_deg is not None and (type(f.axis_deg) not in (float,int) or not -90<=f.axis_deg<=90))):
                return "invalid"
            u,v = f.center_px
            if not (abs(u)<160 and abs(v)<80 and f.area_px>=12 and
                    0<f.confidence<=1 and all(0<w<=18 for w in f.extent_px)):
                return "invalid"
            if any((u-x)**2+(v-y)**2<81 for x,y in seen):
                return "overlap"
            seen.append((u,v))
    return None


def triangulate(packet,calibrations):
    """Only estimate from synchronized visible centroids and nonparallel rays."""
    if validate(packet,None) or tuple(c.view for c in calibrations)!=VIEWS:
        return {}
    result = {}
    for i,name in enumerate(LABELS):
        seen = [(c,v.features[i].center_px) for c,v in zip(calibrations,packet.views)
                if v.features[i].status=="visible" and v.features[i].confidence>=.25]
        if len(seen)<2:
            continue
        axes = np.array([c.ray(uv) for c,uv in seen])
        if max(1-abs(x@y) for x,y in combinations(axes,2))<.015:
            continue
        planes = np.eye(3)-axes[:,:,None]*axes[:,None,:]
        origins = np.array([c.origin_m for c,_ in seen])
        point = np.linalg.solve(planes.sum(0),np.einsum("ijk,ik->j",planes,origins))
        if all(depth>0 and np.linalg.norm(uv-est)<=5. for c,uv in seen
               for est,depth in [c.project(point)]):
            result[name] = tuple(map(float,point))
    return result

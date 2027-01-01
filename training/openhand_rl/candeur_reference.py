"""Opt-in surveyed, fixed reference. Only pixel observations cross the adapter."""
from dataclasses import dataclass
import numpy as np

# White-key columns relative to E5. Flat 8 mm paint dots on the case,
# 5 mm below the surveyed rest plane, never attached to moving keys.
MARKS = np.array([[-94,-15,35],[70.5,-15,35],[117.5,-15,35]])*.001


# Two rectangular targets on a 30 mm deep rail. Nominal survey coordinates.
FRAME = np.array([(x,y,35) for x in (-115,-92,84,111) for y in (-14,-28)])*.001


class RailCamera:
    """Direct provider only. Precompute pixel footprints on the static plane."""
    def __init__(self,m,provider,seed,frame=False,scale=1,mirror=False):
        self.m = m
        self.geom = m.geom("front_rail").id
        self.groups = provider.groups
        self.rng = np.random.default_rng(seed+540)
        self.rois = []
        self.frame = frame
        if scale not in (1,2):
            raise ValueError("unsupported optical sampling")
        self.scale = scale
        targets = FRAME if frame else MARKS
        # Fixed paint registration error independent of the image noise.
        offsets = np.random.default_rng(seed+905).uniform(-.00008,.00008,(len(targets),3))
        offsets[:,2] = 0
        for c in provider.cals:
            origin = np.array(c.origin_m)
            xy = (np.indices((160*scale,320*scale))[::-1].reshape(2,-1).T+.5)/scale-[160,80]
            rays = np.column_stack((xy,np.full(len(xy),c.focal_px)))@np.array(c.axes)
            rays /= np.linalg.norm(rays,axis=1)[:,None]
            hits = origin+rays*((.035-origin[2])/rays[:,2:3])
            for j,target in enumerate(targets):
                centre = target+offsets[j] if frame else target
                if mirror:
                    centre = centre*[-1,1,1]
                visible = np.linalg.norm(hits-centre,axis=1)<(.0055 if frame else .004)
                uv = xy[visible]
                if len(uv)<24*scale**2 or np.any(abs(uv)>=[159,79]):
                    self.rois.append(None)
                else:
                    self.rois.append((origin,uv,rays[visible].ravel()))

    def capture(self,d,stamp):
        import mujoco as mj
        observed = []
        for roi in self.rois:
            center = None
            if roi is not None:
                origin,uv,rays = roi
                hits = np.full(len(uv),-1,np.int32)
                mj.mj_multiRay(self.m,d,origin,rays,self.groups,True,-1,hits,
                               np.empty(len(uv)),None,len(uv),2.)
                # Reject partial dots rather than estimating an occluded centre.
                if np.all(hits==self.geom):
                    # Report in existing calibrated 320x160 units. Native centroid
                    # uncertainty and 1/8 pixel quantization precede rescaling.
                    center = (np.rint((uv.mean(0)*self.scale+self.rng.normal(0,.08,2))*8)/(8*self.scale)).tolist()
            observed.append(center)
        return stamp,observed


def plane(cals,marks,frame=False):
    """Estimate rest plane from two distinct known marks in >=2 views each."""
    estimates = []
    residuals = []
    targets = FRAME if frame else MARKS
    n = len(targets)
    measured = []
    surveyed = []
    if len(marks)!=3*n or len(cals)!=3:
        return None
    for j,target in enumerate(targets):
        views = [(cal,marks[n*k+j]) for k,cal in enumerate(cals) if marks[n*k+j] is not None]
        if len(views)<2:
            continue
        if any(np.shape(uv)!=(2,) or not np.isfinite(uv).all() or
               np.linalg.norm(cal.project(target)[0]-uv)>1.5 for cal,uv in views):
            return None
        rays = np.array([cal.ray(uv) for cal,uv in views])
        A = np.eye(3)-rays[:,:,None]*rays[:,None,:]
        if np.linalg.cond(A.sum(0))>150:
            return None
        point = np.linalg.solve(A.sum(0),np.einsum("ijk,ik->j",A,[c.origin_m for c,_ in views]))
        if np.linalg.norm(point-target)>.002:
            return None
        residuals.extend(np.linalg.norm(cal.project(point)[0]-uv) for cal,uv in views)
        estimates.append(point[2]*1000+5.)
        measured.append(point)
        surveyed.append(target)
    if len(estimates)<2 or np.ptp(estimates)>1.5 or max(residuals)>1.:
        return None
    if frame:
        # No outlier selection. Every measurable dot must agree with the frame.
        x = np.array(surveyed)
        if (sum(x[:,0]<0)<2 or sum(x[:,0]>0)<2 or np.ptp(x[:,1])<.012):
            return None
        def distances(points):
            return np.linalg.norm(points[:,None,:]-points[None,:,:],axis=2)
        if np.max(abs(distances(x)-distances(np.array(measured))))>.0015:
            return None
    return float(np.median(estimates)),float(max(residuals)),float(np.ptp(estimates))


@dataclass(frozen=True)
class Fit:
    height: float
    velocity: float
    error: float
    age: int
    predicted: float
    trim: float


def fit(rows,nominal):
    """mm, ms. Compare at the common command deadline, 45 ms after capture."""
    if len(rows)!=3:
        return None
    stamps,receipts,h,errors = np.asarray(rows,dtype=float).T
    age = receipts-stamps
    if (not np.isfinite(rows).all() or np.any(np.diff(stamps)!=20)
            or np.any(np.diff(receipts)<=0) or min(age)<0 or max(age)>45):
        return None
    velocity = (h[2]-h[0])/40
    filtered = float(h.mean()+20*velocity)
    innovation = abs(h[1]-.5*(h[0]+h[2]))
    error = float(.65+max(errors)+innovation+.006*age[-1])
    if abs(velocity)>.30 or error>4.0:
        return None
    at_receipt = filtered+velocity*age[-1]
    predicted = float(at_receipt+(45-age[-1])*velocity)
    trim = float(np.clip((predicted-nominal)/(4+2*error),-1,1))
    return Fit(filtered,float(velocity),error,int(age[-1]),predicted,trim)


class Approach:
    def __init__(self,task,frame=False,scale=1):
        self.scale = scale
        self.frame = frame
        self.goals = {}
        self.rows = {}
        self.estimates = {}
        self.deadlines = {}
        self.frames = {}
        for i,c in enumerate(task):
            if (c.name=="index" and (c.hold==.9 or len(task)==2)) or (i==10 and c.name=="little"):
                goal = round(c.on*1000)
                self.deadlines[i] = goal-45
                for t in (-130,-110,-90):
                    self.goals[goal+t] = (i,c.name,5. if len(task)==2 else 32. if i==10 else 29.)

    def observe(self,p,points,cals,sidecar):
        stamp = p.views[0].capture_ms
        if stamp not in self.goals:
            return True
        if not sidecar or sidecar[0]!=stamp:
            return False
        i,name,nominal = self.goals[stamp]
        obs = plane(cals,sidecar[1],self.frame)
        self.frames[stamp] = sidecar[1]
        if obs is None or name not in points:
            return False
        z,px,spread = obs
        residuals = []
        for v,c in zip(p.views,cals):
            f = next(f for f in v.features if f.label==name)
            if f.status=="visible" and f.confidence>=.5:
                residuals.append(np.linalg.norm(c.project(points[name])[0]-f.center_px))
        if len(residuals)<2 or max(residuals)>2.5:
            return False
        row = [stamp,p.receipt_ms,1000*points[name][2]-z,float(spread*.5+px+max(residuals))]
        series = self.rows.setdefault(i,[])
        series.append(row)
        if stamp==self.deadlines[i]-45:
            result = fit(series,nominal)
            if result is None:
                return False
            self.estimates[i] = vars(result)
        return True

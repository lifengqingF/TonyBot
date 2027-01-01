"""Three calibrated pinhole views. Model access is confined to the simulation adapter."""
import numpy as np
import mujoco as mj
from .semantic_views import LABELS,VIEWS,Calibration,View,feature
from .reduced18_full import camera


def cameras(m):
    cams = []
    for azimuth,elevation in ((90,-48),(90,-63),(135,-58)):
        cam = camera(m)
        cam.azimuth,cam.elevation = azimuth,elevation
        cams.append(cam)
    return cams


def calibration(m,d,cams,opt):
    # Freeze the optical installation once. No moving object enters calibration.
    scene = mj.MjvScene(m,maxgeom=1000)
    output = []
    for name,cam in zip(VIEWS,cams):
        mj.mjv_updateScene(m,d,opt,None,cam,mj.mjtCatBit.mjCAT_ALL,scene)
        view = mj.mjv_averageCamera(*scene.camera)
        axes = np.array([np.cross(view.forward,view.up),-view.up,view.forward],dtype=float)
        axes /= np.linalg.norm(axes,axis=1)[:,None]
        focal = 160*view.frustum_near/(view.frustum_top-view.frustum_bottom)
        output.append(Calibration(name,320,160,float(focal),tuple(map(float,view.pos)),
                      tuple(tuple(map(float,x)) for x in axes)))
    return tuple(output)


class Recognition:
    def __init__(self,seed,noise=.05,quantum=.125):
        self.rng = np.random.default_rng(seed)
        self.noise,self.quantum = noise,quantum

    def describe(self,name,stamp,clouds):
        return View(name,stamp,tuple(feature(label,xy,self.rng,self.noise,self.quantum)
                                    for label,xy in zip(LABELS,clouds,strict=True)))


def pigments(rgb):
    r,g,b = np.moveaxis(rgb.astype(np.int16),-1,0)
    return ((g>60)&(g>r+45)&(g>b+45), (r>60)&(r>g+45)&(r>b+45)&(abs(g-b)<30),
            (b>60)&(b>g+45)&(b>r+45), (r>g+45)&(b>g+45)&(abs(r-b)<40),
            (g>r+45)&(b>r+45)&(abs(g-b)<40))


class RGB(Recognition):
    def capture(self,images,stamp):
        def clouds(image):
            if image.shape!=(160,320,3) or image.dtype!=np.uint8:
                raise ValueError("RGB8 320x160 expected")
            for mask in pigments(image):
                y,x = np.nonzero(mask)
                yield np.column_stack((x-159.5,y-79.5))
        return tuple(self.describe(name,stamp,clouds(image))
                     for name,image in zip(VIEWS,images,strict=True))


class Direct(Recognition):
    """Sample first-hit silhouettes only in candidate marker regions. No framebuffer."""
    def __init__(self,m,calibrations,seed,*,groups=None,optics=None,**options):
        super().__init__(seed,**options)
        self.optics = optics
        self.groups = (mj.MjvOption().geomgroup if groups is None else groups).copy()
        self.m = m
        self.cals = calibrations
        masks = pigments(np.rint(255*m.geom_rgba[:,:3]))
        # Known paint codes provide labels, not the plant's joint or geom names.
        self.ids = [np.flatnonzero(mask & (m.geom_type==mj.mjtGeom.mjGEOM_SPHERE))
                    for mask in masks]
        if any(len(ids)!=1 for ids in self.ids):
            raise ValueError("expected one spherical pad of each pigment")
        self.ids = np.concatenate(self.ids)
        self.radii = m.geom_size[self.ids,0]
        self.grid = np.indices((25,25)).reshape(2,-1).T-12
        self.origin = [np.array(c.origin_m) for c in calibrations]
        self.rotation = [np.array(c.axes) for c in calibrations]

    def clouds(self,d,i,c):
        uv,z = c.project(d.geom_xpos[self.ids])
        # Rays pass through integer pixel centers in an odd-sized ROI per marker.
        xy = np.floor(uv)[:,None,:]+self.grid[None,:,:]+.5
        radius = c.focal_px*self.radii/np.maximum(.001,z-self.radii)
        bound = radius*np.sqrt(1+(uv**2).sum(1)/c.focal_px**2)+1.
        if np.any((bound>12)&(z>0)):
            raise ValueError("outside calibrated marker size envelope")
        select = ((np.square(xy-uv[:,None,:]).sum(2)<=bound[:,None]**2)&
                  (abs(xy[:,:,0])<160)&(abs(xy[:,:,1])<80)&(z[:,None]>0))
        which = np.nonzero(select)[0]
        pts = xy[select]
        n = len(pts)
        hits = np.full(n,-1,np.int32)
        if n:
            vectors = np.column_stack((pts,np.full(n,c.focal_px)))@self.rotation[i]
            vectors /= np.linalg.norm(vectors,axis=1)[:,None]
            mj.mj_multiRay(self.m,d,self.origin[i],vectors.ravel(),self.groups,True,-1,
                           hits,np.empty(n),None,n,2.)
        regions = [pts[(which==k)&(hits==idx)] for k,idx in enumerate(self.ids)]
        return [self.optics.mask(p,i) for p in regions] if self.optics else regions

    def capture(self,d,stamp):
        return tuple(self.describe(c.view,stamp,self.clouds(d,i,c))
                     for i,c in enumerate(self.cals))

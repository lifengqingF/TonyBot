"""Offline dynamic occlusion survey. No samples go to the controller."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
import mujoco as mj
from .descent_screen import run
from .semantic_trial import Pipeline


def targets(fine=False):
    if fine=="both":
        return targets()+targets(True)
    if fine:
        return [(x,y,0) for y in (6,8,10,12,14,16,18) for x in (0,1,2,3,4,5,6)]
    return [(x,y,0) for y in (4,10,16,23,32,46) for x in (-8,-3,3,8)]+[
        (x,0,-5) for x in (-8,-3,3,8)]


def beams():
    return [((x,-90,235),(u,5,40)) for x in (-160,-24,115) for u in (-30,-23.5,-17)]


def cast(m,d,origin,rays,groups):
    origin = np.array(origin,dtype=float)
    rays = np.asarray(rays,dtype=float).reshape(-1,3)
    rays = rays/np.linalg.norm(rays,axis=1)[:,None]
    ids = np.full(len(rays),-1,np.int32)
    distances = np.empty(len(rays))
    if len(ids):
        mj.mj_multiRay(m,d,origin,rays.ravel(),groups,True,-1,ids,distances,None,len(ids),2.)
    return ids,distances


def beam_hits(m,d,groups,source,target):
    # Five rays sample the footprint at the rest plane.
    origin = np.array(source)*.001
    rays = np.array(target)*.001-origin+np.array([[0,0,0],[.5,0,0],[-.5,0,0],[0,.5,0],[0,-.5,0]])*.001
    return cast(m,d,origin,rays,groups)


class Survey:
    def __init__(self,pipe,fine=False):
        self.marks = targets(fine)
        self.cals = pipe.cal
        self.m = m = pipe.provider.m
        self.groups = pipe.provider.groups
        self.key = m.geom("piano_key_74_surface_0").id
        half = m.geom_size[self.key]
        self.local = np.array(self.marks)*.001+[0,-half[1],half[2]]
        self.grid = (np.indices((17,17)).reshape(2,-1).T-8+.5)/2
        self.rows = []
        self.block = Counter()

    def sample(self,d,ms):
        rot = d.geom_xmat[self.key].reshape(3,3)
        centers = d.geom_xpos[self.key]+self.local@rot.T
        normals = np.tile(rot[:,2],(len(centers),1))
        normals[np.array(self.marks)[:,1]==0] = -rot[:,1]
        counts = []
        for c in self.cals:
            origin = np.array(c.origin_m)
            uv = np.floor(c.project(centers)[0]*2)[:,None,:]/2+self.grid
            rays = np.concatenate([uv,np.full((*uv.shape[:2],1),c.focal_px)],axis=2)@c.axes
            cosine = (rays*normals[:,None,:]).sum(2)
            scale = ((centers-origin)*normals).sum(1)[:,None]/np.minimum(cosine,-1e-10)
            delta = origin+scale[:,:,None]*rays-centers[:,None,:]
            mask = (scale>0)&(np.linalg.norm(delta,axis=2)<.002)
            which,j = np.nonzero(mask)
            ids,_ = cast(self.m,d,origin,rays[mask],self.groups)
            area = np.bincount(which,minlength=len(centers))
            bad = (ids!=self.key)|(np.abs(uv[mask])>=[159,79]).any(1)|(abs(self.grid[j])>=3.75).any(1)
            area[which[bad]] *= -1
            counts.append(area.tolist())
            self.block.update(ids[ids!=self.key].tolist())
        clear = []
        for source,target in beams():
            ids,_ = beam_hits(self.m,d,self.groups,source,target)
            clear.append(int(np.all(ids==self.key)))
        self.rows.append([ms,counts,clear])

    def report(self):
        counts = np.array([r[1] for r in self.rows])
        visible = (counts>=12).all(1)
        return dict(marks=self.marks,radius_mm=2,min_pixels=12,frames=self.rows,
                    clear_frames=visible.sum(0).tolist(),per_view=(counts>=12).sum(0).tolist(),
                    beam_layout=beams(),beam_clear=np.sum([r[2] for r in self.rows],0).tolist(),
                    blocks=[(self.m.geom(i).name if i>=0 else "miss",n) for i,n in self.block.most_common()],
                    optics=[(c.origin_m,c.focal_px,float(np.degrees(2*np.arctan(160/c.focal_px))),
                             float(np.linalg.norm(np.array(c.origin_m)-[-.0235,.005,.040]))) for c in self.cals])


def audit(out,seed,fine=False):
    out.mkdir(parents=True)
    isolated = fine=="both"
    original = Pipeline.capture
    surveys = []
    def capture(pipe,renderer,d,opt,stamp):
        if 6200<=stamp<=8000:
            if not surveys:
                surveys.append(Survey(pipe,fine))
            surveys[0].sample(d,stamp)
        return original(pipe,renderer,d,opt,stamp)
    Pipeline.capture = capture
    try:
        key,*_ = run((out,"softD" if isolated else "digit48",seed,"reference","20",0,None,"index13" if isolated else "hold13"))
    finally:
        Pipeline.capture = original
    ref = "clock-factor" if seed==20315300 else "clock-new"
    def read(path):
        row = json.loads((path/(key+".json")).read_text())["rows"][0]
        for field in ("elapsed_s","provider_s"):
            row["config"]["semantic"].pop(field)
        return row
    if not isolated:
        assert read(out)==read(Path("artifacts/reduced18",ref))
    with (out/"coverage.audit").open("x") as f:
        json.dump(surveys[0].report(),f,allow_nan=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("seed",type=int,choices=[20315300,20315400])
    parser.add_argument('--fine',action='store_true')
    parser.add_argument("--isolated",action="store_true")
    args = parser.parse_args()
    audit(args.out,args.seed,"both" if args.isolated else args.fine)

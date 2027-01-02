"""Run identical 900 ms tasks with model-derived or RGB semantic observations."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
from pathlib import Path
from time import perf_counter
from .reduced18_nine_screen import FIXTURES
from .semantic_views import Packet,Feature
from .semantic_provider import calibration,cameras,RGB,Direct


class Pipeline:
    def __init__(self,m,d,opt,kind,seed,optical=None,*,centered=False,patch_mount=False):
        self.cams = cameras(m)
        if centered:
            for cam in self.cams:
                cam.lookat[0] = 0.0
        if patch_mount:
            # Separate calibration-only installation. Do not alter the lead
            # camera or change extrinsics while acquiring measurements.
            self.cams[1].azimuth,self.cams[1].elevation = 245,-65
            self.cams[2].azimuth,self.cams[2].elevation = {"pair":(230,-54),"high":(253,-71),"side":(340,-55)}.get(patch_mount,(300,-63))
        self.cal = calibration(m,d,self.cams,opt)
        self.kind = kind
        self.optics = None
        actual = self.cal
        self.sigma = .05
        if optical:
            from .semantic_optics import OpticsBench
            self.optics = OpticsBench(m,self.cams,optical,seed)
            self.sigma = self.optics.settings.centroid_sigma
            actual = calibration(m,d,self.cams,opt)
        self.provider = (Direct(m,actual,seed,groups=opt.geomgroup,optics=self.optics,noise=self.sigma)
                         if kind=="direct" else RGB(seed,noise=self.sigma))
        self.samples = []
        self.cost = 0.
        self.start = perf_counter()

    def capture(self,renderer,d,opt,stamp):
        start = perf_counter()
        if self.kind=="direct":
            views = self.provider.capture(d,stamp)
            if hasattr(self,"rail") and stamp in self.receiver.reference.goals:
                self.marks[stamp] = self.rail.capture(d,stamp)
        else:
            images = []
            for cam in self.cams:
                renderer.update_scene(d,camera=cam,scene_option=opt)
                images.append(renderer.render())
            if self.optics:
                images = [self.optics.image(im,i) for i,im in enumerate(images)]
            views = self.provider.capture(images,stamp)
        if self.optics:
            link = ([self.optics.direct(d,self.provider,i) for i in range(3)]
                    if self.kind=="direct" else [self.optics.rendered(im) for im in images])
            self.optics.samples.append([stamp,link])
        self.cost += perf_counter()-start
        return views

    def deliver(self,ctrl,ms,views,fault):
        if fault=="mixed":
            views = (*views[:2],replace(views[2],capture_ms=views[2].capture_ms-1))
        if fault=="missing":
            views = tuple(replace(v,features=(*v.features[:-1],Feature("thumb","missing"))) for v in views)
        if fault=="ambiguous":
            views = tuple(replace(v,features=(*v.features[:-1],Feature("thumb","ambiguous"))) for v in views)
        if fault in ("index","middle","ring","little","thumb"):
            views = tuple(replace(v,features=tuple(Feature(f.label,"missing") if f.label==fault else f
                                                    for f in v.features)) for v in views)
        packet = Packet(ms,views)
        if hasattr(self,"rail"):
            self.receiver.sidecar = self.marks.pop(views[0].capture_ms,None)
        points = ctrl.observe_packet(packet)
        self.samples.append((packet,points))

    def finish(self):
        return dict(kind=self.kind,calibration=[asdict(c) for c in self.cal],
                    optics=asdict(self.optics.settings) if self.optics else None,
                    index_link_v1=self.optics.samples if self.optics else [],
                    quantum_px=.125,noise_sigma_px=self.sigma,provider_s=self.cost,
                    elapsed_s=perf_counter()-self.start,
                    samples=[[asdict(p),xyz] for p,xyz in self.samples])


if __name__=="__main__":
    from .reduced18_margin import run
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    parser.add_argument("--mode",choices=["scale","cross"],default="scale")
    parser.add_argument("--providers",nargs="+",choices=["direct","rgb"],default=["direct","rgb"])
    parser.add_argument("--cases",nargs="+",choices=list(FIXTURES),default=["reference"])
    parser.add_argument("--delays",nargs="+",choices=["20","40","jitter","startup","early","press","hold","release",
                                                   "mixed","missing","ambiguous"],default=["20"])
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--optics",choices=["minus","plus"])
    parser.add_argument("--beat",type=int,choices=[800,900],default=900)
    args = parser.parse_args()
    jobs = []
    args.directory.mkdir(exist_ok=False,parents=True)
    for kind in args.providers:
        for case in args.cases:
            for test in args.delays:
                fault = test if test in ("mixed","missing","ambiguous") else None
                folder = args.directory/kind/case/test
                folder.mkdir(parents=True)
                for i in range(args.count):
                    jobs.append((folder/f"{i:02}.json",args.seed+i,args.mode,args.beat,42,.675,
                                 fault,None,"screen",FIXTURES[case],"40" if fault else test,
                                 True,None,True,True,kind,args.optics))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)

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
    def __init__(self,m,d,opt,kind,seed):
        self.cams = cameras(m)
        self.cal = calibration(m,d,self.cams,opt)
        self.kind = kind
        self.provider = Direct(m,self.cal,seed,groups=opt.geomgroup) if kind=="direct" else RGB(seed)
        self.samples = []
        self.cost = 0.
        self.start = perf_counter()

    def capture(self,renderer,d,opt,stamp):
        start = perf_counter()
        if self.kind=="direct":
            views = self.provider.capture(d,stamp)
        else:
            images = []
            for cam in self.cams:
                renderer.update_scene(d,camera=cam,scene_option=opt)
                images.append(renderer.render())
            views = self.provider.capture(images,stamp)
        self.cost += perf_counter()-start
        return views

    def deliver(self,ctrl,ms,views,fault):
        if fault=="mixed":
            views = (*views[:2],replace(views[2],capture_ms=views[2].capture_ms-1))
        if fault=="missing":
            views = tuple(replace(v,features=(*v.features[:-1],Feature("thumb","missing"))) for v in views)
        if fault=="ambiguous":
            views = tuple(replace(v,features=(*v.features[:-1],Feature("thumb","ambiguous"))) for v in views)
        packet = Packet(ms,views)
        points = ctrl.observe_packet(packet)
        self.samples.append((packet,points))

    def finish(self):
        return dict(kind=self.kind,calibration=[asdict(c) for c in self.cal],
                    quantum_px=.125,noise_sigma_px=.05,provider_s=self.cost,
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
                    jobs.append((folder/f"{i:02}.json",args.seed+i,args.mode,900,42,.675,
                                 fault,None,"screen",FIXTURES[case],"40" if fault else test,
                                 True,None,True,True,kind))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0],result,flush=True)

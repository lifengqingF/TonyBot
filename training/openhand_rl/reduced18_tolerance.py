"""Fixed mechanical errors. No profile information reaches the controller."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET
from .reduced18_sector_balance import ARM,passive


@dataclass(frozen=True)
class Fixture:
    friction_N: float = 0.
    damping_Ns_m: float = 0.
    bias: float = 1.
    rate: float = 1.
    radius: float = 1.
    yaw: float = 1.

    def mount(self,xml):
        root = ET.fromstring(passive(xml))
        for name in ARM:
            j = root.find(f".//joint[@name='{name}']")
            j.set("springref",str(self.bias*float(j.get("springref"))))
        for t in root.findall("./tendon/fixed"):
            name = t.get("name")
            if name.startswith("passive_"):
                t.set("frictionloss",str(self.friction_N))
                t.set("damping",str(self.damping_Ns_m))
                t.set("stiffness",str(self.rate*float(t.get("stiffness"))))
                # Keep installed extension fixed so preload changes with rate.
                for j in t:
                    j.set("coef",str(self.radius*float(j.get("coef"))))
            if name.startswith("shoulder_yaw_"):
                j = t.find("joint[@joint='yaw']")
                j.set("coef",str(self.yaw*float(j.get("coef"))))
        return ET.tostring(root,encoding="unicode")


CASES = dict(reference=Fixture(), light=Fixture(.01,.05), heavy=Fixture(.03,.10),
             low=Fixture(.03,.10,.99,.90,.95), high=Fixture(.03,.10,1.01,1.10,1.05),
             mixed1=Fixture(.01,.05,.99,1.10,.95), mixed2=Fixture(.01,.05,1.01,.90,1.05),
             biasLo=Fixture(bias=.99), biasHi=Fixture(bias=1.01),
             rateLo=Fixture(rate=.90), rateHi=Fixture(rate=1.10),
             radiusLo=Fixture(radius=.95), radiusHi=Fixture(radius=1.05),
             yawLo=Fixture(yaw=.95), yawHi=Fixture(yaw=1.05))


EXTRA = dict(stackLo=Fixture(.03,.10,.99,.90,.95,.95),
             stackHi=Fixture(.03,.10,1.01,1.10,1.05,1.05))

if __name__=="__main__":
    import argparse
    from concurrent.futures import ProcessPoolExecutor
    from pathlib import Path
    from .reduced18_margin import run
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=4)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--cases",nargs="+",choices=list(CASES)+list(EXTRA),default=list(CASES))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--spread",action="store_true")
    group.add_argument("--approach",action="store_true")
    group.add_argument("--capture",action="store_true")
    parser.add_argument("--delay",type=int,choices=(20,40),default=20)
    args = parser.parse_args()
    if args.count<1 or len(set(args.cases))!=len(args.cases):
        parser.error("positive count and distinct cases required")
    jobs = []
    for case in args.cases:
        folder = args.directory/case
        folder.mkdir(exist_ok=False,parents=True)
        for i in range(args.count):
            jobs.append((folder/f"{i:02}-scale.json",args.seed+i,"scale",1000,42,.675,
                         None,None,"approach" if args.approach else "capture" if args.capture else "spread" if args.spread else "clearance",(CASES|EXTRA)[case],args.delay))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for job,result in zip(jobs,pool.map(run,jobs)):
            print(job[0].parent.name,result,flush=True)

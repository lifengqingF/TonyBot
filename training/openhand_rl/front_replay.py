"""In-process single-use replay audit. Never used by a live controller."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import mujoco as mj
import numpy as np
from .descent_screen import run


def state(m,d):
    mask = mj.mjtState.mjSTATE_INTEGRATION
    vector = np.empty(mj.mj_stateSize(m,mask))
    mj.mj_getState(m,d,vector,mask)
    return vector


def physical(row):
    row = json.loads(json.dumps(row,allow_nan=False))
    for key in ("elapsed_s","provider_s"):
        row["config"]["semantic"].pop(key)
    return row


class Checkpoint:
    step = 10201  # 5100.5 ms, request held between command ticks

    def __init__(self):
        self.restoring = False
        self.hashes = []
        self.rows = []
        self.first = None

    def capture(self,m,graph):
        p,d,drive,foc,ctrl,pipe,queue = graph[:7]
        self.model = m
        self.vector = state(m,d)
        # Keep cached pre-step geometry/contact and warmstart. A fresh
        # mj_forward here would change the sensor time and solver history.
        clone = copy.copy(d)
        self.graph = copy.deepcopy(graph,{id(m):m,id(d):clone})
        assert self.graph[0].data is self.graph[2].d is clone
        assert self.graph[3].rng is not foc.rng
        self.meta = dict(mujoco=mj.__version__,mask=int(mj.mjtState.mjSTATE_INTEGRATION),
                         warmstart=d.qacc_warmstart.size,history=getattr(d,"history",np.empty(0)).size,
                         due_ms=[v[0] for v in queue],phase=self.step%2,
                         vector_size=self.vector.size,step=self.step,
                         vector_sha256=hashlib.sha256(self.vector).hexdigest())

    def restore(self,m,xml):
        graph = self.graph
        p,d,drive,foc,ctrl,pipe = graph[:6]
        if p.xml!=xml or m.nu!=18 or self.first is not None:
            raise ValueError("different installation or reused checkpoint")
        self.first = self.hashes
        self.hashes = []
        mj.mj_setState(self.model,d,self.vector,mj.mjtState.mjSTATE_INTEGRATION)
        assert np.array_equal(state(self.model,d),self.vector)
        return graph

    def trace(self,i,d,request,drive,ctrl):
        h = hashlib.sha256(state(self.model,d))
        h.update(request.tobytes())
        h.update(d.ctrl.tobytes())
        h.update(d.contact.geom.tobytes())
        h.update(d.contact.dist.tobytes())
        self.hashes.append(h.digest())
        if self.restoring:
            if self.first[i-self.step]!=h.digest():
                raise AssertionError(f"first divergence {i}")
        elif i%100==0 and i<=13800:
            j = self.model.tendon("in_wrist_pitch_pull").id
            self.rows.append([i/2,request.round(7).tolist(),d.ctrl.round(7).tolist(),
                              float(drive.tensions()[j]),float(d.joint("yaw").qpos[0]),
                              float(d.joint("dev").qpos[0]),ctrl.bias.tolist()])

    def verify(self,continuous,resumed):
        if self.first!=self.hashes or physical(continuous)!=physical(resumed):
            raise AssertionError("suffix or complete evaluator mismatch")
        return dict(**self.meta,steps=len(self.hashes),digest=hashlib.sha256(b"".join(self.hashes)).hexdigest(),
                    audit=self.rows,identical=True)


def check(out,segment):
    out.mkdir(parents=True)
    point = Checkpoint()
    job = out,"softD",20315000,"stackHi","40",0,None,segment
    key,*_ = run(job,point)
    original = json.loads((out/(key+".json")).read_text())["rows"][0]
    point.restoring = True
    resumed = run(job,point)
    result = point.verify(original,resumed)
    ref = "pre-held" if segment=="hold13" else "index-transfer"
    previous = json.loads((Path("artifacts/reduced18")/ref/(key+".json")).read_text())["rows"][0]
    assert physical(previous)==physical(original)
    result["archived_row_exact"] = True
    with (out/"checkpoint.audit").open("x") as f:
        json.dump(result,f,allow_nan=False)
    print(segment,result["steps"],result["digest"],original["faults"])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("segment",choices=["index13","hold13"])
    args = parser.parse_args()
    check(args.out,args.segment)

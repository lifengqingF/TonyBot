"""Offline cassette end-load estimates and M17 packaging check."""
import json
from pathlib import Path
import sys
import numpy as np
from .bowden_layout import check


def loads(trace,axis):
    x = dict(zip(trace["columns"],np.asarray(trace["trace"]).T,strict=True))
    def pair(label):
        return np.array([x[axis+"_"+s+"_"+label] for s in ("pull","return")])
    a,b = pair("in_N"),pair("out_N")
    lever = [12] if axis=="wrist_pitch" else [15,7.5,3]
    widths = pair("housing_mm").mean(axis=0)
    return dict(peak_motor_cable_mNm=float(abs(a[0]-a[1]).max()*5),
                peak_parallel_load_N=float(a.sum(axis=0).max()),
                peak_loss_N=float(abs(a-b).max()),
                joint_cable_mNm=[float(abs(b[0]-b[1]).max()*r) for r in lever],
                mean_pair_compression_range_mm=[float(widths.min()),float(widths.max())],
                max_differential_compression_mm=float(abs(np.diff(pair("housing_mm"),axis=0)).max()))


if __name__=="__main__":
    source = Path(sys.argv[1])
    report = {}
    for file in source.glob("*-None.json"):
        trace = json.loads(file.read_text())["rows"][0]["config"]["route"]
        report[file.stem] = {n:loads(trace,n) for n in ("wrist_pitch","index_flex")
                             if n+"_pull_in_N" in trace["columns"]}
    frames = check(source/"fitted-None.json",cassette=True)
    report["geometry"] = {k:[min(v[k] for v in frames),max(v[k] for v in frames)]
                         for k in ("min_radius_mm","bend_rad","upper_gap_mm","fore_gap_mm","bow_mm")}
    report["samples"] = len(frames)
    with Path(sys.argv[2]).open("x") as f:
        json.dump(report,f,indent=2)
    print(report)

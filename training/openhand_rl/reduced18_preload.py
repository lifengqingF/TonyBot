"""H: fixed spring preload sizing over the isolated reduced-arm static grid."""
from .reduced18 import arm, pair, R, P
import numpy as np


def screen(balance, reserve=.3):
    poses = arm(balance)
    loads = np.array([row["motor_Nm"] for row in poses])/R
    # Recover the same geometric routes from the original .3 N preload sweep.
    route = R*(np.array([row["spool_rad"] for row in poses])-pair(loads,0.)[0])
    # One fixed setting per axis over the entire grid, never adaptive.
    preload = np.max(abs(loads),axis=0)/2+reserve
    angle, a, b, ok = pair(loads,route,preload)
    return dict(balance=balance, preload_N=preload.tolist(),
                min_return_N=float(np.minimum(a,b).min()),
                max_line_N=float(np.maximum(a,b).max()),
                max_travel_rad=float(abs(angle).max()),
                max_offset_mm=float(1000*preload.max()/P["cable_stiffness"]),
                pass_count=int(ok.all(axis=1).sum()))


if __name__ == "__main__":
    import json
    print(json.dumps([screen(b) for b in (.8,.9,.95)],indent=2))

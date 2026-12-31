"""Run actual learned mobile piano touch training tasks with optional live camera.
Local viewer defaults OFF. Numeric abstract key targets only. The default run
uses the T5 development scenario; not a new independent acceptance test.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import torch
from .camera_stream import CameraMonitor
from .piano_thumb_t4 import load
from .piano_thumb_t5 import scenario,DEV_SEED
from .piano_p4 import run_groups
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--p1",type=Path,required=True);ap.add_argument("--short",type=Path,required=True)
    ap.add_argument("--thumb",type=Path,required=True);ap.add_argument("--port",type=int,default=8765)
    ap.add_argument("--groups",type=int,default=30);ap.add_argument("--seed",type=int,default=DEV_SEED);ap.add_argument("--wait",type=float,default=60)
    a=ap.parse_args();torch.set_num_threads(1)
    mon=CameraMonitor(a.port)
    print(f"Open {mon.url} on THIS computer. Camera starts OFF. Waiting up to {a.wait:g}s for first enable.",flush=True)
    try:
        if a.wait>0:mon.wait_until_enabled(a.wait)
        groups,profiles=scenario(a.seed,a.groups)
        r=run_groups(groups,load(a.p1),opposed_thumb=True,thumb_net=load(a.thumb),short_net=load(a.short),
            adaptive_geometry=True,adaptive_motion=True,per_key_params=profiles,camera_monitor=mon)
        print("Demo complete",r["success"],r["sim_duration_s"],mon.status(),flush=True)
        # Completed-state page remains local for 15s without rendering
        # further physics, allowing the viewer to read status.
        import time
        with mon.cv:mon.phase="complete";mon.sim_time=r["sim_duration_s"]
        time.sleep(15)
    finally:mon.close()
if __name__=="__main__":main()

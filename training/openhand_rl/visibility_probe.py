"""Evaluator-only same-pose RGB elevation sweep on two archived occlusions."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from . import reduced18_margin as bench
from .reduced18_nine_screen import FIXTURES,Screen
from .reduced18_sight import detect


class BeforeTrim(Screen):
    def observe(self,ms,spots):
        super().observe(ms,spots)
        self.early = 0.


def probe(out,seed):
    original = seed==20305103
    mode = "scale" if original else "cross"
    stamp = 3360 if original else 1560
    folder = "screen-fixed/40/stackHi/03-scale" if original else "screen-counter/40/stackHi/00-cross"
    prior = json.loads((Path(__file__).resolve().parents[1]/"artifacts/reduced18"/(folder+".json")).read_text())["rows"][0]
    out.mkdir(parents=True,exist_ok=False)
    log = []
    class Observer(bench.mj.Renderer):
        def update_scene(self,data,camera,scene_option):
            self.observation = data,camera,scene_option
            super().update_scene(data,camera=camera,scene_option=scene_option)

        def render(self):
            image = super().render().copy()
            data,cam,opt = self.observation
            t = round(1000*data.time)
            if abs(t-stamp)<=60:
                for angle in (33,38,43,48,53,58,63,68):
                    cam.elevation = -angle
                    super().update_scene(data,camera=cam,scene_option=opt)
                    rgb = super().render()
                    r,g,b = rgb.astype(np.int16).transpose(2,0,1)
                    y,x = np.where((g>r+45)&(b>r+45)&(abs(g-b)<40))
                    log.append([t,angle,len(x),[s.name for s in detect(rgb,t)]])
                    if t==stamp:
                        (out/f"angle{angle}.ppm").write_bytes(b"P6\n320 160\n255\n"+rgb.tobytes())
                cam.elevation = -48
                if t==stamp:
                    # Offline visibility control. This exposure never reaches the policy.
                    groups = data.model.geom_group.copy()
                    isolated = bench.mj.MjvOption()
                    isolated.geomgroup[5] = 0
                    isolated.sitegroup[:] = 0
                    try:
                        data.model.geom_group[:] = 5
                        data.model.geom_group[data.model.geom("thumb_pad").id] = 0
                        super().update_scene(data,camera=cam,scene_option=isolated)
                        r,g,b = super().render().astype(np.int16).transpose(2,0,1)
                        visible = int(((g>r+45)&(b>r+45)&(abs(g-b)<40)).sum())
                        (out/"isolated.json").write_text(json.dumps(dict(cyan_pixels=visible)))
                    finally:
                        data.model.geom_group[:] = groups
            return image
    with patch.object(bench.mj,"Renderer",Observer),patch("openhand_rl.reduced18_nine_screen.Screen",BeforeTrim if original else Screen):
        row = bench.trial(seed,mode,900,42,.675,profile="screen",fixture=FIXTURES["stackHi"],delay="40")
    for k in ("abort","contacts","frames","events","faults"):
        if prior[k]!=row[k]:
            raise ValueError(f"replay mismatch in {k}")
    (out/"sweep.json").write_text(json.dumps(log))
    print(seed,[(angle,min(n for t,a,n,names in log if a==angle)) for angle in sorted({r[1] for r in log})])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    for seed in (20305500,20305103):
        probe(args.out/str(seed),seed)

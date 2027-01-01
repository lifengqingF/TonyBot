import math
import pytest
import numpy as np
from openhand_rl.candeur_depth import angles,POSES,sweep
from openhand_rl.candeur_duet import plan
from openhand_rl.semantic_candeur import keyboard
from openhand_rl.route_screen import fixture


@pytest.mark.parametrize("pose",POSES)
def test_indexed_mechanics(pose):
    forward,rise,dip = POSES[pose]
    p,e = angles(forward,rise)
    for trig,target in ((math.cos,forward),(math.sin,rise)):
        assert 320*(trig(p)+trig(p+e)-trig(-.9)-trig(.6))==pytest.approx(target)
    def rig(index):
        from openhand_rl.reduced18_case_boundary import enclose
        mount = fixture("stage2","reference").mount
        return keyboard(20313821,42,.675,lambda xml:enclose(mount(xml)),
                        dict(segment="flatE",setback_mm=7,pose=index))[0]
    old,new = rig(None),rig(pose)
    assert new.model.nu==old.model.nu==18
    assert new.model.ntendon==old.model.ntendon
    assert not new.model.body_gravcomp.any()
    assert np.allclose(new.data.site("wrist_B").xpos-old.data.site("wrist_B").xpos,
                       [0.,forward*.001,rise*.001])
    assert new.data.body("mount").xmat[0]==pytest.approx(1.)
    assert new.data.body("mount").xmat[7]==pytest.approx(-math.sin(dip))
    for n in (75,78,79):
        assert old.geometry[n]==new.geometry[n]
    for key in ("front_rail","key_bed"):
        assert np.allclose(old.data.geom(key).xpos,new.data.geom(key).xpos)


def test_survey_and_isolation():
    assert np.allclose(sweep(.8),0) and np.allclose(sweep(4.3),0)
    assert np.max(np.abs([sweep(x) for x in np.arange(0,5,.001)]))<=.301
    for seg,n,h in (("flatE",75,.9),("sharpF",78,3.6),("whiteG",79,3.6)):
        cue, = plan(dict(segment=seg,shape="feather30"))
        assert (cue.midi,cue.hold,cue.bar)==(n,h,13)

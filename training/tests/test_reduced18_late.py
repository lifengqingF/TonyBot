from openhand_rl.index_approach import late_load
from openhand_rl.late_screen import batch


def test_stale_or_missing_has_no_support():
    for cue in (None,[6740,6760],[6780,6830],[6780,6820]):
        assert late_load("tail",6.8,.52,cue)==.52


def test_only_bounded_late_support():
    assert late_load("tail",6.8,.52,[6760,6800])==.605
    assert late_load("tail",6.8,.60,[6760,6800])==.64
    assert late_load("tail",6.72,.39,[6700,6720])==.39
    assert late_load("tail",6.85,.52,[6820,6840])==.52


def test_distinct_late_blocks():
    old = list(batch(None,"match","tail"))
    new = list(batch(None,"fresh","tail"))
    assert len(old)==12 and len(new)==14
    assert {a[0][2] for a in old}.isdisjoint(a[0][2] for a in new)


def test_coupon_continuous_and_dissipative():
    from openhand_rl.index_coupon import GAP,K,test_cycle,spring
    assert spring(GAP,K)==spring(GAP,0)
    assert spring(.001,K)>spring(.001,0)
    assert test_cycle(K)["loop_mJ"]>0


def test_line_slack_remains_auditable():
    import numpy as np
    import mujoco as mj
    from openhand_rl.index_coupon import backing,pad_drive
    from openhand_rl.reduced18_drive import Drive

    class Bench(Drive):
        def __init__(self,m,d,radius,cap):
            super().__init__(m,d)

    xml = """<mujoco><worldbody><body><joint name="index_compression" type="slide"/>
        <geom size=".005"/></body></worldbody><tendon>
        <fixed name="wire" stiffness="100" springlength="-1 0">
        <joint joint="index_compression" coef="1"/></fixed></tendon></mujoco>"""
    m = mj.MjModel.from_xml_string(backing(xml))
    d = mj.MjData(m)
    drive = pad_drive(m,d,42,.675,Bench)
    for x in (0.,.0003,.001):
        d.qpos[0] = x
        mj.mj_forward(m,d)
        np.testing.assert_allclose(drive.tensions(),[100*x])


def test_arch_leaves_touch_and_unload_intact():
    for ms in (6720,6745,6815,6870):
        assert late_load("arch",ms/1000,.52,[ms-40,ms])==.52
    assert late_load("arch",6.77,.62,[6730,6770])==.636

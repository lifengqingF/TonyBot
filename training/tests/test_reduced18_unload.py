import numpy as np
import pytest
from openhand_rl.reduced18_group_trip import Interlock,UNLOAD


@pytest.mark.parametrize("profile",list(UNLOAD))
def test_fault_latched_motion_only_with_healthy_axes(profile):
    s = Interlock("relief",profile)
    start = np.zeros(18)
    start[8:12] = [-.226,.35,.64,-.178]
    start[17] = .224
    assert s.command(0,None,11,start,start) is start
    assert s.command(1000,125,11,start,start) is start
    current = np.array([s.command(t,125,11,-start,start) for t in range(2000,600000,1000)])
    assert s.notify==625 and s.apply==2000
    assert np.all(current[:,10]==0)
    assert abs(np.diff(current,axis=0)).max()<.011
    np.testing.assert_allclose(current[0,:10],start[:10])
    assert abs(current).max()<=.5
    if UNLOAD[profile]:
        for axis,target in zip((8,9,11,13,15,17),UNLOAD[profile]):
            if target is not None:
                assert current[-1,axis]==pytest.approx(target)


def test_m1_unchanged_even_after_delivery():
    start = np.linspace(-.3,.3,18)
    ref = Interlock("relief")
    for name in UNLOAD:
        s = Interlock("relief",name)
        for us in range(1000,100001,1000):
            np.testing.assert_array_equal(s.command(us,125,1,start,start),
                                          ref.command(us,125,1,start,start))
        ref = Interlock("relief")

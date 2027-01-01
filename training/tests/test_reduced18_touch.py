import numpy as np
import pytest
from openhand_rl.semantic_touch import WAVES,shape,Touch


@pytest.mark.parametrize("name",list(WAVES))
def test_gate_and_window(name):
    a = np.linspace(-.2,.2,18)
    for ms in range(0,7500,5):
        assert np.array_equal(a,shape(a.copy(),ms*.001,set(),name))
    for t in [0.,.51,1.4,3.25,4.15,6.]:
        assert np.array_equal(a,shape(a.copy(),t,{60,65,67},name))


def test_pair_only_affects_authorized_group():
    a = np.full(18,-.2)
    b = shape(a.copy(),3.17,{65},"pair")
    assert set(np.flatnonzero(a!=b))=={8,9,10}
    assert b[10]>a[10] and abs(b[8])<abs(a[8])
    assert shape(a.copy(),3.202,{65},"pair")[10]<a[10]
    assert np.array_equal(shape(a.copy(),3.17,{60},"pair"),a)
    c = shape(a.copy(),4.094,{67},"pair")
    assert list(np.flatnonzero(a!=c))==[0] and c[0]<a[0]


def test_no_shape_after_abort(monkeypatch):
    from openhand_rl.semantic_stop import StagedStop
    from types import SimpleNamespace
    monkeypatch.setattr(StagedStop,"prepare",lambda self,t: np.zeros(18))
    for abort,fault in [(3.16,None),(None,"identity")]:
        fake = SimpleNamespace(abort=abort,visual=SimpleNamespace(fault=fault),
                               wave="pair",ready={65})
        obj = object.__new__(Touch)
        obj.__dict__.update(vars(fake))
        assert not Touch.prepare(obj,3.17).any()

def test_differential_excludes_common_and_uses_last_completed_bin():
    from openhand_rl.touch_report import metrics
    x = [99.5,0.,0.,12.,6.,2.,20.,0.,.432]
    row = dict(contacts=[[200,220,"thumb_pad","piano_key_60_surface_0"]],events=[],
               config=dict(thumb_return=dict(trace=[x],k=1000.)))
    m = metrics(row,60)
    assert m["common_mJ"]==16. and m["diff_mJ"]==4.
    assert m["speed_rad_s"]==12. and m["hold_ms"] is None
    assert metrics(row,65)["speed_rad_s"] is None

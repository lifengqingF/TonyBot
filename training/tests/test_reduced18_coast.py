import numpy as np
from pathlib import Path
from openhand_rl.approach_limit import Governor
from openhand_rl.pickup_screen import validation


def packets(ms,delta=100):
    return [[t,t+3,t*1000+408,(t*delta)%16384,.25,.25,True] for t in range(ms-9,ms)]


def test_reduction_only_and_slew():
    g = Governor()
    for ms in range(6650,6766):
        target = .3
        assert target-.045<=g.limit(ms,packets(ms),target)<=target
    cuts = [q[-1] for q in g.trace]
    assert max(cuts)==.045 and cuts[-1]==0 and max(abs(np.diff(cuts)))<.00401


def test_no_undelivered_data_or_reverse_boost():
    g = Governor()
    a = packets(6680,-100)
    a[-1][6] = False
    assert g.limit(6680,a,.3)==.3 and not g.stale
    a[-3][6] = False
    assert g.limit(6680,a,.3)==0 and g.stale


def test_no_cohort_reuse():
    old = validation(Path("."),"pulseD")
    new = list(validation(Path("."),"coastA",20316400))
    assert len(new)==14 and not {r[0][2] for r in old}&{r[0][2] for r in new}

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

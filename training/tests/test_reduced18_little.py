from openhand_rl.candeur_descent import shoulder_g
from openhand_rl.little_screen import jobs


def test_no_new_command_without_cue():
    for cue in (None,[4880,4926,30,.06],[4880,4900,float("nan"),.06],[4880,4900,30,.2]):
        assert shoulder_g("split",cue,-.048,.5)==.5


def test_split_brakes_only_early_receipt():
    early = [4880,4900,30,.06]
    late = [4880,4920,30,.06]
    assert shoulder_g("split",early,-.08,.29)<.26
    assert shoulder_g("split",late,-.08,.29)==.29
    assert shoulder_g("push",early,-.08,.29)==.29
    assert shoulder_g("split",early,-.05,.6)==.656
    assert shoulder_g("split",early,-.05,.662)==.662
    assert shoulder_g("split",early,.01,.6)==.6


def test_fixed_d5_and_disjoint_holdout():
    old = list(jobs(None,"match",["stock"]))
    new = list(jobs(None,"fresh",["split"]))
    assert len(old)==len(new)==4
    assert {j[2] for j,_ in old}.isdisjoint(j[2] for j,_ in new)
    assert {j[1] for j,_ in old+new}=={"coastA_50"}

from pathlib import Path
import pytest
import numpy as np
from openhand_rl.trim_audit import geometry
from openhand_rl.trim_screen import jobs


def test_factor_pairing():
    group = list(jobs(Path("."),"factor"))
    assert len(group)==16
    for seed in (20316000,20316001):
        for load in (46,50,54):
            levels = [cfg["fairlead"] for job,cfg in group if job[2]==seed and job[1]==f"soft48_{load}"]
            assert levels.count("mass")==levels.count("compliance")==1
            assert levels.count(True)==levels.count("pair")


@pytest.mark.parametrize("k",[1300.,1491.68556])
def test_static_work_and_symmetric_trim(k):
    baseline = geometry(k,0)
    quarter = geometry(k,.25)
    assert quarter["mm_per_ferrule"]==.1875
    work = .1875*(baseline["neutral_N"]+quarter["neutral_N"])
    assert np.isclose(quarter["neutral_pair_mJ"]-baseline["neutral_pair_mJ"],work)
    assert np.isclose(quarter["increment_N"],.0001875/(.5/k+.5/k+1/12000))


def test_same_installations_both_tasks():
    air,loaded = [list(jobs(Path("."),group)) for group in ("air","trim")]
    assert len(air)==8 and len(loaded)==12
    assert [c["adjustment"] for j,c in air]==[c["adjustment"] for j,c in loaded if j[1]=="soft48_54"]
    assert all(c["meter"] is None and not c["reversal"] for j,c in loaded)

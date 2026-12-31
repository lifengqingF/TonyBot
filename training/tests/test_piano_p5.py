from openhand_rl.piano_p5 import scenario,splay_check,DEV_SEEDS
from openhand_rl.piano_p4 import MovingPiano
def test_per_key_loads_physical_and_distinct():
    groups,profiles=scenario(DEV_SEEDS[0],24)
    p=MovingPiano(per_key_params=profiles)
    assert len(groups)==24 and len(profiles)==32
    assert len({round(p.weight_stats[n]["balance_force_N"],5) for n in p.notes})==32
    for n in p.notes:
        assert abs(p.weight_stats[n]["balance_force_N"]-profiles[n].balance_g*.00981)<1e-10
def test_noncollision_splay_spread_close():
    r=splay_check();assert r["success"],r
    assert r["modes"][1]["tip_lateral_span_mm"]>120
    assert r["modes"][2]["tip_lateral_span_mm"]<85

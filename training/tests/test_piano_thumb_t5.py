from openhand_rl.piano_thumb_t5 import scenario,DEV_SEED,FINAL_SEEDS,FINAL_GROUPS
def test_frozen_partitions_and_random_physical_profiles():
    assert len(FINAL_SEEDS)==len(set(FINAL_SEEDS))==3
    groups,profiles=scenario(DEV_SEED,30)
    assert len(groups)==30 and len(profiles)==32
    assert len({p.balance_g for p in profiles.values()})==32
    assert all(44<=p.downweight_g<=56 and 20<=p.upweight_g<=30 for p in profiles.values())
    assert FINAL_GROUPS>=150

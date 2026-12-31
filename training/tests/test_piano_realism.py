import numpy as np
import torch
from openhand_rl.piano import PianoKeyParams
from openhand_rl.piano_realism import Realism,RealisticTendonPiano
from openhand_rl.piano_tendon_scale import TendonPiano
from openhand_rl.wrist_antagonist import policy_model

def test_r0_changes_plant_and_preserves_command_delay():
    torch.manual_seed(4);net=policy_model()
    plain=TendonPiano(roll_net=net)
    profile=Realism(command_delay_ms=4,sensor_delay_ms=4)
    r=RealisticTendonPiano(PianoKeyParams(),roll_net=net,profile=profile,seed=7)
    f=r.fa[1][1];v=r.fv[1][1]
    assert r.model.actuator_forcerange[f,1] < plain.model.actuator_forcerange[f,1]
    assert r.model.dof_frictionloss[v] > plain.model.dof_frictionloss[v]
    assert r.model.actuator_gainprm[f,0] < plain.model.actuator_gainprm[f,0]
    r.start_realism();start=r.filtered.copy()
    q=r.data.ctrl[r.fa[1]].copy();q[1]+=.3;r.set_digit(1,q)
    for _ in range(4):
        r.step()
        assert np.allclose(r.filtered,start)
    r.step()
    assert np.max(np.abs(r.filtered-start))>0
    assert np.all(np.abs(r.filtered-start)<=r.speed*r.dt+1e-12)
    a=r.measure(1,62);b=r.measure(1,62)
    assert len(a)==6 and np.isfinite(a[2]) and a[5]>=0
    assert not np.array_equal(a[0],b[0]) or a[2]!=b[2]
    assert r.realism_report()['mechanical_energy_J']>=0

def test_r0_seeded_profiles_are_repeatable():
    a=Realism.sample(np.random.default_rng(5));b=Realism.sample(np.random.default_rng(5))
    assert a==b and a.command_delay_ms>=2 and a.sensor_delay_ms>=2

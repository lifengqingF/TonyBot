import numpy as np
import pytest
from stable_baselines3.common.env_checker import check_env
from openhand_rl.env import OpenHandEnv, MODES
from openhand_rl.model import Scenario
from openhand_rl.evaluate import fixed,rollout

@pytest.mark.parametrize("mode",MODES)
def test_observation_step_contract(mode):
    e=OpenHandEnv(mode=mode,randomize=False)
    try:
        check_env(e,warn=True,skip_render_check=True)
        obs,_=e.reset(seed=77)
        assert e.observation_space.contains(obs)
        assert set(obs)==({"proprio","force_history","images"} if mode=="vision_force" else
            {"proprio","images"} if mode=="vision" else
            {"proprio","force_history","semantics"} if mode=="semantic_force" else
            {"proprio","semantics"} if mode=="semantic" else
            {"proprio","force_history","privileged"} if mode=="state" else
            {"proprio","force_history"} if mode=="force" else {"proprio"})
        if "images" in obs:
            im=obs["images"].reshape(2,6,3,64,64)
            assert im.dtype==np.uint8
            assert all(np.std(x)>1 for x in im.reshape(12,3,64,64))
            assert np.array_equal(im[0],im[1]) # history filled on reset, no future data
            assert not np.array_equal(im[1,4],im[1,5])
        if mode=="vision_force":
            for _ in range(10):obs,r,terminated,truncated,info=e.step(np.ones(1,dtype=np.float32))
            assert not terminated and not truncated and e.command>0
            assert e.observation_space.contains(obs)
    finally:e.close()

def test_fixed_baseline_and_seed_reproducibility():
    e=OpenHandEnv(mode="force",randomize=False)
    try:
        low,_=rollout(e,Scenario(friction=.08),fixed,seed=1)
        high,_=rollout(e,Scenario(friction=.8),fixed,seed=1)
        assert low["success"] is False and low["hold_floor"]
        assert high["success"] is True and high["clearance_m"]>.07 and high["hold_max_shift_m"]<.003
        assert high["total_shift_m"]<.015
    finally:e.close()
    e=OpenHandEnv(mode="force",randomize=True)
    try:
        a,ia=e.reset(seed=12);b,ib=e.reset(seed=12)
        assert ia["scenario"]==ib["scenario"]
        for key in a:np.testing.assert_array_equal(a[key],b[key])
        for _ in range(108):
            a,r,end,trunc,info=e.step(np.array([.25],dtype=np.float32))
        assert end and not trunc
        with pytest.raises(RuntimeError):e.step(np.zeros(1,dtype=np.float32))
    finally:e.close()

def test_render_and_views_subset():
    e=OpenHandEnv(mode="vision_force",views=("front","left","top"),image_size=48,image_history=1,randomize=False)
    try:
        o,_=e.reset(seed=0)
        assert o["images"].shape==(9,48,48)
        assert e.render().shape==(48,144,3)
    finally:e.close()

def test_modalities_share_scenario_stream():
    a=OpenHandEnv(mode="force",randomize=True);b=OpenHandEnv(mode="vision",randomize=True,image_history=1)
    try:
        for i in range(3):
            _,ia=a.reset(seed=45 if i==0 else None)
            _,ib=b.reset(seed=45 if i==0 else None)
            assert ia["scenario"]==ib["scenario"]
            a.step(np.zeros(1,dtype=np.float32));b.step(np.zeros(1,dtype=np.float32))
    finally:a.close();b.close()

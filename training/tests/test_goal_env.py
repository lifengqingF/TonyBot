import numpy as np
import pytest
from stable_baselines3.common.env_checker import check_env
from openhand_rl.goal_env import GoalEnv, GOALS, PHASES, expert, InvalidStart, HOLD_SECONDS
from openhand_rl.model import Scenario, MAX_DRIVE

def run(e,method="fixed",scenario=Scenario(friction=.8),goal=None):
    opts={"scenario":scenario}
    if goal:opts["goal"]=goal
    obs,_=e.reset(seed=8,options=opts)
    infos=[]
    for _ in range(300):
        obs,r,done,truncated,info=e.step(expert(e,obs,method))
        assert e.observation_space.contains(obs)
        assert not truncated
        infos.append(info)
        if done:return infos
    raise AssertionError("no terminal transition")

def test_goal_conditioning_and_no_render():
    e=GoalEnv(default_goal="GRASP")
    check_env(e,warn=True,skip_render_check=True)
    for i,g in enumerate(GOALS):
        obs,info=e.reset(seed=7,options={"scenario":Scenario(),"goal":g})
        assert obs["goal"].argmax()==i
        assert obs["phase"].argmax()==PHASES.index({"GRASP":"close","HOLD":"hold","RELEASE":"lower"}[g])
        assert e.goal_elapsed==0 and e.renderer is None
        assert obs["semantics"].shape==(588,) and obs["force_history"].shape==(36,)
        if g!="GRASP":assert info["clearance_m"]>.008 and info["floor_support_N"]<=.02
    e.close()

@pytest.mark.parametrize("goal",GOALS)
def test_feasible_expert_and_timing(goal):
    e=GoalEnv(default_goal=goal);infos=run(e)
    row=infos[-1];assert row["is_success"],row
    assert all(t["completion_s"] is None for t in infos[:-1])
    assert row["completion_s"]==pytest.approx(len(infos)*e.control_dt)
    assert row["peak_normal_N"]<=12 and not row["drop"] and not row["unsafe"]
    if goal=="GRASP":assert row["contact_s"]>0 and row["clearance_m"]>.008
    if goal=="HOLD":assert row["completion_s"]==pytest.approx(HOLD_SECONDS) and row["hold_drift_m"]<.003
    if goal=="RELEASE":
        assert row["support_s"]>=1.3
        assert row["completion_s"]>row["support_s"]
        assert row["floor_support_N"]>.02 and row["normal_sum_N"]<.1 and row["drive_m"]<=.001
    e.close()

def test_noop_does_not_pass_grasp():
    e=GoalEnv(default_goal="GRASP")
    obs,_=e.reset(seed=8,options={"scenario":Scenario()})
    for _ in range(120):
        obs,r,done,_,info=e.step(np.zeros(1,np.float32))
        if done:break
    assert done and not info["is_success"] and info["failure_reason"]=="timeout"
    e.close()

def test_release_fail_if_motor_opens_while_elevated():
    e=GoalEnv(default_goal="RELEASE");obs,_=e.reset(seed=8,options={"scenario":Scenario()})
    for _ in range(90):
        obs,r,done,_,info=e.step(np.array([-1],np.float32))
        if done:break
    assert done and not info["is_success"] and (info["drop"] or info["unsafe"] or info["failure_reason"]=="timeout")
    e.close()

def test_invalid_hold_not_fabricated():
    e=GoalEnv(default_goal="HOLD")
    with pytest.raises(InvalidStart):e.reset(seed=8,options={"scenario":Scenario(friction=.08)})
    e.close()

def test_sequence_uses_actual_goal_transition_and_support():
    e=GoalEnv(sequence=True);infos=run(e,method="force")
    completed=infos[-1]["completed_goals"];assert completed
    assert completed[0]["goal"]=="GRASP" and completed[0]["is_success"]
    assert [x["goal"] for x in completed]==list(GOALS[:len(completed)])
    assert all(t["completion_s"] is not None for t in completed if t["is_success"])
    if len(completed)==3 and completed[-1]["is_success"]:
        assert infos[-1]["floor_support_N"]>.02
    e.close()

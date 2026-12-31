import mujoco
import numpy as np
from openhand_rl.wrist_antagonist import Wrist,fixture,execute,MAX_T

def test_spatial_tendon_only_and_opposing_torque():
    w=Wrist()
    assert w.model.njnt==1 and w.model.nu==2
    assert all(x==mujoco.mjtTrn.mjTRN_TENDON for x in w.model.actuator_trntype)
    assert w.moment()[0]*w.moment()[1]<0
    for command in ([.4,.05],[.05,.4]):
        w=Wrist()
        for _ in range(20):t,tau,m=w.step(command)
        assert np.all(t>=0) and np.all(t<=MAX_T)
        assert np.isclose(tau,m@t,atol=1e-12)
    assert execute(fixture(20270171,1)[0])['success']

import numpy as np
import pytest
from openhand_rl.load_detector import Observer
from openhand_rl.pad_meter import Meter
from types import SimpleNamespace as NS


def packet(t,mm=0.,inc=33):
    return [t,t+3,mm,t*inc%16384,.31,.31,t*1000+408,True]


def ready():
    obs = Observer()
    for t in range(6400,6660):
        obs.receive(t+3,packet(t))
    return obs


def test_causal_and_wrapped():
    obs = ready()
    for t in range(6660,6800):
        obs.receive(t+3,packet(t,.3 if t>=6720 else 0.))
    assert obs.detected==[None,6724] and not obs.tripped


@pytest.mark.parametrize("field,value",[(0,6659),(1,6664),(2,np.nan),(3,16384),(4,.8),(6,0),(7,False)])
def test_invalid_is_latched(field,value):
    obs = ready()
    q = packet(6660,.4)
    q[field] = value
    obs.receive(6663,q)
    for t in range(6661,6670):
        obs.receive(t+3,packet(t,.4))
    assert obs.tripped and obs.detected==[None,None]


def test_finite_bandwidth():
    m = NS(body=lambda n:NS(id=1),body_parentid=[0,0],body_pos=np.zeros((2,3)),
           body_mass=[0,.003],joint=lambda n:NS(stiffness=[800]))
    d = NS(xmat=np.eye(3).reshape(1,9),xpos=np.array([[0.,0.,0.],[0.,0.,.001]]))
    foc = NS(last_code=.1,tracked=np.full((8,18),.31),trip_us=None,last_stamp=6400408.)
    meter = Meter(m,20315900)
    meter.sample(12800,d,foc,[.31])
    assert .35<meter.rows[0][2]<.65
    assert meter.rows[0][:2]==[6400,6403]
    assert isinstance(meter.rows[0][3],int)

import pytest
from openhand_rl.candeur_duet import Duet, plan
from openhand_rl.candeur_fan import observed_return


def rig(segment,shape):
    spec = dict(policy="duet",segment=segment,shape=shape)
    d = Duet(plan(spec),None,spec)
    d.ready.update(range(len(d.task)))
    d.fan.estimates = {str(round(c.on*1000))+c.name:[24.,0.] for c in d.task}
    return d


def test_optical_gate():
    a = [[8400,8420,-2],[8440,8460,8]]
    assert observed_return(a+[[8460,8500,10]],8450)
    for t,r,h in [(8460,8506,11),(8480,8500,12),(8460,8480,9.9),(8460,8459,11)]:
        assert not observed_return(a+[[t,r,h]],8450)
    assert not observed_return(a+[[8460,8480,11]],8550)
    assert not observed_return([[8400,8420,0],a[1],[8460,8480,10]],8450)
    assert not observed_return([a[0],[8440,8460,11],[8460,8480,11]],8450)


def test_repeat_is_authorized_only_after_return():
    d = rig("lhCC","short")
    assert d.task[0].hold==7.2 and d.task[1].on==8.55
    assert d.fan.command(d,8550)[6]<0
    d.fan.retry_ms = 8480
    assert d.fan.command(d,8550)[6]>.4
    with pytest.raises(ValueError):
        rig("lhAB","loose")


def test_signed_optical_lead():
    d = rig("lhA","padA")
    def sample(height,speed):
        d.fan.estimates["1350index"] = [height,speed]
        return d.fan.command(d,1260)[0]
    assert sample(25,.03)>sample(24,0)>sample(23,-.03)
    assert sample(33,.5)==sample(60,1)

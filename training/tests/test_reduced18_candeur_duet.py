import pytest
from openhand_rl.candeur_duet import Duet,plan,audit,groups,Opening


def test_printed_lengths_and_pitch():
    cues = plan(dict(segment="phrase"))
    assert len(cues)==20
    assert len(list(groups(cues)))==18
    for j in [0,10]:
        assert [c.midi for c in cues[j:j+10]]==[77,74,72,71]*2+[72,76]
        assert [c.hold for c in cues[j:j+10]]==[.9]*8+[7.2]*2
        a,b = cues[j+8:j+10]
        assert a.on==b.on and (a.name,b.name)==("index","ring")
    assert cues[10].on==pytest.approx(cues[8].on+7.2)


@pytest.mark.parametrize("on,off,expected",[
    (.002,.008,set()),(.019,-.019,{"hold"}),(.021,.021,{"synchrony","timing"}),
    (.0,.035,{"hold","timing","synchrony"})])
def test_per_voice_events(on,off,expected):
    task = plan(dict(segment="chord"))
    events = [dict(midi=key,type=kind,time_s=t) for key,kind,t in [
        (76,"key_on",1.35),(72,"key_on",1.35+on),
        (72,"key_off",8.55+off),(76,"key_off",8.55)]]
    bad = set()
    assert len(audit(task,events,bad))==2
    assert bad==expected
    audit(task,events+events[:1],bad)
    assert "sequence" in bad


def test_one_visible_cannot_arm_two(monkeypatch):
    spec = dict(segment="chord",policy="duet",shape="stock")
    ctrl = Duet(plan(spec),None,spec)
    def partial(self,i):
        self.ready.add(i)
        self.permissions.append([i])
        return {}
    monkeypatch.setattr(Opening,"observe_packet",partial)
    ctrl.observe_packet(0)
    ctrl.observe_packet(1)
    assert not ctrl.ready and not ctrl.permissions
    ctrl.visual.last = ctrl.visual.stamp = 1200
    ctrl.command(1211)
    assert ctrl.visual.fault=="unready"


def test_written_pair_has_independent_physical_commands_and_latched_loss():
    spec = dict(segment="chord",policy="duet",shape="written")
    ctrl = Duet(plan(spec),None,spec)
    ctrl.ready.update((0,1))
    for t in (1350,5000,8300):
        ctrl.visual.last = ctrl.visual.stamp = t
        request = ctrl.command(t)
        assert len(request)==18
        assert 0 < request[0] <= .675 and 0 < request[4] <= .675
        assert max(abs(request[[12,14,16]])) <= .5
    ctrl.command(8331)
    assert ctrl.visual.fault=="stale"
    assert ctrl.abort==pytest.approx(8.331)
    retract = ctrl.command(8420)
    assert retract[0]==pytest.approx(-.05)
    assert retract[4]==pytest.approx(-.05)


def test_missing_or_partial_key_events_cannot_pass():
    bad = set()
    events = [dict(type="key_on",midi=k,time_s=1.35) for k in (72,76)]
    assert audit(plan(dict(segment="chord")),events,bad)==[]
    assert "sequence" in bad

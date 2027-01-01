from openhand_rl.candeur_clock import shared,ORDER
from openhand_rl.candeur_duet import settle_gain


def test_edition_clock():
    c = shared()
    assert len(ORDER)==38 and c["length8"]==304
    assert ORDER[23]==16 and ORDER[31]==17
    assert [len(c["hands"][h]) for h in ("RH","LH")]==[249,159]
    for hand,m,length in [("LH",3,16),("LH",8,6),("RH",16,6),("LH",22,9)]:
        assert any(e["measure"]==m and e["end8"]-e["start8"]==length for e in c["hands"][hand])
    assert sorted((e["pitch"],e["start8"],e["end8"]) for e in c["hands"]["LH"]
                  if e["measure"]==17)==[("C4",248,252),("E4",248,252)]


def test_descent_rejection():
    samples = {-210:[40,64,63],-190:[40,64,62],-170:[40,60,54]}
    assert all(.75<=v<=1.25 for v in settle_gain(samples))
    for bad in ([46,60,54],[40,65,54],[40,float("nan"),54]):
        assert settle_gain({**samples,-170:bad}) is None
    assert settle_gain({}) is None


def test_left_opening_and_thumb():
    from openhand_rl.candeur_duet import plan,Duet
    spec = dict(policy="duet",shape="fine",segment="lh12")
    task = plan(spec)
    assert [c.midi for c in task]==[48,52,55,48,53,57]
    assert [c.name for c in task]==["little","middle","thumb","little","index","thumb"]
    assert all(c.hold==7.2 for c in task)
    ctrl = Duet(task,None,spec)
    ctrl.ready.update(range(3))
    ctrl.visual.tick = lambda ms: None
    assert ctrl.command(1350)[9]>0

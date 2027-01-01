import xml.etree.ElementTree as ET
import pytest
from openhand_rl.reduced18_thumb_return import mount,energy,trim,ARM,K,R,KT


def test_static_trim_is_an_open_loop_bias():
    assert trim("raw")==0.
    assert trim("seat")==pytest.approx(.032)
    assert KT*trim("seat")*ARM/R==pytest.approx(K*.0672)
    assert .640+trim("over")>.675


def test_energy_and_unilateral_pair():
    a = energy(0.,0.,0.,1400.,"seat")
    assert a[:2]==[4.5,4.5] and a[5]==0.
    assert a[6]==pytest.approx(-2.688)
    assert a[2]==pytest.approx(1000*4.5**2/1400)
    assert energy(0.,0.,0.,1400.,"lean")[2]<a[2]
    assert energy(0.,1.,0.,1400.,"lean")[1]==0.


def test_mechanical_energy_gradient():
    q,theta,h = .11,.45,1e-6
    def potential(x):
        a = energy(x,theta,0.,1420.,"lean")
        return a[2]+a[3]
    a = energy(q,theta,0.,1420.,"lean")
    assert (potential(q-h)-potential(q+h))/(2*h)==pytest.approx(a[5]+a[6])


def test_seat_mount_preserves_motor_count_and_range():
    from openhand_rl.reduced18_margin_model import bench
    from openhand_rl.route_screen import fixture
    f = fixture("stage2","stackLo")
    def attach(xml):
        base = f.mount(xml)
        assert mount(base,"stock")==base
        with pytest.raises(ValueError):
            mount(mount(base,"lean"),"lean")
        return mount(base,"lean")
    p,_ = bench(20311752,42,.675,support=attach)
    m = p.model
    j = m.joint("abd")
    assert m.nu==18 and m.qpos_spring[j.qposadr[0]]==pytest.approx(-.0672)
    assert list(j.range)==[-.75,1.25]
    for suffix in ("pull","return"):
        i = m.tendon("thumb_abduction_"+suffix).id
        assert -m.tendon_lengthspring[i,1]*m.tendon_stiffness[i]==pytest.approx(4.1)

def test_report_uses_previous_full_bin_and_absolute_preload():
    from openhand_rl.seat_report import approach
    x = [99.5,0.,0.,0.,4.,4.,16.,1.,2.]
    row = dict(contacts=[[200,220,"thumb_pad","piano_key_65_surface_0"]],
               config=dict(thumb_return=dict(trace=[x],preload_N=4.,k=1000.)))
    assert approach(row,65)==[100.,4.,4.,16.,1.,2.,19.,3.]
    assert approach(row,60)==[None]*8

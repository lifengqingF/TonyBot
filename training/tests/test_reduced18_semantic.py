from dataclasses import asdict,replace

import mujoco as mj
import numpy as np
import pytest

from openhand_rl.reduced18_margin_model import bench
from openhand_rl.semantic_control import SemanticPolicy
from openhand_rl.semantic_provider import cameras,calibration,Direct,RGB
from openhand_rl.semantic_views import (LABELS,VIEWS,Packet,Feature,feature,
                                        validate,triangulate)


@pytest.fixture(scope="module")
def pose():
    plant,_ = bench(20309001,42,.675)
    m,d = plant.model,plant.data
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    cams = cameras(m)
    cal = calibration(m,d,cams,opt)
    return m,d,opt,cams,cal


@pytest.fixture
def packet(pose):
    m,d,opt,_,cal = pose
    return Packet(20,Direct(m,cal,1,groups=opt.geomgroup).capture(d,0))


def test_headless(pose,monkeypatch):
    m,d,opt,_,cal = pose
    monkeypatch.setattr(mj,"Renderer",lambda *args,**kw: pytest.fail("renderer"))
    p = Packet(20,Direct(m,cal,1).capture(d,0))
    assert validate(p,None) is None
    assert set(triangulate(p,cal))==set(LABELS)
    assert set(asdict(p))=={"receipt_ms","views","schema"}
    assert set(asdict(p.views[0].features[0]))=={
        "label","center_px","extent_px","status","confidence","axis_deg","area_px","occlusion"}
    blank = Direct(m,cal,1,groups=np.zeros_like(opt.geomgroup)).capture(d,0)
    assert all(f.status=="missing" for v in blank for f in v.features)


def test_rendered_parity(pose,packet):
    m,d,opt,cams,cal = pose
    images = []
    with mj.Renderer(m,height=160,width=320) as renderer:
        for cam in cams:
            renderer.update_scene(d,camera=cam,scene_option=opt)
            images.append(renderer.render())
    rgb = Packet(20,RGB(1).capture(images,0))
    assert validate(rgb,None) is None
    assert tuple(v.name for v in rgb.views)==VIEWS
    for a,b in zip(rgb.views,packet.views):
        for x,y in zip(a.features,b.features):
            assert x.label==y.label and x.status==y.status=="visible"
            assert np.linalg.norm(np.subtract(x.center_px,y.center_px))<1.
    blank = RGB(1).capture(np.zeros_like(images),0)
    assert not triangulate(Packet(20,blank),cal)


def change(v,f):
    return replace(v,features=(*v.features[:-1],f))


@pytest.mark.parametrize("bad",[dict(area_px=float("nan")),dict(axis_deg=float("inf")),
    dict(confidence=float("nan")),dict(center_px=()),dict(extent_px=(2,float("inf"))),
    dict(status="missing"),dict(status="ambiguous",center_px=None,confidence=0)])
def test_malformed(packet,bad):
    a,b,c = packet.views
    f = replace(a.features[-1],**bad)
    assert validate(Packet(20,(change(a,f),b,c)),None)=="invalid"


def test_timestamps_and_order(packet,pose):
    a,b,c = packet.views
    assert validate(Packet(20,(a,b,replace(c,capture_ms=1))),None)=="mixed"
    assert validate(Packet(20,(a,c,b)),None)=="views"
    assert validate(packet,0)=="order"
    assert validate(replace(packet,receipt_ms=46),None)=="age"
    for t in (-1,1.5,float("inf"),True):
        assert validate(replace(packet,receipt_ms=t),None)=="invalid"
    with pytest.raises(ValueError):
        SemanticPolicy("cross",42,pose[-1][::-1])
    same = replace(a.features[-1],center_px=a.features[0].center_px)
    assert validate(Packet(20,(change(a,same),b,c)),None)=="overlap"


def test_backup_and_veto(pose,packet):
    cal = pose[-1]
    a,b,c = (replace(v,capture_ms=340) for v in packet.views)
    missing = Feature("thumb","missing")
    ctrl = SemanticPolicy("cross",42,cal)
    assert "thumb" in ctrl.observe_packet(Packet(360,(change(a,missing),b,c)))
    assert not ctrl.ready and ctrl.visual.stamp==340
    p = Packet(360,(a,change(b,missing),change(c,missing)))
    assert "thumb" not in triangulate(p,cal)
    assert feature("index",np.zeros((11,2)),np.random.default_rng()).center_px is None
    ctrl.observe_packet(packet)
    assert ctrl.visual.fault=="order"


def test_optical_profile():
    from openhand_rl.semantic_trial import Pipeline
    from openhand_rl.semantic_optics import outline
    plant,_ = bench(20309001,42,.675)
    m,d = plant.model,plant.data
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    pipe = Pipeline(m,d,opt,"direct",42,"minus")
    assert pipe.cal[0].origin_m!=pipe.provider.cals[0].origin_m
    p = Packet(20,pipe.capture(None,d,opt,0))
    assert validate(p,None) is None
    assert len(pipe.optics.samples[0][1])==3
    xy = np.column_stack((np.arange(12),np.arange(12)))
    assert outline(xy)["axis_deg"]==45
    assert outline(xy[:4])["status"]=="missing"
    block = np.array([[0.,0.],[-10.,0.]])
    assert len(pipe.optics.mask(block,2))==1
    assert len(pipe.optics.mask(block,0))==2


def test_semantic_schedule(pose):
    from openhand_rl.semantic_control import SemanticEight
    for cls,beat in [(SemanticPolicy,.9),(SemanticEight,.8)]:
        ctrl = cls("scale",42,pose[-1])
        assert np.allclose(np.diff([c.on for c in ctrl.task]),beat)
        assert len(ctrl.command(0))==18


def test_precontact_gate_and_latency(pose,packet):
    from openhand_rl.semantic_guard import Guard
    ctrl = Guard("scale",42,pose[-1])
    ctrl.observe_packet(replace(packet,receipt_ms=40))
    assert ctrl.lag
    ctrl.ready.add(60)
    ctrl.visual.last = 450
    ctrl.command(451)
    assert ctrl.visual.fault=="late_gate"
    assert ctrl.abort==pytest.approx(.451)


def test_abort_audit():
    from openhand_rl.semantic_phase import audit
    trial = dict(abort=.54,passed=False,late_contacts=[],faults=["identity","sequence"],
                 contacts=[[949,1128]],events=[])
    assert audit(trial)
    assert not audit(dict(trial,events=[dict(type="key_on",time_s=.546)]))
    assert not audit(dict(trial,contacts=[[1081,1128]]))
    assert not audit(dict(trial,faults=["drive"]))
    assert not audit(dict(trial,late_contacts=[1]))


def test_nonmonotonic_braking():
    from openhand_rl.brake_report import intervals
    rows = [dict(detect_ms=i,clean=c) for i,c in enumerate([True,True,False,True,False])]
    assert intervals(rows,"clean")==[[0,1],[3,3]]


def test_branch_isolation():
    from openhand_rl.semantic_braking import branch,LimitedDrive,FIXTURES
    from openhand_rl.semantic_brake_control import Brake
    from openhand_rl.semantic_trial import Pipeline
    p,_ = bench(20310100,42,.675,support=FIXTURES["reference"].mount)
    m,d = p.model,p.data
    pipe = Pipeline(m,d,mj.MjvOption(),"direct",20310100)
    ctrl = Brake("scale",42,pipe.cal,"fast")
    motor = LimitedDrive(m,d,42,.675)
    q = d.qpos.copy()
    a = branch(p,motor,ctrl,0,60,"thumb",10)
    b = branch(p,motor,ctrl,0,60,"thumb",10)
    assert a==b and ctrl.abort is None and ctrl.visual.fault is None
    assert np.array_equal(q,d.qpos) and d.time==0 and motor.step==0
    assert not p.events and not any(p._pressed.values())


def test_brake_is_local(pose):
    from openhand_rl.semantic_brake_control import Brake
    def response(kind,ms):
        ctrl = Brake("scale",42,pose[-1],kind)
        ctrl.visual.last = ms-1
        ctrl.ready.add(60 if ms<1000 else 62)
        ctrl.command(ms-1)
        ctrl.visual.fault = "identity"
        ctrl.command(ms)
        return ctrl.command(ms+10)
    assert not np.allclose(response("original",520),response("thumb14",520))
    for ms in (580,1400):
        np.testing.assert_array_equal(response("original",ms),response("thumb14",ms))


@pytest.mark.parametrize("design",["stock","dashpot","firm","rotor","soft"])
def test_passive_hardware(design):
    from openhand_rl.semantic_passive import hardware,Meter
    cfg = hardware("reference",design)
    p,_ = bench(20310100,42,.675,support=cfg.mount)
    m,d = p.model,p.data
    assert m.nu==18 and m.ntendon==44 and not m.body_gravcomp.any()
    assert np.allclose(m.actuator_ctrlrange,[-.675,.675])
    for name in ("thumb","index"):
        meter = Meter(m,name)
        assert np.allclose(meter.inertia,6e-6+cfg.inertia)
        assert np.allclose(meter.damping[:-1],.00006+cfg.extra_b)
        assert meter.damping[-1]==cfg.pad_c
        assert m.joint(name+"_compression").stiffness[0]==cfg.pad_k
        d.qvel[meter.v] = 1.
        meter.sample(d)
        assert np.allclose(meter.heat,.5*meter.damping)
    assert m.joint("little_compression").stiffness[0]==800


def test_passive_retains_fixture_geometry():
    from openhand_rl.semantic_passive import hardware
    from openhand_rl.reduced18_nine_screen import FIXTURES
    for name in ("reference","stackLo","stackHi"):
        cfg = hardware(name,"stock")
        assert cfg.yaw==FIXTURES[name].yaw
        a,_ = bench(20310100,42,.675,support=cfg.mount)
        b,_ = bench(20310100,42,.675,support=FIXTURES[name].mount)
        for attr in ("dof_damping","dof_armature","jnt_stiffness","tendon_stiffness",
                     "wrap_prm","tendon_lengthspring","geom_size"):
            np.testing.assert_array_equal(getattr(a.model,attr),getattr(b.model,attr))


@pytest.mark.parametrize("design",["polymer","composite","aluminum","balanced","fingers","preload","rate","tuned","combined"])
def test_mass_screen(design):
    from openhand_rl.semantic_mass import Mass,VARIANTS,tube
    for seed in [20310200,20310201]:
        cfg = Mass("reference",**VARIANTS[design])
        a,_ = bench(seed,42,.675,support=cfg.mount)
        b,_ = bench(seed,42,.675,support=Mass("reference").mount)
        m,base = a.model,b.model
        assert m.nu==18 and m.ntendon==44 and not m.body_gravcomp.any()
        assert np.array_equal(m.geom_size,base.geom_size)
        if cfg.density:
            mass,diag = tube(cfg.density)
            for name in ("yaw","elbow_hinge"):
                i = m.joint(name).bodyid[0]
                assert m.body_mass[i]==pytest.approx(mass)
                np.testing.assert_allclose(sorted(m.body_inertia[i]),sorted(diag))
        for i in range(m.ntendon):
            hand = i<22
            assert m.tendon_stiffness[i]==pytest.approx(base.tendon_stiffness[i]*(cfg.rate if hand else 1.))
            preload = m.tendon_stiffness[i]*m.tendon_lengthspring[i,1]
            expected = base.tendon_stiffness[i]*base.tendon_lengthspring[i,1]
            assert preload==pytest.approx(expected*(cfg.preload if hand else 1.))
        for name in ("index","thumb","little"):
            i = m.geom(name+"_bone1").bodyid[0]
            np.testing.assert_allclose(m.body_inertia[i],base.body_inertia[i]*cfg.link)
        if seed==20310200:
            refs = m.qpos_spring.copy()
        else:
            np.testing.assert_allclose(m.qpos_spring,refs)


@pytest.mark.parametrize("design",["ideal","0","10","sheave","trim"])
def test_m17_path(design):
    from openhand_rl.route_screen import fixture
    from openhand_rl.semantic_route import Trace
    from openhand_rl.route_bench import survey
    p,_ = bench(20310300,42,.675,support=fixture(design,"reference").mount)
    m,d = p.model,p.data
    assert (m.nu,m.ntendon)==(18,44)
    trace = Trace(m)
    trace.before(d)
    trace.sample(d)
    np.testing.assert_allclose(trace.rows[0][2:4],[2.5,2.5])
    assert m.tendon_num[trace.ids[0]]==(2 if design=="ideal" else 9)
    s = survey(m)
    for axis,r in [("wrist_pitch",5),("wrist",-12)]:
        np.testing.assert_allclose(s[axis][10][3:],[r,-r],atol=1e-7)
    for key in trace.columns:
        # Check the measured Jacobian against independent centered differences.
        j = m.joint(key).qposadr[0]
        lengths = []
        for angle in [-1e-6,1e-6]:
            mj.mj_resetData(m,d)
            d.qpos[j] = angle
            mj.mj_forward(m,d)
            lengths.append(d.ten_length[trace.ids])
        np.testing.assert_allclose((lengths[1]-lengths[0])*5e8,s[key][10][3:],atol=1e-5)
    if design in ("sheave","trim"):
        np.testing.assert_allclose(s["elbow_hinge"][-1][1:],[3,3,6,6],atol=1e-6)
    if design=="0":
        np.testing.assert_allclose(s["elbow_hinge"][-1][1:],[0,0,0,0],atol=1e-6)


@pytest.mark.parametrize("name",["bowden","fitted","fittedrough","pair"])
def test_bowden_core(name):
    from openhand_rl.route_screen import fixture
    cfg = fixture(name,"reference")
    p,_ = bench(20310300,42,.675,support=cfg.mount)
    m,d = p.model,p.data
    assert m.nu==18 and m.ntendon==44+cfg.extra and not m.body_gravcomp.any()
    for axis in cfg.axes:
        for suffix in ("pull","return"):
            x = axis+"_"+suffix
            i,j = [m.tendon(k).id for k in ("in_"+x,x)]
            s = m.joint("core_"+x)
            assert s.id not in m.actuator_trnid[:,0]
            assert m.dof_frictionloss[s.dofadr[0]]>0
            k = m.tendon_stiffness[[i,j]]
            np.testing.assert_allclose(-k*m.tendon_lengthspring[[i,j],1],
                                       2.5 if axis=="wrist_pitch" else 4.8)
            assert 1/k[1]==pytest.approx(1/k[0]+1/cfg.housing_k)
            mj.mj_resetData(m,d)
            d.qpos[s.qposadr[0]] = .0001
            mj.mj_forward(m,d)
            np.testing.assert_allclose(d.ten_length[[i,j]],[-.0001,.0001],atol=1e-12)
            mj.mj_resetData(m,d)
            d.joint("elbow_hinge").qpos[0] = .1
            mj.mj_forward(m,d)
            assert d.ten_length[i]==pytest.approx(-.1*cfg.liner_clearance*
                                                  cfg.bends(axis,suffix)["elbow_hinge"])


def test_bowden_cad_derivatives():
    from openhand_rl.bowden_layout import derivatives
    from openhand_rl.route_screen import fixture
    cfg = fixture("fitted","reference")
    for side,values in zip(("pull","return"),derivatives(),strict=True):
        np.testing.assert_allclose(list(cfg.bends("wrist_pitch",side).values()),values,atol=.000006)


def test_cassette_gate_is_visual(pose,packet):
    from openhand_rl.semantic_cable_guard import CableGuard
    for v,expected in [(-24.,True),(-18.,False)]:
        ctrl = CableGuard("scale",42,pose[-1])
        # Check the closed gate without adding artificial 3D support.
        views = tuple(replace(a,capture_ms=1360,features=(
            replace(a.features[0],center_px=(a.features[0].center_px[0],v)),*a.features[1:]))
            for a in packet.views)
        xyz = ctrl.observe_packet(Packet(1380,views))
        assert ctrl.slow_index==("index" in xyz and expected)
        assert 62 not in ctrl.ready
        ctrl.observe_packet(Packet(1380,views))
        assert ctrl.visual.fault


def test_cassette_loss_latched(pose):
    from openhand_rl.semantic_cable_guard import CableGuard
    for ms in (540,1400,3180):
        ctrl = CableGuard("scale",42,pose[-1])
        ctrl.visual.last = ms-1
        ctrl.visual.fault = "identity"
        for t in range(ms,ms+200):
            out = ctrl.command(t)
            assert out.shape==(18,) and np.max(abs(out))<=.675
            assert ctrl.abort==pytest.approx(ms*.001)


def test_cassette_differential_loads():
    from openhand_rl.cassette_audit import loads
    columns = ["index_flex_"+s+"_"+c for c in ("in_N","out_N","housing_mm")
               for s in ("pull","return")]
    out = loads(dict(columns=columns,trace=[[6,4,5.8,4.2,.5,.3]]),"index_flex")
    assert out["peak_motor_cable_mNm"]==10
    assert out["peak_parallel_load_N"]==10
    assert out["joint_cable_mNm"]==pytest.approx([24,12,4.8])
    assert out["max_differential_compression_mm"]==pytest.approx(.2)


def test_index_pulse_requires_permission_and_visual_lag(pose):
    from openhand_rl.semantic_cable_guard import CableGuard
    ctrl = CableGuard("scale",42,pose[-1])
    t = ctrl.task[4].on-.06
    base = ctrl.prepare(t)
    ctrl.slow_index = True
    np.testing.assert_allclose(ctrl.prepare(t),base)
    ctrl.ready.add(67)
    modified = ctrl.prepare(t)
    ctrl.slow_index = False
    assert modified[0]-ctrl.prepare(t)[0]==pytest.approx(-.032)

def test_m1_reel_changes_proximal_only():
    from openhand_rl.route_screen import fixture
    import xml.etree.ElementTree as ET
    for shape,radius in [("reel_5_1_stock",5.),("reel_4.4_1_stop25",4.4)]:
        def verify(xml):
            text = fixture(shape,"reference").mount(xml)
            root = ET.fromstring(text)
            for suffix,sign in [("pull",1),("return",-1)]:
                prox = root.find(f"./tendon/fixed[@name='in_index_flex_{suffix}']")
                distal = root.find(f"./tendon/fixed[@name='index_flex_{suffix}']")
                assert float(prox[0].get("coef"))==pytest.approx(sign*radius*.001)
                assert [float(j.get("coef")) for j in distal][1:]==pytest.approx(
                    -sign*np.array([.015,.0075,.003]))
            return text
        plant,_ = bench(20311001,42,.675,support=verify)
        assert plant.model.nu==18


def test_reel_no_unpermitted_pulse_and_latched_fade(pose):
    from openhand_rl.semantic_reel import ReelGuard
    a,b = [ReelGuard("scale",42,pose[-1],4.4,k) for k in ("stock","stop25")]
    t = 1.40
    np.testing.assert_allclose(a.prepare(t),b.prepare(t))
    for c in (a,b):
        c.ready.add(62)
    assert b.prepare(t)[0]-a.prepare(t)[0]==pytest.approx(-.025)
    b.visual.last = 1400
    prev = b.command(1400)
    b.visual.fault = "identity"
    assert b.command(1401)[0]==pytest.approx(prev[0])
    assert b.command(1429)[0]==pytest.approx(.88*b.retract[0])
    assert b.abort==pytest.approx(1.401)

def test_independent_current_caps(pose):
    from openhand_rl.reduced18_margin_model import LimitedDrive
    m = pose[0]
    d = mj.MjData(m)
    drive = LimitedDrive(m,d,42,.675)
    drive.axis_caps[:] = .5
    drive.axis_caps[[0,10,17]] = .675
    for sign in (-1,1):
        drive.apply(np.full(18,sign*.64))
        expected = np.full(18,.5)
        expected[[0,10,17]] = .64
        np.testing.assert_allclose(d.ctrl,sign*expected)
    assert drive.step==2


def test_g4_preparation_does_not_grant_permission(pose):
    from openhand_rl.semantic_reel import ReelGuard
    a,b = [ReelGuard("scale",42,pose[-1],4.4,k) for k in ("trim25","lateral")]
    diff = b.prepare(3.8)-a.prepare(3.8)
    assert np.flatnonzero(diff).tolist()==[1]
    assert diff[1]==pytest.approx(.005)
    assert not b.ready
    np.testing.assert_allclose(b.prepare(4.15),a.prepare(4.15))

def test_seeded_jitter_uses_actual_receipts():
    from openhand_rl.axis_faults import cases
    from openhand_rl.reduced18_nine_screen import latency
    f = latency("jitter",20311212,3.25)
    receipts = {t+f(t) for t in range(0,7000,20)}
    drops = list(cases(20311212))
    assert len(set(drops))==16
    for i,(stamp,digit) in enumerate(drops):
        assert stamp in receipts and 0<550+900*(i//2)-stamp<70
        assert digit==("thumb","index","middle","thumb","index","middle","ring","little")[i//2]


def test_rollback_retains_latch_and_unwinds_support(pose):
    from openhand_rl.semantic_rollback import Rollback
    ctrl = Rollback("scale",42,pose[-1],4.4)
    ctrl.variant_name = "rollback"
    ctrl.visual.last = 3239
    ctrl.ready.add(65)
    previous = ctrl.command(3239)
    ctrl.visual.fault = "identity"
    np.testing.assert_allclose(ctrl.command(3240),previous)
    for ms in range(3241,3441):
        cmd = ctrl.command(ms)
        assert abs(cmd).max()<=.675
        assert ctrl.abort==pytest.approx(3.24)
    np.testing.assert_allclose(cmd[[9,10,12,14,16]],[-.024,-.180,0.,0.,0.])


@pytest.mark.parametrize("rate",[.9,1.,1.1])
def test_rollback_energy_matches_native_lines(rate):
    from openhand_rl.semantic_rollback import Energy
    from openhand_rl.route_screen import fixture
    h = fixture("rollback_"+str(rate),"reference")
    plant,_ = bench(20311300,42,.675,support=h.mount)
    e = Energy(plant)
    m,d = plant.model,plant.data
    d.joint("thumb_abduction").qpos[0] = .25
    mj.mj_forward(m,d)
    e.before(6480)
    x = np.maximum(d.ten_length[e.lines]-m.tendon_lengthspring[e.lines,1],0.)
    assert e.rows[0]["line_mJ"]==pytest.approx(500*np.dot(x*x,m.tendon_stiffness[e.lines]))
    np.testing.assert_allclose(-m.tendon_lengthspring[e.lines,1]*m.tendon_stiffness[e.lines],
                               [3.,3.,3.,3.,4.5,4.5])


def test_ease_only_changes_permitted_g4_approach(pose):
    from openhand_rl.semantic_settle import Settle
    a,b = [Settle("scale",42,pose[-1],4.4,k) for k in ("settle","ease")]
    for ctrl in (a,b):
        ctrl.visual.last = 4085
    np.testing.assert_allclose(a.command(4085),b.command(4085))
    for ctrl in (a,b):
        ctrl.ready.add(67)
    diff = b.command(4085)-a.command(4085)
    assert np.flatnonzero(diff).tolist()==[0]
    assert diff[0]==pytest.approx(-.0176)
    np.testing.assert_allclose(a.prepare(4.15),b.prepare(4.15))
    assert a.variant_name==b.variant_name=="rollback2"


def test_index_energy_and_gap_at_rest():
    from openhand_rl.route_screen import fixture
    from openhand_rl.settle_trace import ApproachTrace
    p,_ = bench(20311400,42,.675,support=fixture("ease","reference").mount)
    trace = ApproachTrace(p)
    trace.before(7800)
    p.step()
    trace.after(7800)
    row = trace.rows[0]
    assert row["line_mJ"]>0
    assert row["differential_mJ"]==pytest.approx(0.,abs=1e-8)
    assert row["gap_mm"]>0 and row["force_N"]==0
    assert row["closing_mm_s"] is None


def test_optional_skin_delay_and_sampling_phase():
    from openhand_rl.settle_report import skin
    rows = [{"ms":t*.5,"force_N":v} for t,v in enumerate((.31,0.,4.5,.36))]
    assert list(skin(rows,0))==[(2.,16),(3.,200)]
    assert list(skin(rows,1))==[(2.5,0),(3.5,18)]


@pytest.mark.parametrize("name,turns",[("easeLoose",-.25),("easeTight",.25)])
def test_common_adjuster_travel(name,turns):
    from openhand_rl.route_screen import fixture
    p,cfg = bench(20311301,42,.675,support=fixture(name,"stackHi").mount)
    m = p.model
    delta = .00075*turns/(1/cfg["stiffness"]+1/12000.)
    for prefix in ("in_",""):
        for suffix in ("pull","return"):
            j = m.tendon(prefix+"index_flex_"+suffix).id
            preload = -m.tendon_stiffness[j]*m.tendon_lengthspring[j,1]
            assert preload==pytest.approx(4.8+delta)
    assert m.nu==18


def test_dfhold_requires_d4_permission_and_uses_optical_lag(pose):
    from openhand_rl.semantic_settle import Settle
    a,b = [Settle("scale",42,pose[-1],4.4,k) for k in ("ease","dfhold")]
    np.testing.assert_allclose(a.prepare(1.381),b.prepare(1.381))
    for ctrl in (a,b):
        ctrl.visual.last = 1381
        ctrl.ready.add(62)
    assert b.command(1381)[0]-a.command(1381)[0]==pytest.approx(-.02112)
    for ctrl in (a,b):
        ctrl.visual.last = 1434
    assert b.command(1434)[0]-a.command(1434)[0]==pytest.approx(.022)
    np.testing.assert_allclose(a.prepare(3.05),b.prepare(3.05))
    a.lag = b.lag = .5
    delta = b.prepare(3.05)-a.prepare(3.05)
    assert np.flatnonzero(delta).tolist()==[8]
    assert delta[8]==pytest.approx(-.003)
    assert 65 not in b.ready


def test_dfmix_advance_is_gated_and_preserves_release(pose):
    from openhand_rl.semantic_settle import Settle
    a,b = [Settle("scale",42,pose[-1],4.4,k) for k in ("dfhold","dfmix")]
    for t in (1.317,1.381,1.435):
        np.testing.assert_allclose(a.prepare(t),b.prepare(t))
    for ctrl in (a,b):
        ctrl.ready.add(62)
        ctrl.visual.last = 1317
    assert b.command(1317)[0]>a.command(1317)[0]
    for ctrl in (a,b):
        ctrl.visual.last = 1435
    assert b.command(1435)[0]-a.command(1435)[0]==pytest.approx(.035*.88)
    np.testing.assert_allclose(a.prepare(1.52),b.prepare(1.52))
    assert a.variant_name==b.variant_name=="rollback2"


@pytest.mark.parametrize("stamp",[543,580,3195,3240,3360,4100,4141,4180,4260])
def test_staged_stop_latches_and_preserves_dfmix_before_loss(pose,stamp):
    from openhand_rl.semantic_stop import StagedStop
    a,b = [StagedStop("scale",42,pose[-1],4.4,k) for k in ("observe","stage2")]
    for ctrl in (a,b):
        ctrl.ready.update((60,65,67))
        ctrl.slow_index = True
        ctrl.visual.last = stamp-1
    np.testing.assert_array_equal(a.command(stamp-1),b.command(stamp-1))
    for ctrl in (a,b):
        ctrl.visual.fault = "identity"
    for t in range(stamp,stamp+201):
        base,cmd = a.command(t),b.command(t)
        assert b.abort==pytest.approx(stamp*.001)
        assert np.isfinite(cmd).all() and max(abs(cmd))<=.675
        if stamp in (543,3195,3240,3360,4100):
            np.testing.assert_array_equal(base,cmd)
        if stamp==4141:
            assert cmd[0]<=base[0]
            np.testing.assert_array_equal(base[1:],cmd[1:])


def test_stop_screen_distinct_real_receipts():
    from openhand_rl.stop_screen import cases
    from openhand_rl.reduced18_nine_screen import latency
    schedule = latency("jitter",20311600,3.25)
    valid = {t+schedule(t) for t in range(0,5000,20)}
    drops = list(cases(20311600,"jitter",[-50,-10,30,110]))
    assert len(set(drops))==12
    assert all(t in valid for t,_ in drops)
    assert [d for _,d in drops]==["thumb"]*8+["index"]*4


@pytest.mark.parametrize("variant",["fade50","fade60"])
def test_g4_fade_only_changes_m1_after_latch(pose,variant):
    from openhand_rl.semantic_stop import StagedStop
    a,b = [StagedStop("scale",42,pose[-1],4.4,k) for k in ("stage2",variant)]
    for ctrl in (a,b):
        ctrl.ready.add(67)
        ctrl.slow_index = True
        ctrl.visual.last = 4119
    np.testing.assert_array_equal(a.command(4119),b.command(4119))
    for ctrl in (a,b):
        ctrl.visual.fault = "identity"
    np.testing.assert_array_equal(a.command(4120),b.command(4120))
    x,y = a.command(4150),b.command(4150)
    assert y[0]<x[0]
    np.testing.assert_array_equal(x[1:],y[1:])
    np.testing.assert_array_equal(a.command(4270),b.command(4270))

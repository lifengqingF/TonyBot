"""Independent scoring of real weighted-key contacts on the full motor rig."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import mujoco as mj
import numpy as np
from .reduced18_full import DIGITS,camera,layout

from .reduced18_drive import DT
from .reduced18_sight import detect

from .reduced18_train import sources,digest


from .reduced18_octave import corrupt
from .reduced18_margin_model import SectorPolicy,LimitedDrive,bench,schedule
from .reduced18_drive import KT,MAX_I,P,MOTORS


def after_release(events,contacts):
    """Audit every registered release, including an interrupted sequence."""
    late = []
    for e in events:
        if e["type"]!="key_off":
            continue
        prefix = f"piano_key_{e['midi']}_"
        for start,end,a,b in contacts:
            if b.startswith(prefix) and end*DT>e["time_s"]+1e-9:
                late.append(dict(midi=e["midi"],off=e["time_s"],start=start*DT,
                                 end=end*DT,geom=a,kind="new" if start*DT>e["time_s"]+1e-9 else "continued"))
    return late


def trial(seed,mode,beat,radius,cap,fault=None,loss=None,profile='original',fixture=None,delay=20,dual=False,rig=None,lead=False,spacing=False,semantic=None,optical=None,guard=False,drop=None,braking=None,routing=False,axis_caps=None,inner=None,interlock=None,seat=None,wave=None,posture=None,rail=False,piece=None,survey_z_mm=0,diagnostic=None,d5_g=None,impact=False,meter=None,fairlead=False,reversal=False):
    from .reduced18_sector_balance import passive
    support = passive if profile!="original" else None
    if fixture:
        if profile not in ("clearance","spread","capture","approach","screen"):
            raise ValueError("tolerances require the passive clearance profile")
        support = fixture.mount
    if seat:
        from .reduced18_thumb_return import mount,trim,Trace as ReturnTrace
        if not interlock or interlock[0]!="relief":
            raise ValueError("return screen requires relief")
        base = support
        support = lambda xml: mount(base(xml),seat)
    if rail:
        from .reduced18_case_boundary import enclose,BOXES
        inner_mount = support
        support = lambda xml: enclose(inner_mount(xml))
    if fairlead in ("pair","mass"):
        from . import exit_bridge
        before_exit = support
        support = lambda xml: exit_bridge.mount(before_exit(xml))
    if meter is not None:
        if not impact or not rail or inner!="ssi":
            raise ValueError("meter requires SSI impact fixture")
        from .pad_meter import Meter, recessed
        if meter=="gap":
            main_mount = support
            support = lambda xml: recessed(main_mount(xml))
        elif meter not in ("normal","loose","rough","withdraw","partial"):
            raise ValueError("unknown bench")
    backing_test = bool(piece and piece.get("backing_test"))
    if backing_test:
        from .index_coupon import backing
        bare_pad = support
        support = lambda xml: backing(bare_pad(xml))
    duet = piece and piece.get("policy")=="duet"
    left = bool(piece and piece.get("mirror"))
    if left:
        from .hand_mirror import drill,canonical_rays,currents
        if not (duet and piece["segment"] in ("phrase","chord","line","lh17","lh1","lh12","lhA","lhB","lhAB","lhCC") and semantic=="direct" and not optical and rail and piece.get("centered")):
            raise ValueError("unsupported mirror drill")
    if piece:
        from .semantic_candeur import keyboard,Opening,plan,release_audit
        if not (semantic and beat==900 and inner=="ssi" and not wave and not braking):
            raise ValueError("invalid score bench")
        if duet:
            from .candeur_duet import Duet as Opening,plan,audit as audit_duet
            if piece.get("segment") in ("bridge","complete"):
                from .candeur_bridge import Bridge as Opening,plan
        p,config = keyboard(seed,radius,cap,support,piece,d5_g=d5_g)
    else:
        p,config = bench(seed,radius,cap,support=support)
    if rail:
        config["assumed_boundary_mm"] = BOXES
    if support:
        config.update(profile=profile,branches=p.model.ntendon)
        if p.model.ntendon!=44+int(backing_test)+getattr(fixture,"extra",0) or p.model.nu!=18 or p.model.body_gravcomp.any():
            raise ValueError("unexpected coupled rig")
    m,d = p.model,p.data
    if fairlead:
        if not meter or not routing:
            raise ValueError("needs meter and routed M1")
        from .fairlead import install, measure
        config["beam"] = install(m)
        if fairlead in ("pair","compliance"):
            from . import exit_bridge
            config["outlet"] = exit_bridge.install(m)
    reverse = None
    if reversal:
        from .reverse_screen import Reversal
        if not meter or fairlead or meter not in ("normal","partial","loose","rough"):
            raise ValueError("unloaded diagnostics only")
        reverse = Reversal(seed,reversal=='small')
        tip = m.geom("index_pad").id
        keys = np.array(list(p.key_geoms))
        nearest = [.1,None,None]
    pad_meter = Meter(m,seed) if meter is not None and not reverse else None
    watch = None
    if duet and piece["segment"]=="lhCC":
        from .candeur_fan import WATCH
        watch = WATCH.get(piece["shape"])
        if watch:
            for side in ("pull","return"):
                j = m.tendon("little_flex_"+side).id
                k = m.tendon_stiffness[j]
                if abs(m.tendon_lengthspring[j,1]*k+4.8)>1e-5:
                    raise ValueError("unknown M7 preload")
                m.tendon_lengthspring[j,1] = -watch[1]/k
            config["release_study"] = dict(gap_s=watch[0],preload_N=watch[1],k_N_m=float(k))
    if duet and "pad_percent" in piece:
        config["pad_stiffness_N_m"] = {}
        for name in DIGITS:
            j = m.joint(name+"_compression").id
            m.jnt_stiffness[j] *= piece["pad_percent"]/100
            config["pad_stiffness_N_m"][name] = float(m.jnt_stiffness[j])
    survey = None
    if piece and "setback_mm" in piece:
        from .candeur_install import Survey
        survey = Survey(m,rail)
    if fixture:
        config["fixture"] = asdict(fixture)
        yaw_q = m.joint("yaw").qposadr[0]
        rotor_q = m.joint("shoulder_yaw").qposadr[0]
        samples = []
    if routing:
        from .semantic_route import Trace
        if getattr(fixture,"extra",0):
            from .semantic_bowden import HousingTrace
            from .semantic_reel import Reel,ReelTrace
            route_trace = (ReelTrace if isinstance(fixture,Reel) else HousingTrace)(m,fixture)
        else:
            route_trace = Trace(m)
    from .semantic_settle import PROFILES
    from .semantic_stop import STOPS,StagedStop
    stop_trace = None
    if getattr(fixture,"shape","") in STOPS and drop and not (duet and piece["segment"]=="entry13"):
        from .stop_trace import Window
        stop_trace = Window(p,drop[0])
    approach = None
    if getattr(fixture,"shape","") in ("settle","ease","fill","blend",*PROFILES):
        from .settle_trace import ApproachTrace
        approach = ApproachTrace(p)
        d4 = ApproachTrace(p,62)
    if wave:
        from .settle_trace import ApproachTrace
        if seat!="stock" or fixture.shape!="stage2" or beat!=900:
            raise ValueError("touch needs stock stage2")
        touch_index = ApproachTrace(p)
        index_rows = []
        hand_rows = []
        pair_ids = [m.tendon(name+"_"+side).id for name in MOTORS[8:10]
                    for side in ("pull","return")]
        line_k = m.tendon_stiffness[pair_ids]
        config["wave"] = wave
    energy = None
    if getattr(fixture,"shape","").startswith("rollback"):
        from .semantic_rollback import Energy
        energy = Energy(p)
    cam = camera(m)
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    if backing_test:
        from .index_coupon import pad_drive
        drive = pad_drive(m,d,radius,cap,LimitedDrive)
        config["audited_branches"] = len(drive.tensions())
    else:
        drive = LimitedDrive(m,d,radius,cap)
    foc = None
    if inner is not None:
        from .reduced18_local_foc import LocalFOC
        if axis_caps is None or not semantic:
            raise ValueError("FOC screen requires explicit axis caps and semantic observations")
        foc = LocalFOC(inner,seed)
        foc.previous = foc.prev2 = d.qpos[drive.q].copy()
    if interlock:
        from .reduced18_group_trip import Interlock,Audit
        from dataclasses import replace
        link,motor,start = interlock
        if inner!="ssi" or motor not in (1,11) or start<0 or start>7000:
            raise ValueError(interlock)
        if start:
            foc.spec = replace(foc.spec,motor=motor,start_ms=start,fault="crc",bad_frames=8)
        if posture:
            if not wave or link!="relief":
                raise ValueError("unload requires relief and wave")
            config["posture"] = posture
            unload_rows = []
        supervisor,audit = Interlock(link,posture),Audit()
        if seat:
            thumb_return = ReturnTrace(drive,seat)
    if axis_caps is not None:
        limits = np.asarray(axis_caps,dtype=float)
        if limits.shape!=(18,) or not np.all((limits>0)&(limits<=cap)):
            raise ValueError("invalid axis caps")
        drive.axis_caps[:] = limits
        config["axis_caps_A"] = limits.tolist()
    request_peaks = np.zeros(m.nu)
    over_steps = np.zeros(m.nu,dtype=int)
    sum2 = np.zeros(m.nu)
    if profile in ("nine","screen"):
        from .reduced18_nine import Nine
        if (beat!=900 and not (spacing and profile=="screen" and beat==800)) or radius!=42:
            raise ValueError("nine is a 900 ms sector-only development profile")
        if profile=="screen":
            from .reduced18_nine_screen import Screen,latency
            if spacing:
                if beat==800:
                    from .reduced18_eight import Eight as Spacing
                else:
                    from .reduced18_spacing import Spacing
                ctrl = Spacing(mode,radius)
                config.update(lead=beat==900,spacing=True)
            elif lead:
                from .reduced18_install import Lead
                ctrl = Lead(mode,radius)
                config["lead"] = True
            else:
                ctrl = Screen(mode,radius)
        else:
            ctrl = Nine(mode,radius)
    else:
        ctrl = SectorPolicy(mode,beat,radius)
    if profile=="clearance":
        from .reduced18_clearance import ClearancePolicy
        ctrl = ClearancePolicy(mode,beat,radius)
    if profile=="spread":
        from .reduced18_spread import SpreadPolicy
        ctrl = SpreadPolicy(mode,beat,radius)
    if profile in ("capture","approach"):
        from .reduced18_capture import CapturePolicy,ApproachPolicy
        ctrl = (ApproachPolicy if profile=="approach" else CapturePolicy)(mode,beat,radius)
    if profile!="screen" and delay not in (20,40):
        raise ValueError("expected 20 or 40 ms camera latency")
    if delay!=20 or profile in ("capture","approach"):
        config["delay_ms"] = delay
    task = ctrl.task if profile in ("nine","screen") else schedule(mode,beat)
    if piece:
        task = plan(piece)
    f4 = 0. if piece else next(c.on for c in task if c.midi==65)
    amps = np.zeros(m.nu)
    volts = np.zeros(m.nu)
    excursions = np.zeros(m.nu)
    clipped = 0
    end = task[-1].on+.70+(task[-1].hold if duet else 0.)
    if duet and piece["segment"] in ("entry13","bar13","index13","hold13"):
        end = max(c.on+c.hold for c in task)+.70
    if left and piece["segment"]=="lh17":
        end = task[-1].on+7.2  # include the entire second-ending rest
    if piece and task[-1].midi==67 and len(task)+8*(piece["start"]-1) in (61,122):
        end = task[-1].on+3.6  # last quarter plus quarter rest, detached release unchanged
    e4 = next((c.on for c in task if c.midi==64),None)
    need_under = e4 is not None and any(c.midi==65 for c in task)
    geoms = [[m.geom(n+"_pad").id]+[m.geom(n+f"_bone{j}").id for j in range(3)] for n in DIGITS]
    pairs = [(a,b) for j,g in enumerate(geoms) for h in geoms[:j] for a in g for b in h]
    if spacing:
        if not dual or profile!="screen":
            raise ValueError("spacing requires a dual-view screen")
        groups = [(DIGITS[j]+"-"+DIGITS[k],[(a,b) for a in geoms[j] for b in geoms[k]])
                  for j in range(len(geoms)) for k in range(j)]
        minima = {name:(1.,0,0,0) for name,_ in groups}
    clearance = (1.,0,0,0)
    close = (1.,0,0,0)
    thumb_index = [(a,b) for a in geoms[-1] for b in geoms[0]]
    if profile in ("capture","approach","nine","screen"):
        small_gap = (1.,0,0,0)
        small_pairs = [(a,b) for a in geoms[2] for b in geoms[3]]
    arm = []
    arm_ids = [m.joint(j).qposadr[0] for j in ("yaw","pitch","roll","elbow_hinge","turn","wrist","dev")]
    bad,contact,track,frames = set(),[],[],[]
    peak = limit = compression = cushion = 0.
    sliders = [m.joint(n+"_compression").qposadr[0] for n in DIGITS]
    pads = {m.geom(n+"_pad").id:n for n in DIGITS}
    queue = []
    if semantic:
        from contextlib import nullcontext
        from .semantic_trial import Pipeline
        from .semantic_control import SemanticPolicy,SemanticEight,spots
        if not (semantic in ("direct","rgb") and spacing and lead and dual and beat in (800,900)
                and not rig and loss is None and fault in (None,"mixed","missing","ambiguous")):
            raise ValueError("unsupported semantic fixture")
        pipe = Pipeline(m,d,opt,semantic,seed,optical,centered=bool(piece and piece.get("centered")),
                        patch_mount=duet and piece.get("patch",{}).get("rear"))
        if left:
            from .semantic_provider import Direct
            rays = canonical_rays(pipe.cal)
            pipe.provider = Direct(m,rays,seed,groups=opt.geomgroup,noise=pipe.sigma)
            config["left_score" if piece["segment"].startswith("lh") else "mirror_drill"] = dict(polarity=[1]*18,canonical_image_flip=True,
                                          sampling_rays=[asdict(c) for c in rays])
        ctrl = (SemanticEight if beat==800 else SemanticPolicy)(mode,radius,pipe.cal)
        if braking:
            from .semantic_brake_control import Brake
            if guard or beat!=900 or mode!="scale" or braking not in ("original","fast","gentle","split","soft","thumb14","cable"):
                raise ValueError("invalid brake profile")
            if braking=="cable":
                from .semantic_cable_guard import CableGuard
                if hasattr(fixture,"mm"):
                    from .semantic_reel import ReelGuard
                    if fixture.shape in STOPS:
                        from .semantic_touch import Touch,Cadence,CADENCE
                        ctrl = (Cadence if wave in CADENCE else Touch if wave else StagedStop)(mode,radius,pipe.cal,fixture.mm,fixture.shape)
                        if wave:
                            ctrl.wave = wave
                    elif approach is not None:
                        from .semantic_settle import Settle
                        ctrl = Settle(mode,radius,pipe.cal,fixture.mm,fixture.shape)
                    elif fixture.shape.startswith("rollback"):
                        from .semantic_rollback import Rollback
                        ctrl = Rollback(mode,radius,pipe.cal,fixture.mm)
                        ctrl.variant_name = fixture.shape
                    else:
                        ctrl = ReelGuard(mode,radius,pipe.cal,fixture.mm,fixture.shape)
                else:
                    ctrl = CableGuard(mode,radius,pipe.cal)
            else:
                ctrl = Brake(mode,radius,pipe.cal,braking)
            config["braking"] = braking
        if guard:
            from .semantic_guard import Guard
            if beat!=800 or mode!="scale":
                raise ValueError("guard requires 800 ms scale")
            ctrl = Guard(mode,radius,pipe.cal)
        config.update(guard=guard,drop=drop)
        if piece:
            if survey_z_mm:
                from dataclasses import replace
                if not duet or piece["segment"]!="entry13" or survey_z_mm not in (-.35,.35):
                    raise ValueError("unsupported height survey")
                # Keep physical image rays unchanged. Misregister the entire
                # triangulation frame relative to the fixed keyboard plane.
                pipe.cal = tuple(replace(c,origin_m=(*c.origin_m[:2],c.origin_m[2]+.001*survey_z_mm))
                                 for c in pipe.cal)
                config["survey_z_mm"] = survey_z_mm
            ctrl = Opening(task,pipe.cal,piece)
        if duet:
            receiver = getattr(ctrl,"right",ctrl)
            if receiver.reference:
                from .candeur_reference import RailCamera
                pipe.rail = RailCamera(m,pipe.provider,seed,receiver.reference.frame,receiver.reference.scale,mirror=left)
                pipe.receiver = receiver
                pipe.marks = {}
        assert ctrl.task==task
        if left and not piece["segment"].startswith("lh"):
            task = drill(task)
        config["witness"] = []
    elif dual:
        from .reduced18_witness import witness,receive,survey
        if rig:
            config["rig"] = asdict(rig)
            cam.lookat[0] += rig.offset_mm*.001
            cam.elevation -= rig.tilt
            config["survey"] = survey(rig.offset_mm,rig.tilt)
        else:
            config["survey"] = survey()
        config["witness"] = []
    if profile=="screen":
        delivery = latency(delay,seed,f4)
        adjacent = (1.,0,0,0)
        neighbors = [(a,b) for a in geoms[1] for b in geoms[0]+geoms[2]]
    else:
        delivery = lambda stamp: delay
    wrist = d.site("wrist_B").xpos.copy()
    crossing = None
    pitch = []
    spans = {}
    passed_under = False
    prev = None
    landing = None
    governor = None
    from .approach_limit import Governor,PROFILES as governed
    if piece and piece.get("shape") in governed and (not impact or meter or reversal):
        raise ValueError("governed trajectories require the SSI hold bench")
    if impact and not reverse:
        if not duet or piece["segment"]!="hold13" or diagnostic is not None:
            raise ValueError("impact audit for continuous held drill only")
        from .settle_trace import ApproachTrace
        landing = ApproachTrace(p,74,unequal=fairlead)
        if piece["shape"] in governed:
            governor = Governor()
        if piece["shape"] in ("soft48","stageD","curveD","recoilD","pulseD",*governed) and not meter:
            config["pickup_ssi"] = []
        landing.start = 6600
        rotor = m.body("index_flex").inertia[2]+m.dof_armature[drive.v[0]]
        config["M1_inertia"] = float(rotor)
    calibration = None
    if duet and piece.get("patch"):
        if (diagnostic is not None or piece["segment"]!="index13" or piece["shape"]!="softD"
                or semantic!="direct" or not rail or delay not in ("20","40")):
            raise ValueError("D5 commissioning fixture only")
        from .key_patch import PaintedFront,Ramp,Corridor
        corridor = piece["patch"].get("corridor",False)
        head = piece["patch"].get("head",False)
        if head:
            from .optical_probe import Head,Controller
            imager = Head(m,pipe.provider.groups,seed+piece["patch"]["repeat"])
            from .staged_probe import TwoLoads,ShortReturn
            kind = piece["patch"].get("staged")
            calibration = (ShortReturn if kind=="short" else TwoLoads if kind else Controller)(pipe.cal)
        else:
            imager = PaintedFront(m,pipe.provider,seed+piece["patch"]["repeat"],corridor=corridor)
            calibration = Corridor(pipe.cal) if corridor else Ramp(pipe.cal)
        bad.add("commissioning")
    chain = None
    if reverse:
        end = 3.6
    if impact or calibration is not None:
        from .key_sequence import Chain
        chain = Chain(p)
    with (nullcontext() if semantic=="direct" else mj.Renderer(m,height=160,width=320)) as renderer:
        start_step = 0
        if diagnostic is not None:
            if not (duet and piece["segment"] in ("hold13","index13") and semantic=="direct"
                    and delay in ("20","40") and rail and routing and spacing and inner=="ssi"
                    and profile=="screen" and not (interlock or drop or watch or optical or left)):
                raise ValueError("unsupported offline replay")
            if diagnostic.restoring:
                start_step = diagnostic.step
                (p,d,drive,foc,ctrl,pipe,queue,request,config,survey,route_trace,samples,arm,bad,contact,track,frames,spans,peak,limit,compression,cushion,request_peaks,over_steps,sum2,amps,volts,excursions,clipped,minima,clearance,close,adjacent,small_gap,pitch) = diagnostic.restore(m,p.xml)
                m = p.model
        for i in range(start_step,round(end/DT)):
            if diagnostic is not None and i==diagnostic.step and not diagnostic.restoring:
                diagnostic.capture(m,(p,d,drive,foc,ctrl,pipe,queue,request,config,survey,route_trace,samples,arm,bad,contact,track,frames,spans,peak,limit,compression,cushion,request_peaks,over_steps,sum2,amps,volts,excursions,clipped,minima,clearance,close,adjacent,small_gap,pitch))
            t = i*DT
            # Additional evaluator-only thumb/index measurement every physics step.
            if support:
                for a,b in thumb_index:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<close[0]:
                        close = (dist,i/2,a,b)
            if profile in ("capture","approach","nine","screen"):
                for a,b in small_pairs:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<small_gap[0]:
                        small_gap = (dist,i/2,a,b)
            if profile=="screen":
                for a,b in neighbors:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<adjacent[0]:
                        adjacent = (dist,i/2,a,b)
            if i%2==0:
                ms = i//2
                if rig and rig.transport=="skew" and ms%20==19:
                    # Expose the backup one millisecond ahead of the primary.
                    cam.elevation = -63-rig.tilt
                    renderer.update_scene(d,camera=cam,scene_option=opt)
                    previous = detect(renderer.render(),ms)
                    cam.elevation = -48-rig.tilt
                _,pending,alt = queue.pop(0) if queue and queue[0][0]==ms else (None,None,None)
                if semantic and pending is not None:
                    inject = fault if ms==round(1000*f4)-150 else None
                    if drop is not None and ms==drop[0]:
                        inject = drop[1]
                    pipe.deliver(ctrl,ms,pending,inject)
                    primary = spots(pipe.samples[-1][0].views[0])
                    frames.append([ms,[[s.name,s.capture,s.u,s.v] for s in primary]])
                elif pending is not None and (loss is None or ms<round(1000*f4)+loss):
                    if fault and fault!="thumb_loss" and ms==20*round((f4-.45)*50) and len(pending)==5:
                        pending = corrupt(pending,fault)
                    if dual and alt is not None:
                        accepted = receive(ctrl,ms,pending,alt)
                        config["witness"].append([ms,accepted,[[s.name,s.capture,s.u,s.v] for s in alt]])
                    else:
                        ctrl.observe(ms,pending)
                    frames.append([ms,[[s.name,s.capture,round(s.u,2),round(s.v,2)] for s in pending]])
            if spacing:
                for group,ids in groups:
                    best = minima[group]
                    for a,b in ids:
                        dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                        if dist<best[0]:
                            best = (dist,i/2,a,b)
                    minima[group] = best
            elif dual and i%40:
                for a,b in pairs:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<clearance[0]:
                        clearance = (dist,i/2,a,b)
            if i%40==0:
                if semantic:
                    if piece:
                        from .semantic_candeur import capture_or_missing
                        packet = capture_or_missing(pipe,renderer,d,opt,ms,config)
                    else:
                        packet = pipe.capture(renderer,d,opt,ms)
                    alt = None
                else:
                    renderer.update_scene(d,camera=cam,scene_option=opt)
                    packet = detect(renderer.render(),ms)
                    if fault=="thumb_loss" and ms==round(1000*f4)+110:
                        config["mask_loss"] = [ms,[s.name for s in packet]]
                        packet = tuple(s for s in packet if s.name!="thumb")
                    alt = None
                    if dual:
                        if rig and rig.transport!="sync":
                            if len(packet)==4:
                                alt = previous if rig.transport=="skew" and ms else ()
                        else:
                            alt = witness(renderer,d,cam,opt,ms,packet,rig.tilt if rig else 0.)
                queue.append((ms+delivery(ms),packet,alt))
                for a,b in pairs:
                    dist = mj.mj_geomDistance(m,d,a,b,.1,None)
                    if dist<clearance[0]:
                        clearance = (dist,ms,a,b)
                arm.append([ms,*((d.site("wrist_B").xpos-wrist)*1000).round(3).tolist(),
                            *d.qpos[arm_ids].round(6).tolist()])
                if ms%200==0:
                    track.append([ms,layout(p),((d.site("wrist_B").xpos-wrist)*1000).round(2).tolist()])
            if i%2==0:
                request = ctrl.command(i//2)
                if governor and 6650<=ms<=6765 and 1 in ctrl.ready and not ctrl.visual.fault:
                    request = request.copy()
                    request[0] = governor.limit(ms,config["pickup_ssi"],request[0])
                if impact and piece["shape"] in ("recoilD","pulseD") and 6761<=ms<=6860:
                    from .index_approach import regulate,pulse
                    authorized = 1 in ctrl.ready and not ctrl.visual.fault
                    correction = (pulse if piece["shape"]=="pulseD" else regulate)(ms,config["pickup_ssi"],authorized)
                    request = request.copy()
                    request[0] += correction
                    config.setdefault("recoil_A",[]).append([ms,correction])
                if reverse:
                    request = reverse.command(ms,request,ctrl.visual.fault)
                if calibration is not None:
                    calibration.deliver(ms)
                    if not ctrl.visual.fault:
                        request[0] = calibration.current(ms,0 in ctrl.ready)
                    if head and 6300<=ms<=8000 and ms%4==0:
                        frame = imager.capture(d,ms)
                        if piece["patch"]["occlude"]==ms:
                            frame = ms,None
                        calibration.pending.append((ms+8,frame,float(request[0])))
                    elif not head and 6300<=ms<=8000 and ms%20==0:
                        frame = imager.capture(d,ms)
                        if piece["patch"]["occlude"]==ms:
                            frame[1][0] = None
                        calibration.pending.append((ms+int(delay),frame,float(request[0])))
                if left:
                    request = currents(request,config["left_score" if piece["segment"].startswith("lh") else "mirror_drill"]["polarity"])
                if meter=="withdraw" and ms>=6650:
                    request = request.copy()
                    request[0] = max(-.05,previous_m1-.005)
                if meter=="withdraw":
                    previous_m1 = request[0]
                if seat:
                    request = request.copy()
                    request[10] += trim(seat)
                if interlock:
                    request = supervisor.command(i*500,foc.trip_us,motor,request,d.ctrl)
            np.maximum(request_peaks,abs(request),out=request_peaks)
            over = abs(request)>drive.axis_caps+1e-10
            over_steps += over
            if np.any(over):
                bad.add("request")
            if energy is not None:
                energy.before(i)
            drive.apply(request)
            sum2 += d.ctrl**2
            clipped += int(np.any(abs(d.ctrl-request)>1e-9))
            np.maximum(amps,abs(d.ctrl),out=amps)
            np.maximum(volts,abs(KT*d.qvel[drive.v]+P["phase_resistance_ohm"]*d.ctrl),out=volts)
            np.maximum(excursions,abs(d.qpos[drive.q]),out=excursions)
            if routing:
                route_trace.before(d)
            if approach is not None:
                approach.before(i)
                d4.before(i)
            if stop_trace is not None:
                stop_trace.before(i)
            if foc is not None:
                if seat:
                    thumb_return.sample(i,d,foc)
                accepted = d.ctrl.copy()
                d.ctrl[:] = foc.apply(i,drive)
                if "pickup_ssi" in config and i%2==0 and 6500<=ms<=7900:
                    config["pickup_ssi"].append([ms,ms+3,float(foc.last_stamp),
                        round(foc.last_code*16384/(2*np.pi))%16384,
                        round(float(foc.tracked[:,0].mean()),3),float(request[0]),foc.trip_us is None])
                if reverse:
                    reverse.sample(i,foc,request)
                    # Offline only. Bounding spheres exclude distant key parts.
                    lo = np.linalg.norm(d.geom_xpos[keys]-d.geom_xpos[tip],axis=1)-m.geom_rbound[keys]-m.geom_rbound[tip]
                    for key in keys[lo<nearest[0]]:
                        dist = mj.mj_geomDistance(m,d,tip,key,.1,None)
                        if dist<nearest[0]:
                            nearest = [dist,i*.5,m.geom(key).name]
                if pad_meter is not None:
                    pad_meter.sample(i,d,foc,request)
                if calibration is not None and corridor:
                    calibration.record(i*.5,request[0],foc.tracked[:,0].mean())
                if interlock:
                    audit.sample(i*500,drive,foc)
            if wave and 3970<=i*.5<=4330:
                touch_index.before(i)
                shaft = float(d.joint("index_flex").qvel[0])
            if wave:
                thumb_note = 60 if 380<=i*.5<=740 else 65 if 3080<=i*.5<=3570 else None
                if thumb_note:
                    pre = [i*.5,p.depth_m(thumb_note)*1000,*d.qvel[drive.v[8:10]].tolist()]
            if duet and piece.get("resolution") and i==0:
                from .candeur_resolution import Replay
                replay = Replay(p)
                config["resolution"] = replay.results
            if duet and piece["segment"] in ("probe","flatE","sharpF","whiteG","entry13","bar13","index13","hold13") and i%100==0:
                from .candeur_link import record
                record(p,i*.5,config)
            if diagnostic is not None and i>=diagnostic.step:
                diagnostic.trace(i,d,request,drive,ctrl)
            if landing and 13200<=i<=13700:
                landing.before(i)
                shaft_speed = float(d.qvel[drive.v[0]])
                effective = float(d.ctrl[0])
            p.step()
            if duet and piece.get("little") and (9600<=i<=10200 or 16900<=i<=17400):
                # Forward buffers describe step start, integrated positions its end.
                gap = mj.mj_geomDistance(m,d,m.geom("little_pad").id,
                                         m.geom("piano_key_79_surface_0").id,.1,None)
                config.setdefault("g_trace",[]).append([
                    i*.5,float(request[6]),float(d.ctrl[6]),1000*gap,
                    1000*float(d.joint("little_compression").qpos[0]),
                    float(p.depth_m(79)*1000),float(p._contact[79])])
            if chain:
                chain.sample(p)
            if landing and 13200<=i<=13700:
                landing.after(i)
                landing.rows[-1].update(speed=shaft_speed,rotor_mJ=500*rotor*shaft_speed**2,
                                        requested=float(request[0]),effective=effective)
            if duet and piece.get("resolution"):
                replay.sample(p)
            if watch and 8.2<=t<=8.95:
                config.setdefault("normal_C3_N",[]).append([i*.5,float(p._contact[48])])
            if duet and drive.peak["slack_steps"] and "first_slack" not in config:
                config["first_slack"] = [i*.5,m.tendon(int(np.argmin(drive.tensions()))).name]
            if posture and foc.trip_us is not None and (i%10==0 or i==15099):
                unload_rows.append([i*.5,*d.geom("thumb_pad").xpos.tolist(),
                                    *[float(d.joint(n).qpos[0]) for n in ("op","pronation","mcp","ip","abd")],
                                    float(p._contact[65]),float(sum(p._contact.values())),
                                    *accepted[8:].tolist()])
            if wave and thumb_note:
                stretch = np.maximum(0,d.ten_length[pair_ids]-m.tendon_lengthspring[pair_ids,1])
                diff = 250*line_k[::2]*(stretch[::2]-stretch[1::2])**2
                hand_rows.append([*pre,*diff.tolist(),p._contact[thumb_note]])
            if wave and 3970<=i*.5<=4330:
                touch_index.after(i)
                point = touch_index.rows[-1]
                index_rows.append([i*.5,shaft,point["line_mJ"],point["differential_mJ"],
                                   point["rotor_mJ"],point["depth_mm"],point["force_N"]])
            if foc is not None:
                d.ctrl[:] = accepted
            if stop_trace is not None:
                stop_trace.after(i)
            if approach is not None:
                approach.after(i)
                d4.after(i)
            if routing:
                route_trace.sample(d)
            if fixture:
                samples.append((d.qpos[yaw_q],d.qpos[rotor_q],d.qvel[rotor_q]))
            peak = max(peak,sum(p._contact.values()))
            q = d.qpos[len(p.notes):-18]
            lo,hi = m.jnt_range[len(p.notes):-18].T
            cushion = max(cushion,float(d.qpos[sliders].max()*1000))
            excursion = np.maximum(lo-q,q-hi)
            if (beat==800 or duet) and excursion.max()>limit:
                config["worst_joint"] = [m.joint(len(p.notes)+int(excursion.argmax())).name,i/2]
            if duet and piece["segment"]=="entry13" and (4800<=i*.5<=5100 or 8480<=i*.5<=8820):
                joint = m.joint("little_bend2")
                qid = joint.qposadr[0]
                vid = joint.dofadr[0]
                config.setdefault("rebound",[]).append([
                    i*.5,float(request[6]),float(d.ctrl[6]),float(d.qpos[qid]-joint.range[0]),
                    float(d.qvel[vid]),float(d.qfrc_passive[vid]),float(d.qfrc_constraint[vid])])
            limit = max(limit,float(excursion.max()))
            pitch.append(float(d.joint("wrist").qpos[0]))
            delta = (d.geom("thumb_pad").xpos-d.geom("index_pad").xpos)*1000
            if need_under and e4+.25<t<f4-.15:
                if prev is not None and prev<0<=delta[0] and delta[2]<-8:
                    site = d.geom("thumb_pad").xpos
                    bone = d.geom("index_bone2").xpos
                    crossing = dict(t=t,thumb_minus_index_mm=delta.tolist(),
                                    thumb_minus_distal_mm=((site-bone)*1000).tolist())
                    passed_under = abs(site[1]-bone[1])<.018 and site[2]<bone[2]-.008
                prev = delta[0]
            if survey:
                survey.sample(m,d,i*.5)
            for c in d.contact:
                a,b = map(int,c.geom)
                if a in p.key_geoms:
                    a,b = b,a
                name = pads.get(a,"other")
                key = p.key_geoms.get(b)
                if a in pads and key is not None:
                    if piece and piece.get("centered") and -c.dist*1000>compression:
                        config["max_penetration_ms_digit_key"] = [i*.5,name,key]
                    if duet:
                        peaks = config.setdefault("pad_peaks",{})
                        if -c.dist*1000>peaks.get(name,[0])[0]:
                            peaks[name] = [float(-c.dist*1000),i*.5,key]
                    compression = max(compression,float(-c.dist*1000))
                pair = [m.geom(a).name,m.geom(b).name]
                prior = spans.get((a,b))
                if prior is None or prior[1]<i-1:
                    spans[a,b] = [i,i,*pair]
                    contact.append(spans[a,b])
                else:
                    prior[1] = i
                if key is None:
                    bad.add("collision")
                elif name=="other":
                    bad.add("nonpad")
                elif not any(c.name==name and c.midi==key for c in task):
                    bad.add("wrong_digit")
                elif not any(c.name==name and c.midi==key and -.19<t-c.on<(.25+c.hold-.16 if duet else .25) for c in task):
                    bad.add("unplanned")
    if foc is not None:
        if seat:
            config["thumb_return"] = dict(thumb_return.report(),end_F4_N=float(p._contact[65]),
                                          end_F4_mm=float(1000*p.depth_m(65)))
        config["inner"] = foc.report(drive)
        bad.update(foc.bad)
        if interlock:
            config["interlock"] = {**supervisor.report(),**audit.report()}
    if posture:
        config["unload_rows"] = unload_rows
        config["end_total_N"] = float(sum(p._contact.values()))
    if wave:
        if hasattr(ctrl,"sight"):
            config["cadence"] = dict(sight=ctrl.sight,lead_ms=[ctrl.lead_ms(c.midi) for c in task])
        config["index_touch"] = index_rows
        config["thumb_touch"] = hand_rows
    if stop_trace is not None:
        config["stop_window"] = stop_trace.rows
    if approach is not None:
        config["g4"] = approach.rows
        config["d4"] = d4.rows
        config["thumb_lag"] = ctrl.lag
    if energy is not None:
        config["thumb_energy"] = energy.rows
    if calibration is not None:
        config["patch"] = dict(trip=calibration.trip,rows=calibration.rows)
        if head:
            config["patch"]["audit"] = imager.audit
        if corridor:
            config["patch"]["current"] = calibration.monitor
    if reverse:
        bad.add("offline_reversal")
        config["reverse"] = dict(rows=reverse.rows,span=reverse.span,stop=reverse.stop,anchor=reverse.anchor.tolist(),nearest_m=nearest)
    if chain:
        config["chain"] = chain.report(p)
    if governor:
        config["governor"] = governor.trace
        if governor.stale:
            bad.add("governor_stale")
    if landing:
        config["impact"] = landing.rows
        if pad_meter is not None:
            config["pad_meter"] = pad_meter.report()
            if meter in ("gap","withdraw"):
                bad.add("unloaded_bench")
    if routing:
        config['route'] = route_trace.finish()
        if fairlead:
            config["beam"].update(measure(route_trace.rows,seed))
            if fairlead=="pair":
                config["outlet"]["packets"] = exit_bridge.measure(route_trace.rows,seed)
    if fixture:
        angles,spool,speed = np.array(samples).T
        def travel(values):
            return [float(values.min()),float(values.max()),float(np.abs(np.diff(values)).sum())]
        config["geometry"] = dict(yaw_rad=travel(angles),sector_mm=travel(angles*radius*fixture.yaw),
                                  spool_mm=travel(spool*5),peak_mm_s=float(abs(speed).max()*5))
    if profile in ("capture","approach","nine","screen"):
        dist,stamp,g1,g2 = small_gap
        config["ring_little_mm_ms_geoms"] = [1000*dist,stamp,m.geom(g1).name,m.geom(g2).name]
    if profile=="screen":
        dist,stamp,g1,g2 = adjacent
        config["middle_neighbors_mm_ms_geoms"] = [1000*dist,stamp,m.geom(g1).name,m.geom(g2).name]
    if spacing:
        clearance = min(minima.values())
        config["pair_gaps"] = {name:[dist*1000,stamp,m.geom(a).name,m.geom(b).name]
                               for name,(dist,stamp,a,b) in minima.items()}
    if semantic:
        config['semantic'] = pipe.finish()
    if piece:
        if survey:
            config["installation"] = survey.report(m)
        if ctrl.approach:
            config["approach"] = vars(ctrl.approach)
            if ctrl.second:
                config["second_approach"] = dict(origin_ms=57600,**vars(ctrl.second))
        config["permissions"] = ctrl.permissions
        if piece.get("segment") in ("voices","probe","whiteG","flatE","sharpF","entry13","bar13","index13","hold13"):
            config["observed_markers"] = ctrl.feedback
        if piece["policy"] in ("track","lead") or piece.get("segment") in ("bridge","complete"):
            config["capture_feedback"] = ctrl.feedback
        late = release_audit(task,p.events,contact)
        for cue in task:
            if sum(a==cue.name+"_pad" and b.startswith(f"piano_key_{cue.midi}_")
                   and -.19<start*DT-cue.on<.25 for start,_,a,b in contact)!=1:
                bad.add("contact_count")
    else:
        late = after_release(p.events,contact)
    if late:
        bad.add("recontact")
    if clipped:
        bad.add("limiter")
    if ctrl.visual.fault:
        bad.add(ctrl.visual.fault)
    if need_under and not passed_under:
        bad.add("no_under")
    if cushion>3.1 or compression>1:
        bad.add("pad_travel")
    if peak>4:
        bad.add("force")
    if limit>.005:
        bad.add("joint")
    if drive.peak["rad"]>5 or drive.peak["slack_steps"]:
        bad.add("drive")
    if any(d.warning.number) or abs(d.time-end)>1e-6:
        bad.add("physics")
    if any(p._pressed.values()) or max(p._contact.values())>.01:
        bad.add("unreleased")
    if len(ctrl.ready)!=len(task):
        bad.add("unready")
    if duet:
        config["transfer"] = dict(samples=ctrl.samples,correction=ctrl.motion)
        if receiver.reference:
            config["rail_vision"] = vars(receiver.reference)
        if getattr(receiver,"fan",None):
            config["fan"] = vars(receiver.fan)
        if getattr(receiver,"landing_gain",None):
            config["descent"] = dict(samples=receiver.descent,gains=receiver.scale_pair)
        if getattr(receiver,"phase",None):
            config["phase"] = dict(samples=receiver.trend,gain=receiver.advance)
        config["performed"] = audit_duet(task,p.events,bad)
        if watch:
            study = config["release_study"]
            retry = ctrl.fan.retry_ms
            offs = [e["time_s"]*1000 for e in p.events if e["type"]=="key_off" and e["midi"]==48]
            study["after_off_ms"] = retry-offs[0] if retry and offs else None
            if not retry or not offs or retry<=offs[0]:
                bad.add("unverified_return")
            if watch[0]:
                from dataclasses import replace
                faults = set()
                study["alternate_events"] = audit_duet((replace(task[0],hold=task[0].hold-watch[0]),task[1]),p.events,faults)
                study["alternate_musical_faults"] = sorted(faults)
                bad.add("articulation_study")
    elif [(e["midi"],e["type"]) for e in p.events]!=[(c.midi,ty) for c in task for ty in ("key_on","key_off")]:
        bad.add("sequence")
    else:
        for j,cue in enumerate(task):
            name,on = cue.name,cue.on
            a,b = [e["time_s"] for e in p.events[2*j:2*j+2]]
            if max(abs(a-on),abs(b-on-.16))>.02000001:
                bad.add("timing")
            if abs(b-a-.16)>.02000001:
                bad.add("hold")
            if not piece and any(row[0]*DT>b and row[2]==name+"_pad" and row[3].startswith(f"piano_key_{cue.midi}_") for row in contact):
                bad.add("recontact")
    if support:
        dist,stamp,g1,g2 = close
        config["thumb_index_mm_ms_geoms"] = [1000*dist,stamp,m.geom(g1).name,m.geom(g2).name]
    dist,stamp,g1,g2 = clearance
    gap = [dist*1000,stamp,m.geom(g1).name,m.geom(g2).name]
    motors = {name:dict(peak_A=float(i),reserve_A=float(bound-i),
                  reserve_Nm=float(KT*(bound-i)),reserve_V=float(P["bus_V"]-v),
                  reserve_rad=float(P["spool_limit"]-q)) for name,i,v,q,bound in zip(MOTORS,amps,volts,excursions,drive.axis_caps)}
    if axis_caps is not None:
        for j,name in enumerate(MOTORS):
            motors[name].update(request_A=float(request_peaks[j]),over_ms=float(over_steps[j]*DT*1000),
                                rms_A=float(np.sqrt(sum2[j]/drive.step)),cap_A=float(drive.axis_caps[j]))
    return dict(yaw=drive.summary(),beat_ms=beat,motors=motors,clipped=clipped,late_contacts=late,loss_ms=loss,
                config=config,mode=mode,task=[asdict(c) for c in task],events=p.events,peak_N=peak,
                arm=arm,min_gap=gap,
                crossing=crossing,wrist_pitch_rad=[min(pitch),max(pitch)],
                cushion_mm=cushion,penetration_mm=compression,limit=limit,drive=drive.peak,under=bool(passed_under),contacts=contact,track=track,
                frames=frames,abort=ctrl.abort,ready=sorted(ctrl.ready),faults=sorted(bad),
                passed=not bad,sustained=not bad and len(contact)==len(task))


def run(job):
    path,seed,mode,beat,radius,cap,fault,loss,profile,*fixture = job
    row = trial(seed,mode,beat,radius,cap,fault,loss,profile,*fixture)
    hashes = {**sources(),**{p.name:digest(p) for p in Path(__file__).parent.glob("reduced18*.py")}}
    if "semantic" in row["config"]:
        hashes.update({p.name:digest(p) for p in Path(__file__).parent.glob("semantic*.py")})
    payload = dict(sources=hashes,fault=fault or ("loss" if loss is not None else None),rows=[row])
    encoded = json.dumps(payload,allow_nan=False,separators=(",",":"))
    with path.open("x",encoding="utf8",newline="\n") as f:
        f.write(encoded)
    return seed,row["passed"],row["sustained"],row["faults"],len(row["late_contacts"])


if __name__=="__main__":
    from concurrent.futures import ProcessPoolExecutor
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("mode",choices=["scale","cross","loss","association"])
    parser.add_argument("--beat",type=int,choices=[1200,1000,900],default=1200)
    parser.add_argument("--radius",type=int,choices=[25,42],required=True)
    parser.add_argument("--cap",type=float,choices=[.675,.75],required=True)
    parser.add_argument("--seed",type=int,required=True)
    parser.add_argument("--count",type=int,default=1)
    parser.add_argument("--workers",type=int,default=3)
    parser.add_argument("--profile",choices=["original","passive","clearance","nine"],default="original")
    args = parser.parse_args()
    if args.count<1 or args.workers<1:
        parser.error("positive count and workers required")
    args.directory.mkdir(parents=True,exist_ok=False)
    jobs = []
    for i in range(args.count):
        fault = ("mixed","order","overlap")[i%3] if args.mode=="association" else None
        loss = (-30,10,50,90,110,130,150,170)[i%8] if args.mode=="loss" else None
        mode = "cross" if args.mode=="loss" else "scale" if args.mode=="association" else args.mode
        jobs.append((args.directory/f"{i:02}-{args.mode}.json",args.seed+i,mode,args.beat,args.radius,args.cap,fault,loss,args.profile))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(run,jobs):
            print(*result,flush=True)

"""Isolated D5 landing. All dimensions in measured keyboard-frame mm."""
import numpy as np
from .reduced18_visual_policy import ramp
from .approach_limit import PROFILES as COAST

# Additional index spread, pickup, and wrist support in A.
CASES = {"aimD":(.012,0.,0.),"loadD":(.012,.036,.018),"driveD":(.018,.058,.030)}


FOLLOW = {"softD":(.014,.024,.016),"firmD":(.014,.030,.016)}
PHASE = {"phaseD":.010,"rollD":.018,"exitD":.018}
EARLY = {"earlyD","easeD",*PHASE}
SPACE = {"spaceD",*EARLY,"carryD"}
FOLLOW.update(dict.fromkeys(SPACE,FOLLOW["softD"]))
REACH = {"yaw12":(.042,0.),"fold8":(0.,.086),"match48":(.064,.12),"digit48":(.064,.12)}
TIMING = {"pick48":(True,False),"off48":(False,True),"clock48":(True,True)}
BRAKE = {"coast48":.022,"soft48":.045,"easeIn48":.045,"sustain48":.045,"gentle48":.058,"continuous48":.045,"stageD":.045,"curveD":.045,"recoilD":.045,"pulseD":.045}
BRAKE.update(dict.fromkeys(COAST,.045))
TIMING.update(dict.fromkeys(BRAKE,(False,False)))
REACH.update(dict.fromkeys(TIMING,REACH["digit48"]))
ROUTED = {"digit48",*TIMING}
FRONT_TEST = {*REACH,"freeM7","rest17","fan4","turn8","both48"}
FOLLOW.update(dict.fromkeys(FRONT_TEST,FOLLOW["softD"]))
CASES.update(FOLLOW)


def position(driver,t,a):
    name = driver.fan_shape
    if name=="freeM7":
        # Negative diagnostic control only. Keep the G5 clock and fail it.
        a[6] = -.05
        return
    enter = ramp(t,5.18,.88)-ramp(t,7.85,.65)
    a[16] += .085*enter
    history = driver.feedback.get("survey",[])
    target = np.zeros(2)
    if history:
        stamp,r,pts = history[-1]
        if (0<=t*1000-r<=30 and 0<=r-stamp<=45 and
                {"middle","little","index"}<=pts.keys()):
            xyz = np.array([pts[k] for k in ("middle","little","index")])
            if xyz.shape==(3,3) and np.isfinite(xyz).all():
                mid,little,index = xyz[:,0]
                target[0] = .034*ramp(-mid,7.,18.)*enter
                # Move the whole hand right and simultaneously bring the
                # little finger in. Existing align() still handles little marker drift.
                target[1] = ramp(-index,26.,16.)*enter
                if name=="match48" or name in ROUTED:
                    # Keep the arm aligned through the pickup rather than
                    # unwinding as the index approaches its target.
                    target[1] = ramp(-index,13.,12.)*enter
                    target[0] = .029*ramp(23.-(mid-index),0.,6.)*enter
    prev = getattr(driver,"front_trim",np.zeros(2))
    trim = prev+np.clip(target-prev,[-.00015,-.003],[.00015,.003])
    driver.front_trim = trim
    if name in REACH or name in ("fan4","both48"):
        a[3] += trim[0]
    if name in REACH:
        yaw,fold = REACH[name]
        a[11] -= yaw*trim[1]
        a[7] -= fold*trim[1]
    if name in ("turn8","both48"):
        a[11] -= .042*trim[1]
        a[7] -= .086*trim[1]


def distance(history):
    """Projected marker spacing in mm. Never used for strike authorization."""
    if len(history)<3:
        return None
    frames = history[-3:]
    stamp,receipt,_ = frames[-1]
    vectors = []
    for j,(s,r,points) in enumerate(frames):
        if s!=stamp-40+20*j or not 0<=r-s<=45 or r>receipt:
            return None
        if not {"index","middle"}<=points.keys():
            return None
        v = np.array(points["middle"])-points["index"]
        if v.shape!=(3,) or not np.isfinite(v).all():
            return None
        vectors.append(v)
    velocity = np.clip((vectors[-1]-vectors[0])/40,-.1,.1)
    return receipt,float(np.linalg.norm(vectors[-1]+velocity*(receipt-stamp+45)))


def space(driver,t,a):
    cue = driver.feedback.get("spacing")
    target = 0.
    if cue and 0<=1000*t-cue[0]<=30:
        target = .019*ramp(22.-cue[1],0.,6.)*(ramp(t,6.26,.08)-ramp(t,6.68,.10))
    old = getattr(driver,"middle_trim",0.)
    driver.middle_trim = float(old+np.clip(target-old,-.00027,.00027))
    a[3] += driver.middle_trim


def advance(driver):
    cue = driver.feedback.get("index_lead")
    if driver.fan_shape not in EARLY or not cue:
        return 0.
    # More lead when the observed fingertip is still high and rearward.
    _,_,_,y,h,v = cue
    return .005*ramp(y,44.,1.6)*ramp(h-20*v,32.,1.6)


def settle(driver):
    cue = driver.feedback.get("index_fall")
    if driver.fan_shape not in PHASE or not cue:
        return 0.
    _,_,_,y,h,v = cue
    # Move the existing 55 mA plateau forward only for high, slow arrivals.
    return PHASE[driver.fan_shape]*ramp(h-20*v,31.,1.8)*ramp(y,43.8,1.)


def carry(driver,t,a):
    # Relieve wrist pull while approaching the front row under G5 load.
    enter = ramp(t,5.18,.88)-ramp(t,7.85,.65)
    a[16] += .10*enter
    motion = driver.feedback.get("index_motion")
    goal = 0.
    if motion and 0<=1000*t-motion[1]<=30 and 5.35<=t<=6.62:
        goal = .052*ramp(-motion[2],27.,19.)*enter
    old = getattr(driver,"carry_trim",0.)
    driver.carry_trim = float(old+np.clip(goal-old,-.00015,.00015))
    a[1] += driver.carry_trim


def observe(history):
    if len(history)<3:
        return None
    s,r,new = history[-1]
    start,_,old = history[-3]
    if s-start!=40 or not 0<=r-s<=45 or "index" not in old or "index" not in new:
        return None
    xyz = np.array(new["index"])
    vel = (xyz-old["index"])/40
    if not (np.isfinite(xyz).all() and np.isfinite(vel).all()):
        return None
    vx,vy,vz = np.clip(vel,[-.10,-.2,-.75],[.1,.2,.25])
    horizon = r-s+2
    x,y,z = xyz+np.array([vx,vy,vz])*horizon
    return [s,r,float(x),float(y),float(z-40),float(-vz)]


def apply(driver,t,a):
    if driver.fan_shape in SPACE:
        space(driver,t,a)
    if int(getattr(driver,"spec",{}).get("segment")=="hold13") not in driver.ready:
        return
    side,thrust,wrist = CASES[driver.fan_shape]
    cue = driver.feedback.get("index_motion")
    target = 0.
    if cue and 0<=t*1000-cue[1]<=30:
        _,_,x,y,h,v = cue
        # Compensate the projected lateral drift under flexion, then track.
        error = -23.5-x+3.4*(1-ramp(t,6.65,.10))
        target = side*float(np.clip(error/4.,-.25,1.))
        target *= ramp(t,6.60,.04)-ramp(t,7.66,.10)
    old = getattr(driver,"index_trim",0.)
    driver.index_trim = float(old+np.clip(target-old,-.00023,.00023))
    a[1] += driver.index_trim
    if driver.fan_shape in COAST:
        # B moves more take-up into the already admitted window.
        take = .065 if driver.fan_shape=="coastA" else .078
        a[0] += take*(ramp(t,6.600,.028)-ramp(t,6.640,.036))
        a[0] -= .048*(ramp(t,6.654,.030)-ramp(t,6.690,.022))
    if driver.fan_shape in ("stageD","curveD","recoilD","pulseD"):
        # Only after visual admission. Redistribute current from late descent
        # into take-up without advancing the scheduled note.
        a[0] += .065*(ramp(t,6.600,.028)-ramp(t,6.640,.036))
        if driver.fan_shape in ("curveD","recoilD","pulseD"):
            a[0] -= .048*(ramp(t,6.654,.030)-ramp(t,6.690,.022))
        else:
            a[0] -= .058*(ramp(t,6.654,.030)-ramp(t,6.710,.032))
    approach = driver.feedback.get("index_pickup")
    if not approach:
        return
    s,r,x,y,h,v = approach
    demand = float(np.clip(1.+.05*(h-32.)-.7*(v-.025),.65,1.10))
    start = max(6.657,(r+2)*.001)
    a[0] += thrust*demand*(ramp(t,start,.034)-ramp(t,6.716,.038))
    support = float(np.clip((y-40.)/5.,.45,1.))
    update = driver.feedback.get("index_fall")
    if driver.fan_shape in FOLLOW and update and t*1000>=update[1]+2:
        # Late speed information regulates take-up only after packet receipt.
        _,when,_,_,above,speed = update
        trim = float(np.clip(.15*(.05-speed)+.002*(above-31.),-.006,.006))
        if driver.fan_shape in EARLY:
            trim = float(np.clip(.003*(above-33.)-.18*speed,-.006,.003))
            if driver.fan_shape=="easeD":
                trim -= .009*ramp(speed,0.,.018)
        a[0] += trim*(ramp(t,(when+2)*.001,.018)-ramp(t,6.722,.032))
    if driver.fan_shape in BRAKE and s==6620 and 0<=r-s<=45:
        # Measured pre-contact marker above the surveyed plane. Never use
        # true pad velocity, key resistance or contact in this phase.
        gain = float(np.clip(1.+.025*(35-h)+.5*v,.88,1.12))
        onset = max(6.650,(r+2)*.001)
        recover = driver.fan_shape=="easeIn48"
        a[0] -= BRAKE[driver.fan_shape]*gain*(ramp(t,onset,.033)-ramp(t,6.710,.023 if recover else .044))
        if driver.fan_shape=="sustain48":
            # Clocked after the approach. No contact-based switching.
            a[0] += .015*(ramp(t,6.730,.040)-ramp(t,6.841,.060))
        if driver.fan_shape=="continuous48":
            # Universal diagnostic only, independent of the installation class.
            a[0] += .025*(ramp(t,6.728,.032)-ramp(t,6.841,.060))
        if driver.fan_shape=="stageD":
            a[0] += .035*(ramp(t,6.721,.032)-ramp(t,6.841,.060))
        if driver.fan_shape in ("curveD","recoilD","pulseD",*COAST) and update:
            capture,receipt,_,_,height,speed = update
            if capture==6660 and 0<=receipt-capture<=40 and t*1000>=receipt+2:
                # Project the accepted frame to 6702 ms. +/-10 mA based on
                # measured remaining height, with bounded velocity correction.
                remaining = height-(6700-receipt)*speed
                correction = float(np.clip(.005*(remaining-23.)+.10*(.176-speed),-.01,.01))
                a[0] += (.070+correction)*(ramp(t,6.705,.030)-ramp(t,6.802,.055))
                if driver.fan_shape in COAST:
                    # Preplanned short sustain, independent of motor telemetry.
                    a[0] += .052*(ramp(t,6.753,.018)-ramp(t,6.775,.020))
                    a[0] -= .038*(ramp(t,6.775,.020)-ramp(t,6.801,.035))
                    if driver.spec.get("carry"):
                        a[0] = late_load(driver.spec["carry"],t,a[0],cue)
        if recover:
            # Move existing 55 mA plateau forward, after the low-energy approach.
            a[0] += .055*(ramp(t,6.712,.034)-ramp(t,6.727,.034))
    a[16] -= wrist*support*(ramp(t,start,.05)-ramp(t,6.86,.10))


def recoil(rows,now):
    """M1 payout reversal, mm, on the delayed driver clock only."""
    if not 6761<=now<=6860:
        return None
    samples = [q for q in rows if 6735<=q[0]<=now-3]
    if len(samples)!=now-6737 or any(
            t!=6735+i or recv!=t+3 or recv>now or not ok or
            not 0<=code<16384 or int(code)!=code or not 0<t*1000+437.5-stamp<160 or
            not .39<=amps<=.675 for i,(t,recv,stamp,code,amps,_,ok) in enumerate(samples)):
        return None
    position = np.unwrap(np.array([q[3] for q in samples[:24]])*(2*np.pi/16384))*4.4
    return float(max(position)-position[-1])


def regulate(now,rows,ready):
    # A single bounded proportional law. No key identity inference.
    delta = recoil(rows,now) if ready else None
    if delta is None:
        return 0.
    return float(np.clip(2.*(delta-.082),0.,.075))*(ramp(now,6761,14)-ramp(now,6805,55))


def pulse(now,rows,ready):
    # Remove support ahead of the second winding peak, then restore the hold.
    amplitude = regulate(now,rows,ready)
    return amplitude*(1-1.65*(ramp(now,6774,20)-ramp(now,6801,35)))


def late_load(name,t,base,cue):
    """Only after coast admission and pickup. No load classification."""
    if not cue or not (0<=cue[1]-cue[0]<=45 and 0<=1000*t-cue[1]<=30):
        return base
    if name=="arch":
        # Shift the support crest away from the 6801 ms reaction peak.
        pulse = ramp(t,6.745,.024)-ramp(t,6.781,.033)
        return base+min(.048*pulse,max(0.,.636-base))
    start,extra = {"tail":(6.770,.085),"rise":(6.755,.060)}[name]
    pulse = ramp(t,start,.020)-ramp(t,6.790 if name=="rise" else 6.811,.033)
    return base+min(extra*pulse,max(0.,.640-base))

"""Isolated historical bar 13. Absolute clocks for both RH voices."""
import json
import numpy as np
from .semantic_candeur import SCORE,FINGERS,midi,ramp,FLEX
from . import candeur_descent as descent, candeur_return as recovery
from . import index_approach
from .piano import piano_geometry, BLACK_FRONT_M

# Yaw, elbow support and little finger initial spread current.
VOICES = {"voice1":(.134,.32,.00),"voice2":(.108,.36,.035),
          "voice3":(.090,.38,.052)}


EXTEND = {"reach13a":.070,"reach13b":.130}
VOICES.update(dict.fromkeys(EXTEND,VOICES["voice2"]))


BLACK = {"key1":(.019,.59,.010),"key2":(.012,.55,.012),"key3":(.021,.63,.014)}
# Second stage loads the raised key gently after early take-up.
SOFT = {"feather":(.175,.49,.010),"velvet":(.192,.53,.012),"evenK":(.160,.46,.008)}
BLACK.update({k:(0.,g,e) for k,(_,g,e) in SOFT.items()})
SOFT["feather30"] = SOFT["feather"]
BLACK["feather30"] = (-.030,.49,.010)
ARC = {"arcA":(.20,-.35),"arcB":(.27,-.48),"arcC":(.33,-.61)}
BACK = {"back1":(.39,-.605),"back2":(.43,-.625),"back3":(.465,-.65)}
LEVEL = {"axis1":(.29,-.40),"axis2":(.34,-.49),"axis3":(.39,-.56),"axis4":(.44,-.64)}
LIGHT = {"pin1":(.40,-.61),"pin2":(.43,-.64),"pin3":(.46,-.66)}
ARC.update(LIGHT)
ARC.update(LEVEL)
ARC.update(BACK)
for name in ARC:
    SOFT[name] = SOFT["feather"]
    BLACK[name] = (-.042,.49,.007)
LINK = {"draw1":.25,"draw2":.36,"draw3":.44}
TRACK = {"slide1":.022,"slide2":.040,"slide3":.058}
LINK.update(dict.fromkeys(TRACK,.36))
TUNE = {"rail1":.319,"rail2":.332,"rail3":.345,"rail4":.356}
ENTRY13 = {"duo0":0.,"duo1":.55,"duo2":.90,"duo3":1.15}
# M4, M8 relief, M12 relief, longitudinal reversal amplitude
PAIR = {"span1":(.045,.04,.010,.99),"span2":(.060,.065,.025,1.08),
        "span3":(.070,.075,.040,1.15),"span4":(.050,.090,.045,1.18)}
# Inactive ring spread, wrist rotation and active forward sweep
ROTATE = {"fanA":(.057,.12,1.16),"fanB":(.064,.20,1.20),
          "fanC":(.072,.28,1.26),"fanD":(.058,.35,1.30)}
# Timing and magnitude of longitudinal deceleration, M4 correction
DECEL = {"park1":(5.40,.54,.000),"park2":(5.48,.70,-.006),
         "park3":(5.55,.88,-.010),"park4":(5.48,.88,.004)}
ROTATE.update(dict.fromkeys(DECEL,ROTATE["fanC"]))
PAIR.update({k:(.036,.072,.030-.17*v[1],v[2]) for k,v in ROTATE.items()})
PIVOT = {"bend1":(.28,.42,.000),"bend2":(.30,.42,-.002),
         "bend3":(.33,.43,-.004),"bend4":(.36,.44,-.005),"bend5":(.40,.47,-.007)}
for name,(turn,brake,side) in PIVOT.items():
    PAIR[name] = (.036,.072,.030-.19*turn,1.26)
    ROTATE[name] = (.072,turn,1.26)
    DECEL[name] = (5.56,brake,side)
# Center after optical admission, unload middle flex after initial travel.
CENTER13 = {"tip1":(.010,.035,5.56,.42),"tip2":(.015,.060,5.56,.42),
            "tip3":(.018,.08,5.56,.42),"tip4":(.014,.045,5.67,.56),
            "tip5":(.013,.07,5.72,.64)}
for name,(_,_,start,brake) in CENTER13.items():
    PAIR[name] = PAIR["bend2"]
    ROTATE[name] = ROTATE["bend2"]
    DECEL[name] = (start,brake,-.002)
FLOAT13 = {"clear1":(1.29,.67,.08),"clear2":(1.31,.70,.087),
           "clear3":(1.34,.76,.086),"clear4":(1.30,.68,.108),"clear5":(1.31,.68,.118)}
# M8, M12, M18 mA/mm for opt-in lateral tracking.
ALIGN = {"lockA":(1.4,0.,0.),"lockB":(2.8,0.,0.),"lockC":(1.6,-.6,-.4)}
FAST = {"aimA":(7.,0.,0.),"aimB":(11.,0.,0.),"aimC":(7.,-1.,-.7)}
SAMPLE = {"trackA":(4.,0.,0.),"trackB":(6.,0.,0.),"trackC":(5.,-.45,-.35)}
SOFTEN = {"glideG":1.8,"glideH":2.8,"glideI":2.2}
PICKUP = {"riseA":.154,"riseB":.174,"riseC":.194}
LEAD_G = {"leadG":.018,"leadH":.031}
PICKUP.update(leadG=.154,leadH=.174)
SOFTEN.update(dict.fromkeys(PICKUP,SOFTEN["glideH"]))
SOFTEN.update(dict.fromkeys(descent.PROFILES,SOFTEN["glideH"]))
SOFTEN.update(dict.fromkeys(recovery.CASES,SOFTEN["glideH"]))
SAMPLE.update(dict.fromkeys(SOFTEN,SAMPLE["trackB"]))
FAST.update(SAMPLE)
ALIGN.update(FAST)
FRONT = {"landA":(.36,.070,.19),"landB":(.48,.095,.25)}
GUIDE = {"laneA":(.35,.01,.13),"laneB":(.40,.005,.10),"laneC":(.33,.018,.09)}
D5_LIFT = {"d5a":(.065,.126),"d5b":(.100,.126),
           "d5c":(.065,.154),"d5d":(.100,.154)}
D5_LOW = {"d5e":(.495,.154),"d5f":(.465,.154),"d5g":(.495,.178),"d5h":(.46,.178)}
D5_SETTLE = {"d5i":(.026,-.033),"d5j":(.040,-.032),"d5k":(.044,-.045),"d5m":(.055,-.04)}
D5_EARLY = {"d5n":.019,"d5p":.026,"d5q":.033}
D5_EARLY.update(dict.fromkeys(index_approach.CASES,D5_EARLY["d5q"]))
D5_SETTLE.update(dict.fromkeys(D5_EARLY,D5_SETTLE["d5m"]))
D5_LOW.update(dict.fromkeys(D5_SETTLE,D5_LOW["d5g"]))
D5_LIFT.update({k:(.100,w) for k,(_,w) in D5_LOW.items()})
GUIDE.update(dict.fromkeys(D5_LIFT,GUIDE["laneC"]))
FRONT.update(GUIDE)
FLOAT13.update(dict.fromkeys([*ALIGN,"free13",*FRONT],FLOAT13["clear4"]))
for name,(forward,stop,relief) in FLOAT13.items():
    PAIR[name] = PAIR["bend2"][:3]+(forward,)
    ROTATE[name] = ROTATE["bend2"]
    DECEL[name] = (5.72,stop,-.002)
    CENTER13[name] = (.016,relief,5.72,stop)
ENTRY13.update({k:v[3] for k,v in PAIR.items()})
CALM = {"settleA":.143,"settleB":.153,"settleC":.163}
CALM["settle17"] = CALM["settleA"]
TUNE.update(dict.fromkeys(CALM,.332))
TUNE.update(dict.fromkeys(ENTRY13,.332))
TRACK.update(dict.fromkeys(TUNE,.047))
LINK.update(TUNE)
for name in LINK:
    SOFT[name] = SOFT["feather"]
    BLACK[name] = (-.042,.49,.007)
BLACK.update(dict.fromkeys(ROTATE,(-.004,.485,.005)))
VOICES.update(dict.fromkeys(BLACK,VOICES["voice2"]))


def score():
    from .candeur_duet import Attack
    bar = json.loads(SCORE.read_text(encoding="utf-8-sig"))["bars"][12]
    keys = {k.midi:k for k in piano_geometry(60,91)}
    if bar["measure"]!=13 or any(sum(n["duration8"] for n in bar["events"]
                                    if n["voice"]==v)!=8 for v in (1,2)):
        raise ValueError("unexpected score")
    task = []
    for n in bar["events"]:
        if n["pitch"]=="rest":
            continue
        key = keys[midi(n["pitch"])]
        column = -83+26.95*((1000*key.x_m+25)/23.5+2)
        task.append(Attack(key.midi,FINGERS[(n["printed"] or n["inferred"])-1],
                           1.35+1.8*(n["beat"]-1),column,.9*n["duration8"],13))
    return tuple(sorted(task,key=lambda c:c.on))


def loaded(driver):
    return driver.spec["segment"]=="hold13" and driver.fan_shape in index_approach.CASES


def observe(driver,p,points):
    if driver.spec["segment"] in ("probe","entry13","bar13","index13","hold13"):
        driver.feedback.setdefault("survey",[]).append([p.views[0].capture_ms,p.receipt_ms,
            {k:(np.asarray(v)*1000).tolist() for k,v in points.items()}])
    if driver.spec["segment"] in ("index13","hold13") and driver.fan_shape in index_approach.CASES:
        motion = index_approach.observe(driver.feedback["survey"])
        driver.feedback["index_motion"] = motion
        early = driver.fan_shape in index_approach.EARLY
        if driver.fan_shape in index_approach.SPACE:
            driver.feedback["spacing"] = index_approach.distance(driver.feedback["survey"])
        if early and motion and motion[0]==6540:
            driver.feedback["index_lead"] = motion
        if motion and motion[0]==(6600 if early else 6620):
            driver.feedback["index_pickup"] = motion
        if motion and motion[0]==(6640 if early else 6660):
            driver.feedback["index_fall"] = motion
    if loaded(driver) or (driver.fan_shape in descent.PROFILES or driver.fan_shape in recovery.CASES) and driver.spec["segment"]=="entry13":
        estimator = descent.robust if loaded(driver) or driver.fan_shape in ("medianG","pairedG",*recovery.CASES) else descent.estimate
        cue = estimator(driver.feedback["survey"],round(driver.task[0].on*1000))
        if cue is not None:
            driver.feedback["descent"] = cue
    if driver.fan_shape in TRACK and "middle" in points:
        driver.depth_reading = (p.views[0].capture_ms,1000*points["middle"][1])
        stamp,y = driver.depth_reading
        if driver.fan_shape in CALM and 4180<=stamp<=4660:
            driver.reach_trim = float(np.clip(.008*(y-54.),0.,.045))
    # Keep native pixel permission mandatory. Black keys also require visual
    # evidence the pad marker can reach the raised portion in depth.
    for i,c in enumerate(driver.task):
        # D lies between two raised keys. Reject a new permission if the
        # observed marker is behind the front lip or lacks a depth estimate.
        if (driver.spec["segment"] in ("bar13","index13","hold13") and c.midi==74 and i in driver.ready
                and driver.permissions and driver.permissions[-1][0]==i
                and driver.permissions[-1][2]==p.receipt_ms):
            if (c.name not in points or not points[c.name][1]<=BLACK_FRONT_M-.009 or
                    (driver.fan_shape in FRONT and not points[c.name][2]>=.064)):
                driver.ready.remove(i)
                driver.permissions.pop()
        if not .1<=c.on-p.receipt_ms*.001<=.49 or c.name not in points:
            continue
        xyz = points[c.name]
        driver.feedback.setdefault(i,[]).append([p.views[0].capture_ms,p.receipt_ms,
                                                *[float(v*1000) for v in xyz]])
        if c.midi in (75,78) and i in driver.ready and driver.permissions[-1][0]==i:
            if not xyz[1]>=BLACK_FRONT_M:
                driver.ready.remove(i)
                driver.permissions.pop()


def currents(driver,t):
    yaw,elbow,spread = VOICES[driver.fan_shape]
    early,release_d = index_approach.TIMING.get(driver.fan_shape,(False,False)) if loaded(driver) else (False,False)
    a = np.zeros(18)
    a[:8:2] = -.05
    a[9:11] = [-.012,-.145]
    shift = ramp(t,.09,.62)
    a[11],a[17] = yaw*shift,-.143*shift
    if driver.fan_shape in ARC:
        if driver.spec.get("pose")!=("light" if driver.fan_shape in LIGHT else "level" if driver.fan_shape in LEVEL else "arc"):
            raise ValueError("arc requires matched passive wrist")
        if driver.task[0].midi==79:
            a[11],a[17] = np.array(ARC[driver.fan_shape])*shift
        else:
            a[17] = (-.039 if driver.fan_shape in LIGHT else -.054)*shift
    a[7] = spread*shift
    support = 0.
    for i,c in enumerate(driver.task):
        u = t-c.on
        end = u-c.hold
        j = 8 if c.name=="thumb" else FLEX[c.name]+1
        a[j] += driver.bias[i]*(1-ramp(end,-.08,.075))
        if i not in driver.ready:
            continue
        gain = .59
        if c.midi in (75,78) and driver.fan_shape in BLACK:
            delay,gain,early = BLACK[driver.fan_shape]
            u -= delay
            end += early
        if driver.fan_shape=="settle17" and c.midi==79:
            u += .017
        load = ramp(u,-.14,.126)-ramp(end,-.108,.088)
        if driver.fan_shape in CALM and c.midi==79:
            width = CALM[driver.fan_shape]
            load = ramp(u,-.14-.55*(width-.126),width)-ramp(end,-.119,.113)
            a[7] += .021*(ramp(u,-.19,.106)-ramp(end,.04,.15))
        if driver.fan_shape in PICKUP and c.midi==79:
            width = PICKUP[driver.fan_shape]
            load = ramp(u+LEAD_G.get(driver.fan_shape,0.),-.14-.55*(width-.126),width)-ramp(end,-.108,.088)
        if c.midi==79 and (loaded(driver) or (driver.fan_shape in (*descent.PROFILES,*recovery.CASES) and driver.spec["segment"]=="entry13")):
            load,trim = descent.pickup("pairedG" if loaded(driver) or driver.fan_shape in recovery.CASES else driver.fan_shape,driver.feedback.get("descent"),u,end,early=early)
            a[6] += trim
        if driver.fan_shape in SOFT and c.midi in (75,78):
            width = SOFT[driver.fan_shape][0]
            tweak = driver.fan_shape in ("pairedG",*recovery.CASES) and c.midi==75 and driver.spec["segment"]=="entry13"
            load = ramp(u+.009*tweak,-.034-width*.71,width)-ramp(end-.007*tweak,-.108,.088)
        if c.midi==74 and (loaded(driver) or driver.spec["segment"]=="index13") and driver.fan_shape in D5_LIFT:
            width = D5_LIFT[driver.fan_shape][1]
            if driver.fan_shape in D5_LOW:
                gain = D5_LOW[driver.fan_shape][0]
            advance = D5_EARLY.get(driver.fan_shape,0.)+index_approach.advance(driver)
            if driver.fan_shape in D5_SETTLE:
                extra,at = D5_SETTLE[driver.fan_shape]
                a[0] += extra*(ramp(u+advance+index_approach.settle(driver),at,.034)-ramp(u,.036,.058))
            release = .008 if driver.fan_shape=="exitD" else .010*(driver.fan_shape in D5_LOW and not advance)
            if release_d or driver.fan_shape in ("recoilD","pulseD",*index_approach.COAST):
                release = .006
            load = ramp(u+advance,-.14-.8*(width-.126),width)-ramp(end+release,-.108,.088)
        if c.name=="thumb":
            a[9] += .362*load
            a[10] += .65*load
        else:
            a[FLEX[c.name]] += gain*load-.075*(ramp(u,.03,.1)-ramp(end,-.16,.10))
            if c.midi==79 and driver.spec.get("little"):
                a[6] = descent.shoulder_g(driver.spec["little"],driver.feedback.get("descent"),u,a[6])
        support = max(support,ramp(u,-.095,.075)-ramp(end,-.09,.07))
    a[[12,14,16]] = np.array([-.45,-elbow,-.15])*support
    if driver.fan_shape in BACK and driver.task[0].midi==79:
        up = ramp(t,.1,.2)-ramp(t,1.23,.09)+ramp(t,4.94,.1)
        a[[12,14,16]] += np.array([.36,.24,.22])*up
    if driver.fan_shape in EXTEND and 0 in driver.ready:
        # Advance the bent elbow while compensating pitch during the lower entry.
        # Scheduled rise can start before the black-key permission. No flex override.
        h = ramp(t,1.48,.32)-ramp(t,2.35,.28)
        j = EXTEND[driver.fan_shape]*h
        a[14] -= j
        a[12] += .82*j
    if driver.fan_shape in LINK:
        a[17] = -.054*shift
        strength = LINK[driver.fan_shape]
        pull = ramp(t,.20,.88)
        if driver.spec["segment"] in ("probe","entry13","bar13","index13","hold13"):
            pull -= ramp(t,1.55,.95)
            pull += ramp(t,3.,1.)
        if driver.fan_shape in TRACK and (driver.task[0].midi==79 or driver.spec["segment"]=="index13"):
            if driver.spec["segment"] in ("probe","entry13","bar13","index13","hold13"):
                pull = ramp(t,.14,.65)-ramp(t,1.74,.75)+ramp(t,3.2,.75)
                if driver.fan_shape in TUNE:
                    pull -= .40*(ramp(t,1.75,.45)-ramp(t,2.79,.45))
            tm,y = getattr(driver,"depth_reading",(-1000,0.))
            if 0<=t*1000-tm<=46:
                # Brake the return towards the surveyed rear target.
                target = 76.-27.*pull
                trim = np.clip((y-target)*.006,-.085,.085)
                pull += trim/strength*(1-ramp(t,driver.task[0].on-.35,.18))
            u = t-driver.task[0].on
            a[7] += TRACK[driver.fan_shape]*(ramp(u,-.11,.22)-ramp(u,3.65,.24))
        if driver.task[0].midi!=79 and driver.spec["segment"]!="index13":
            pull = 0.
        if driver.spec["segment"] in ("entry13","bar13"):
            # Return toward black row while retaining the little finger.
            reach = ENTRY13[driver.fan_shape]*(ramp(t,5.02,.46)-ramp(t,6.52,.48))
            pull -= reach
            a[17] -= .045*reach
            if driver.fan_shape in PAIR:
                spread,relief,yaw,_ = PAIR[driver.fan_shape]
                blend = ramp(t,5.03,.36)-ramp(t,6.80,.50)
                a[3] += spread*blend
                a[7] -= relief*blend
                a[11] -= yaw*blend
                if driver.fan_shape in ROTATE:
                    ring,turn,_ = ROTATE[driver.fan_shape]
                    a[5] += ring*(ramp(t,4.97,.28)-ramp(t,7.13,.40))
                    a[17] -= turn*blend
                    pull += .19*ramp(t,7.54,.60)
                    if driver.fan_shape in DECEL:
                        onset,brake,side = DECEL[driver.fan_shape]
                        pull += brake*(ramp(t,onset,.38)-ramp(t,6.49,.5))
                        a[3] += side*blend
        a[[12,14,16]] = np.array([-.24,-.16,-.15])*support
        if driver.fan_shape in CALM:
            pull += getattr(driver,"reach_trim",0.)/strength*(1-ramp(t,5.04,.34))
        # Legacy profiles intentionally preserved. A D5 index admission must
        # not pulse the middle finger as though it were the omitted Eb5.
        if (driver.fan_shape in CENTER13 and 1 in driver.ready and
                (driver.fan_shape not in index_approach.ROUTED or driver.task[1].name=="middle")):
            center,off,_,_ = CENTER13[driver.fan_shape]
            a[3] -= center*(ramp(t,5.74,.14)-ramp(t,6.76,.17))
            a[2] -= off*(ramp(t,5.88,.075)-ramp(t,6.68,.075))
        if driver.spec["segment"] in ("index13","hold13"):
            draw,spread,turn = FRONT[driver.fan_shape]
            enter = ramp(t,5.18,.88)-ramp(t,7.85,.65)
            pull = pull + draw*enter
            a[1] += spread*enter
            a[17] -= turn*enter
            if driver.fan_shape in GUIDE:
                a[3] += .018*enter
                a[5] += .018*enter
                if driver.spec["segment"]=="hold13" and not loaded(driver):
                    a[1] += .014*enter
                    a[7] -= .022*enter
            else:
                a[7] -= .058*enter
                a[5] += .052*enter
        if driver.spec["segment"]=="bar13":
            # Unwind the white-row draw for the second upper-voice pitch.
            pull *= 1-ramp(t,7.95,.75)
        a[12] -= strength*.55*pull
        a[14] += strength*pull
        a[16] -= .22*pull
        if driver.fan_shape in DECEL:
            a[16] += .055*ramp(t,7.54,.60)
    elif driver.spec["segment"] in ("probe","entry13","bar13","index13","hold13"):
        from .candeur_depth import sweep
        a[[12,14,11]] += sweep(t)
    if (loaded(driver) and 1 in driver.ready) or (driver.spec["segment"]=="index13" and driver.fan_shape in D5_LIFT and 0 in driver.ready):
        a[16] += D5_LIFT[driver.fan_shape][0]*(ramp(t,6.68,.075)-ramp(t,7.60,.08))
    if driver.spec["segment"] in ("index13","hold13") and driver.fan_shape in index_approach.CASES:
        index_approach.apply(driver,t,a)
    if driver.fan_shape=="free13":
        # Paired control. Keep score gates and support active but omit M7 flexion.
        a[6] = -.05
    if loaded(driver):
        if driver.fan_shape=="carryD":
            index_approach.carry(driver,t,a)
        align(driver,t,a,"time78")
        recovery.modify(driver,t,a,"time78")
        if driver.fan_shape in index_approach.FRONT_TEST:
            index_approach.position(driver,t,a)
    elif driver.fan_shape in ALIGN:
        align(driver,t,a)
    if driver.fan_shape in recovery.CASES and driver.spec["segment"]=="entry13":
        recovery.modify(driver,t,a)
    driver.last = a.copy()
    return a


def align(driver,t,a,profile=None):
    profile = profile or driver.fan_shape
    # Survey is already validated by the synchronized three-view tracker.
    history = driver.feedback.get("survey",[])
    prev = getattr(driver,"lateral",np.zeros(3))
    goal = np.zeros(3)
    if len(history)>=3 and 4.62<=t<=8.65:
        stamp,receipt,new = history[-1]
        oldstamp,_,old = history[-3]
        age = t*1000-stamp
        if profile in SAMPLE and 0<=t*1000-receipt<=30:
            # Hold a command between valid exposures, never predict beyond receipt.
            age = receipt-stamp
        dt = stamp-oldstamp
        if 0<=age<=45 and 30<=dt<=60 and "little" in new and "little" in old:
            xy = np.array(new["little"][:2])
            velocity = np.clip((xy-old["little"][:2])/dt,-.10,.10)
            x,y = xy+velocity*age
            target = 46.5-1.2*ramp(t,4.89,.10)
            if profile in SOFTEN:
                offset = SOFTEN[profile]
                target += offset*(ramp(t,4.77,.12)-ramp(t,8.44,.12))
            error = np.clip(target-x,-3.,6.)
            goal = .001*np.array(ALIGN[profile])*error
            goal[2] *= np.clip((y-42.)/10.,0.,1.)
    rate = .00045 if profile in FAST else .00012
    driver.lateral = prev+np.clip(goal-prev,-rate,rate)
    a[[7,11,17]] += driver.lateral


def unload(driver,t):
    # Freeze lateral commands. Withdraw flex first and keep bent arm supported.
    if driver.abort is None:
        driver.abort = t
    a = driver.last.copy()
    a[:8:2] += (-.05-a[:8:2])*ramp(t,driver.abort,.09)
    target = [.18,.12,.12]
    if getattr(driver,"fan_shape",None) in GUIDE:
        target = [.24,-.18,.27]
        a[6] -= .044*ramp(t,driver.abort,.055)
    a[[12,14,16]] += (np.array(target)-a[[12,14,16]])*ramp(t,driver.abort,.24)
    return a

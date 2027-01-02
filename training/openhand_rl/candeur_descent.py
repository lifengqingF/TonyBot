"""M7 only. Survey frame in mm, times in ms. No plant or contact inputs."""
import numpy as np
from .reduced18_visual_policy import ramp

# Max pickup advance after optical admission (ms), settling boost (A).
PROFILES = {"flowA":(17.,.065),"flowB":(25.,.090),"flowC":(30.,.115),"phaseG":(25.,.090),
            "medianG":(25.,.090),"pairedG":(25.,.090)}


def estimate(history, onset):
    if len(history)<2:
        return None
    (s0,_,old),(s,r,new) = history[-2:]
    if (s!=onset-120 or s-s0!=20 or not 0<=r-s<=45 or
            "little" not in old or "little" not in new):
        return None
    h0,h = [v["little"][2]-40. for v in (old,new)]
    speed = (h0-h)/20.
    if not (27<=h<=33 and -.02<=speed<=.16):
        return None
    # Empirical 40 ms extrapolation and onset residual from the paired screen.
    # Interpolate the acceleration residual to receipt + assumed 2 ms activation.
    horizon = r-s+2
    h40 = 23.723-.289*(h-30)-98.139*speed
    predicted = h-speed*horizon+(h40-h+40*speed)*(horizon/40)**2
    late = -22.876+14.43*(h-30)+904.613*speed
    # Provisional allowance, 0.35 mm per frame plus extrapolation fit RMS.
    uncertainty = .35+.035*horizon+1.45*(horizon/40)**2
    return [s,r,h,speed,predicted,uncertainty,float(np.clip(late,0,65))]


def pickup(shape, cue, u, end, *, early=False):
    base = ramp(u,-.1664,.174)
    off = ramp(end,-.108,.088)
    if cue is None:
        return base-off,0.
    s,r,h,v,z,error,late = cue
    start = (r-s+2)*.001-.12
    advance,settle = PROFILES[shape]
    # Fade the correction in after receipt. Never jump to a new ramp phase.
    confidence = min(1.,2.2/error)
    pace = np.clip((late-9.)/34.,0.,1.)*confidence
    brake = np.clip((v-.055)*6.+(15.-z)*.04,0.,.4)*confidence
    if shape=="phaseG":
        # Same 174 ms rise in every case. Velocity error below the optical
        # noise floor can adjust at most 6% of the nominal pickup.
        fraction = np.clip((r-s-20)/20,0.,1.)
        slow = np.clip((.069-v)/.035,-1.,1.)
        pace = .89+.25*fraction+.06*slow
        # Bound the activation-height trim independently from the speed term.
        pace += .035*np.clip((z-(25.-9.*fraction))/error,-1.,1.)
        pace = float(np.clip(pace,.80,1.20))
    if shape in ("medianG","pairedG"):
        # Survey offset cancels in the height difference. Uncertainty only
        # attenuates the small speed correction. Keep the same release clock.
        f = float(np.clip((r-s-20)/20,0.,1.))
        trim_speed = float(np.clip((.060-v)/.035,-1.,1.))
        pace = .87+.30*f+.035*trim_speed*min(1.,2.2/error)
        brake = .08+.05*float(np.clip((v-.060)/.035,-1.,1.))
    blend = ramp(u,start,.036)
    phase = advance*.001*pace
    if early and shape=="pairedG" and s==4880 and 0<=r-s<=45:
        # Advance only the rising component. Preserve brake, peak and release.
        slow = np.clip((.065-v)/.035,-1.,1.)*confidence
        phase += .004+.001*slow
    load = base+blend*(ramp(u+phase,-.1664,.174)-base)
    trim = -.070*brake*(ramp(u,start,.012)-ramp(u,-.054,.018))
    trim += settle*pace*(ramp(u,-.054,.027)-ramp(u,.008,.048))
    return load-off,float(trim)


def robust(history,onset):
    """Anchored secant from pre-motion median, not an instantaneous velocity."""
    if len(history)<6 or history[-1][0]!=onset-120:
        return None
    window = history[-6:]
    last,receipt,_ = window[-1]
    if any(t!=last-100+20*i or not 0<=r-t<=45 or "little" not in p
           for i,(t,r,p) in enumerate(window)):
        return None
    heights = np.array([p["little"][2]-40 for _,_,p in window])
    if not np.isfinite(heights).all():
        return None
    anchor = np.median(heights[:-1])
    mad = np.median(abs(heights[:-1]-anchor))
    h = heights[-1]
    speed = (anchor-h)/20
    if not (27<=h<=33 and -.02<=speed<=.16 and mad<=.40):
        return None
    # The five precursor exposures are approximately level. Model variation
    # after departure about a fixed 174 ms pickup, not across ramp families.
    horizon = receipt-last+2
    travel = h-speed*horizon-11.8*(horizon/40)**2
    sigma = .35+1.483*mad
    allowance = sigma*(1+2*horizon/20)+1.45*(horizon/40)**2
    return [last,receipt,float(h),float(speed),float(travel),float(allowance),0.]


def shoulder_g(profile, cue, u, demand):
    """M7 approach after optical admission, only for the held-pair bench."""
    if profile=="stock" or cue is None:
        return demand
    brake,boost = {"split":(.032,.075),"push":(0.,.075)}[profile]
    capture,receipt,h,v,*_ = cue
    if (capture!=4880 or not 0<=receipt-capture<=45 or
            not 27<=h<=33 or not -.02<=v<=.16 or u+.12<(receipt-capture)*.001):
        return demand
    # A late image already has less acceleration before touchdown.
    strength = np.clip((40-(receipt-capture))/20,0.,1.)
    cut = brake*strength*(ramp(u,-.099,.012)-ramp(u,-.074,.013))
    carry = boost*(ramp(u,-.064,.014)-ramp(u,-.043,.023))
    return demand-cut+min(max(0.,.656-demand),carry)

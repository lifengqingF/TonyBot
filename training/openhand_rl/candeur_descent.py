"""M7 only. Survey frame in mm, times in ms. No plant or contact inputs."""
import numpy as np
from .reduced18_visual_policy import ramp

# Max pickup advance after optical admission (ms), settling boost (A).
PROFILES = {"flowA":(17.,.065),"flowB":(25.,.090),"flowC":(30.,.115),"phaseG":(25.,.090)}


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


def pickup(shape, cue, u, end):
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
    blend = ramp(u,start,.036)
    load = base+blend*(ramp(u+advance*.001*pace,-.1664,.174)-base)
    trim = -.070*brake*(ramp(u,start,.012)-ramp(u,-.054,.018))
    trim += settle*pace*(ramp(u,-.054,.027)-ramp(u,.008,.048))
    return load-off,float(trim)

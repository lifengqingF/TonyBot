"""Isolated D5 landing. All dimensions in measured keyboard-frame mm."""
import numpy as np
from .reduced18_visual_policy import ramp

# Additional index spread, pickup, and wrist support in A.
CASES = {"aimD":(.012,0.,0.),"loadD":(.012,.036,.018),"driveD":(.018,.058,.030)}


FOLLOW = {"softD":(.014,.024,.016),"firmD":(.014,.030,.016)}
CASES.update(FOLLOW)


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
    if 0 not in driver.ready:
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
        a[0] += trim*(ramp(t,(when+2)*.001,.018)-ramp(t,6.722,.032))
    a[16] -= wrist*support*(ramp(t,start,.05)-ramp(t,6.86,.10))

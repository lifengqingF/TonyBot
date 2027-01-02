"""Optional M7/M8 changes to pairedG. Motor requests and optical markers only."""
import numpy as np
from .reduced18_visual_policy import ramp

# A of extension relief, peak M8 correction, reverse M7 target for optical abort
CASES = {"ease7":(.042,0.,-.12),"guide8":(0.,.012,-.12),
         "guard78":(.042,.012,-.12),"brake78":(.068,.018,-.19)}


def modify(driver,t,a):
    relief,side,_ = CASES[driver.fan_shape]
    if 0 not in driver.ready:
        return
    # Reduce extension after the main lift begins, then recover inactive current.
    end = t-driver.task[0].on-driver.task[0].hold
    a[6] += relief*(ramp(end,-.031,.043)-ramp(end,.024,.105))
    history = driver.feedback.get("survey",[])
    target = 0.
    if side and len(history)>=3 and 5.50<=t<=6.99:
        stamp,receipt,now = history[-1]
        before,_,prev = history[-3]
        age = receipt-stamp
        if (0<=t*1000-receipt<=30 and 0<=age<=45 and stamp-before==40 and
                "little" in prev and "little" in now):
            xyz = np.asarray(now["little"])
            rate = np.clip((xyz-prev["little"])/40,-.06,.06)
            x,y,z = xyz+age*rate
            # Small outward bias at rear of white row while the marker is low.
            lateral = ramp(47.5-x,0.,2.)
            rear = ramp(y,49.5,3.)
            low = 1-ramp(z,39.,6.)
            target = side*low*(.15+.85*rear*lateral)
    previous = getattr(driver,"guard_trim",0.)
    driver.guard_trim = float(previous+np.clip(target-previous,-.00022,.00022))
    a[7] += driver.guard_trim


def withdraw(driver,t):
    if driver.abort is None:
        driver.abort = t
    elapsed = t-driver.abort
    a = driver.last.copy()
    reverse = CASES[driver.fan_shape][2]
    # No assumption of zero arm weight. Maintain posture during early reversal.
    a[6] += (reverse-a[6])*ramp(elapsed,0.,.018)
    a[6] += (-.05-reverse)*ramp(elapsed,.036,.068)
    a[[0,2,4]] += (-.05-a[[0,2,4]])*ramp(elapsed,0.,.075)
    a[9:11] += (np.array([-.012,-.145])-a[9:11])*ramp(elapsed,0.,.075)
    a[12:17] *= 1-ramp(elapsed,.035,.15)
    return a

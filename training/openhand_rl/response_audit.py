"""Prospective relative response test. Accept only optical and current traces."""
import numpy as np


def signature(rows,current):
    # Compare loading and unloading at similar measured M1 currents.
    if len(rows)!=426 or any(not r[4] for r in rows):
        return None
    amps = {ms:v for ms,_,v in current}
    up,down,rest,after = [],[],[],[]
    for ms,_,_,z,*_ in rows:
        if ms<6600:
            rest.append(z)
        if ms>=7600:
            after.append(z)
        if ms in amps and .15<=amps[ms]<=.31:
            (up if ms<7030 else down).append(z)
    if min(map(len,(up,down,rest,after)))<10:
        return None
    delta = float(np.median(down)-np.median(up))
    noise = float(1.483*np.median(abs(np.array(rest)-np.median(rest))))
    residual = float(np.median(after)-np.median(rest))
    margin = max(.1,3*noise)
    predicted = "abstain"
    if abs(residual)<.15:
        if delta-margin>.20:
            predicted = "earlier"
        if delta+margin<.20:
            predicted = "later"
    return dict(delta_mm=delta,noise_mm=noise,residual_mm=residual,
                margin_mm=margin,predicted=predicted)

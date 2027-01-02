"""Bench only. Fixed 90 degree return guide with strain instrumented support."""
import numpy as np

E,L,W,H = 200e9,.008,.008,.002
K = E*W*H**3/(4*L**3)
STRAIN = 6*L/(W*H**2*E)
ROOT2 = np.sqrt(2.)


def install(m):
    j = m.tendon("in_index_flex_return").id
    k = m.tendon_stiffness[j]
    preload = -k*m.tendon_lengthspring[j,1]
    m.tendon_stiffness[j] = 1/(1/k+2/K)
    m.tendon_lengthspring[j,1] = -preload/m.tendon_stiffness[j]
    return dict(original_k=float(k),series_k=float(m.tendon_stiffness[j]),preload=float(preload))


def measure(rows,seed):
    # Transducer simulation only, separate from the causal packet decoder.
    rng = np.random.default_rng(seed+82400)
    gain = rng.uniform(.99,1.01)
    zero = rng.uniform(-.025,.025)
    filtered = play = 0.
    packets,offline = [],[]
    for i,row in enumerate(rows):
        t = i*.5
        if t<6300 or t>7900:
            continue
        proximal,distal = row[3],row[7]
        # Radial bearing load projected onto 90-degree bisector.
        strain = ROOT2*proximal*STRAIN
        play = min(max(play,strain-.4e-6),strain+.4e-6)
        filtered += (1-np.exp(-.5/.8))*(play-filtered)
        if t<6400:
            continue
        offline.append([t,round(float(proximal),7),round(float(distal),7)])
        if i%2==0:
            force = filtered*gain/STRAIN+zero+rng.normal(0,.025)
            code = round(min(60.,max(-1.,force))*50)
            packets.append([t,t+2,code])
    return dict(packets=packets,offline=offline)

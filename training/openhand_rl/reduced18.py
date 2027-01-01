"""H: static feasibility screens for TonyBot's reduced drive. SI units. No policy."""
from pathlib import Path
import hashlib
import json
import numpy as np

PROFILE = Path(__file__).resolve().parents[2] / "dist" / "drive2804.json"
P = json.loads(PROFILE.read_text(encoding="utf8"))
R = P["spool_radius"]
LIMIT = P["current_limit_A"] * P["torque_constant_Nm_A"]
PITCH = .0235
MOTORS = [f"{finger}_{axis}" for finger in ("index", "middle", "ring", "little")
          for axis in ("flex", "spread")] + [
    "thumb_opposition", "thumb_flex", "thumb_abduction",
    "shoulder_yaw", "shoulder_pitch", "shoulder_roll", "elbow",
    "forearm_roll", "wrist_pitch", "wrist_deviation"]


def pair(delta, route, preload=P["preload_N"]):
    """Inverse of T+/- = max(0, preload +/- k*(R*theta - route)).
    delta is the equilibrium load expressed as a tension difference, not a command.
    """
    k = P["cable_stiffness"]
    delta = np.asarray(delta)
    stretch = np.sign(delta)*np.maximum(abs(delta)/2, abs(delta)-preload)/k
    theta = (route + stretch)/R
    plus = np.maximum(0., preload+k*stretch)
    minus = np.maximum(0., preload-k*stretch)
    ok = (abs(theta) <= P["spool_limit"]) & (abs(delta)*R <= LIMIT)
    return theta, plus, minus, ok


def digit(force=.4905, scale=1., preload=P["preload_N"]):
    """One passive three-hinge digit. Solve equilibrium at 10 mm vertical dip.
    Straight neutral pose, perfect gravity balance, vertical key reaction.
    """
    length = np.array([.045, .025, .018])
    arms = scale*np.array([.010, .005, .002])
    spring = np.array([.12, .075, .05])
    def solve(delta):
        q = np.zeros(3)
        for _ in range(100):
            horizontal = length*np.cos(q.cumsum())
            lever = horizontal[::-1].cumsum()[::-1]
            candidate = (delta*arms - force*lever)/spring
            updated = np.clip(candidate, [-.55, 0, 0], [1.35, 2.1, 1.35])
            if np.max(abs(updated-q)) < 1e-12:
                break
            q = updated
        residual = delta*arms - spring*q - force*(length*np.cos(q.cumsum()))[::-1].cumsum()[::-1]
        assert np.allclose(q, np.clip(q+residual/spring, [-.55,0,0],[1.35,2.1,1.35]), atol=1e-9)
        return q, float(length @ np.sin(q.cumsum()))
    lo, hi = 0., LIMIT/R
    for _ in range(40):
        mid = (lo+hi)/2
        if solve(mid)[1] < .010:
            lo = mid
        else:
            hi = mid
    q, dip = solve(hi)
    theta, a, b, ok = pair(hi, arms @ q, preload)
    reach = float(length @ np.cos(q.cumsum()))
    spread = np.arcsin(min(1., PITCH/max(reach, 1e-9)))
    _, _, _, side_ok = pair(.04*spread/.007, .007*spread, preload)
    return dict(load_N=force, arm_scale=scale, preload_N=preload, signed_dip_mm=dip*1000, flex_deg=np.degrees(q).tolist(),
                spread_deg=float(np.degrees(spread)), spool_rad=float(theta),
                tension_N=[float(a),float(b)], torque_Nm=float(R*hi),
                feasible=bool(ok and side_ok and spread <= .52 and abs(dip-.010)<1e-6))


def thumb():
    """Three passive command modes, no contact. Sample reachable tip centres.
    Opposition yaw also pronates the thumb. MCP/IP share one flexor.
    """
    yaw, flex, abd = np.meshgrid(np.linspace(-.95,.95,77), np.linspace(0,1.8,73),
                                 np.linspace(-.75,1.25,81), indexing="ij")
    modes = np.stack([yaw,flex,abd],axis=-1)
    # Effective spring and excursion in each coupled coordinate.
    arms = np.array([.008,.010,.007])
    _, _, _, ok = pair(modes*np.array([.035,.04,.04])/arms, modes*arms)
    valid = ok.all(axis=-1)
    roll = .6*yaw
    forward = .036+.025*np.cos(flex)+.020*np.cos(1.65*flex)
    down = .025*np.sin(flex)+.020*np.sin(1.65*flex)
    x = -np.sin(roll)*down
    y = np.cos(abd)*forward - np.sin(abd)*np.cos(roll)*down
    z = -np.sin(abd)*forward - np.cos(abd)*np.cos(roll)*down
    tip = np.stack([np.cos(yaw)*x-np.sin(yaw)*y,
                    np.sin(yaw)*x+np.cos(yaw)*y,z],axis=-1)[valid]
    results = []
    for shift in (0, 1, 2, 3):
        target = np.array([(3-shift)*PITCH,.050,-.030])
        errors = np.linalg.norm(tip-target,axis=1)
        i = errors.argmin()
        results.append(dict(palm_shift_mm=shift*PITCH*1000,
                            geometric_lower_bound_mm=float(max(0,np.linalg.norm(target)-.081)*1000),
                            nearest_mm=float(errors[i]*1000), angles_rad=modes[valid][i].tolist()))
    return results


def arm(balance):
    """Two passive links in a vertical plane. Elbow-down branch.
    Ideal gravity cancellation fraction. No active torque except via cable pairs.
    """
    L, g = .32, 9.81
    upper, lower, hand = .15, .12, .30
    results = []
    for distance in (.30,.40,.50,.60):
        z = -.10
        elbow = 2*np.arccos(np.hypot(distance,z)/(2*L))
        shoulder = np.arctan2(z,distance)-elbow/2
        q = np.array([shoulder,elbow])
        x1,x2 = L*np.cos([shoulder,shoulder+elbow])
        gravity = g*np.array([upper*x1/2+lower*(x1+x2/2)+hand*(x1+x2),
                              (lower/2+hand)*x2])
        delta = (1-balance)*gravity/.025
        theta, a, b, ok = pair(delta,.025*(q-np.array([-.9,1.5])))
        within = -1.6<=shoulder<=.5 and 0<=elbow<=2.5
        results.append(dict(reach_mm=distance*1000, balance=balance,
                            motor_Nm=(delta*R).tolist(), spool_rad=theta.tolist(),
                            slack_sides=int(((a==0)|(b==0)).sum()),
                            feasible=bool(within and ok.all())))
    return results


def report():
    return dict(status="H / static only", motors=dict(enumerate(MOTORS,1)),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                profile_sha256=hashlib.sha256(PROFILE.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                digit=[digit(f,s,p) for s,p in ((1.,.3),(1.,3.),(1.5,.3),(1.5,3.),(1.5,3.5)) for f in (.4905,1.)], thumb=thumb(),
                arm=[row for b in (.8,.9,.95) for row in arm(b)])


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))

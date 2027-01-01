"""H: reduced18 differential drives. SI, rotor torque inputs only."""
import xml.etree.ElementTree as ET
import numpy as np
from .reduced18 import P, R, MOTORS

add = ET.SubElement
DT = .0005
KT = P["torque_constant_Nm_A"]
MAX_I = P["current_limit_A"]


def drives(root, specs, stiffness=P["cable_stiffness"]):
    world = root.find("worldbody")
    tendons = add(root, "tendon")
    actuators = add(root, "actuator")
    for index, preload, routing in specs:
        name = MOTORS[index-1]
        rotor = add(world, "body", name=name, pos=f"{index*.02} -.4 .1")
        inertia = P["inertia"]
        add(rotor, "inertial", pos="0 0 0", mass=".025",
            diaginertia=f"{inertia} {inertia} {inertia}")
        limit = P["spool_limit"]
        add(rotor, "joint", name=name, axis="0 0 1", range=f"-{limit} {limit}",
            damping=".00006", solreflimit=".002 1")
        add(actuators, "motor", name=name, joint=name, gear=str(KT),
            ctrlrange=f"{-MAX_I} {MAX_I}")
        for sign, suffix in [(1, "_pull"), (-1, "_return")]:
            # Signed excursions. Slack between unreachable lower bound and
            # unloaded length. No velocity force on a slack branch.
            tendon = add(tendons, "fixed", name=name+suffix,
                         stiffness=str(stiffness), springlength=f"-1.5 {-preload/stiffness}")
            add(tendon, "joint", joint=name, coef=str(sign*R))
            for joint, radius in routing.items():
                add(tendon, "joint", joint=joint, coef=str(-sign*radius))


class Drive:
    def __init__(self, model, data):
        self.m, self.d = model, data
        self.ids = model.actuator_trnid[:, 0]
        self.q = model.jnt_qposadr[self.ids]
        self.v = model.jnt_dofadr[self.ids]
        self.temp = np.full(model.nu, P["ambient_C"])
        self.peak = dict(amps=0., Nm=0., rad_s=0., rad=0., tension_N=0.,
                         min_N=1e9, volts=0., temp_C=0., slack_steps=0)

    def tensions(self):
        # MuJoCo fixed spring uses the upper deadband edge while taut.
        return np.maximum(0., self.m.tendon_stiffness *
                          (self.d.ten_length - self.m.tendon_lengthspring[:, 1]))

    def sensors(self, force):
        return (np.round(self.d.qpos[self.q], 3), np.round(self.tensions(), 2),
                round(force, 2))

    def apply(self, request):
        speed = self.d.qvel[self.v]
        emf = KT*speed
        resistance = P["phase_resistance_ohm"]
        limit = MAX_I*np.clip((P["cutoff_C"]-self.temp) /
                              (P["cutoff_C"]-P["derate_C"]), 0., 1.)
        lo = np.maximum(-limit, (-P["bus_V"]-emf)/resistance)
        hi = np.minimum(limit, (P["bus_V"]-emf)/resistance)
        if np.any(lo > hi) or not np.isfinite(request).all():
            raise ValueError("drive outside electrical envelope")
        current = np.clip(request, lo, hi)
        self.d.ctrl[:] = current
        heat = current**2*resistance - (self.temp-P["ambient_C"])/P["thermal_resistance_C_W"]
        self.temp += DT*heat/P["thermal_capacity_J_C"]
        tensions = self.tensions()
        for key, x in dict(amps=current, Nm=current*KT, rad_s=speed,
                           rad=self.d.qpos[self.q], tension_N=tensions,
                           volts=emf+current*resistance, temp_C=self.temp).items():
            self.peak[key] = max(self.peak[key], float(abs(x).max()))
        self.peak["min_N"] = min(self.peak["min_N"], float(tensions.min()))
        self.peak["slack_steps"] += int(tensions.min() == 0)


class Servo:
    """Encoder finite difference and measured differential load compensation."""
    def __init__(self, n):
        self.last = np.zeros(n)
        self.speed = np.zeros(n)

    def command(self, sensors, goal):
        q, tension, force = sensors
        self.speed = .6*self.speed + .4*(q-self.last)/.001
        self.last = q
        load = R*(tension[::2]-tension[1::2])
        torque = .075*(goal-q) - .00125*self.speed + .75*load
        if force > 2.5:
            torque[0] = min(0., torque[0])
        return np.clip(torque/KT, -MAX_I, MAX_I)


def ramp(t, start, width):
    x = min(1., max(0., (t-start)/width))
    return x*x*(3-2*x)

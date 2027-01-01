"""Inner-loop sensitivity model. No driver data is returned to the policy."""
from dataclasses import dataclass,asdict
import numpy as np
from .reduced18_drive import P,DT,KT,MOTORS


@dataclass(frozen=True)
class Profile:
    poles_pairs: int = 7
    bits: int = 14
    inl_deg: float = 1.5
    offset_deg: float = .25
    jitter_us: float = 2.
    propagation_us: float = 5.
    extra_us: float = 0.
    timeout_us: float = 160.
    tau_us: float = 125.
    fault: str = "none"
    motor: int = 1
    start_ms: int = 4140
    bad_frames: int = 0


PROFILES = {
    "ssi":Profile(),
    "aligned":Profile(inl_deg=0.,offset_deg=0.),
    "bias":Profile(offset_deg=2.),
    "aged":Profile(extra_us=500.,timeout_us=700.),
    "crc1":Profile(fault="crc",bad_frames=1),
    "crc8":Profile(fault="crc",bad_frames=8),
    "stale":Profile(fault="frozen_stamp",bad_frames=8),
    "missing":Profile(fault="no_frame",bad_frames=8),
    "thumb":Profile(fault="crc",motor=11,start_ms=3240,bad_frames=8),
}


def quantized(theta,bits):
    tick = 2*np.pi/(1<<bits)
    return (np.rint(theta/tick)%(1<<bits))*tick


def decode(now,code,stamp,previous,*,present=True,crc_ok=True):
    """Hold last valid sample on failed decoder flags or nonmonotonic local time."""
    if present and crc_ok and previous[1]<stamp<=now and np.isfinite(code):
        return code,stamp,False
    return previous[0],previous[1],True


class LocalFOC:
    """Eight 62.5 us current intervals per physics step. Times here are us."""
    h = 62.5

    def __init__(self,profile,seed):
        self.spec = s = PROFILES[profile]
        self.profile = profile
        assert abs(DT*1e6-8*self.h)<1e-8
        rng = np.random.default_rng(seed+750000)
        self.rng = rng
        self.phase = rng.uniform(-np.pi,np.pi,18)
        self.offset = rng.choice([-1.,1.],18)*np.deg2rad(s.offset_deg)
        self.tick = np.arange(8)[:,None]*self.h
        self.base_age = s.propagation_us+6*(4-np.arange(18)%4)+s.extra_us
        self.previous = np.zeros(18)
        self.prev2 = np.zeros(18)
        self.amps = np.zeros(18)
        self.decay = np.exp(-(self.tick+self.h*.5)/s.tau_us)
        self.last_code = self.last_stamp = None
        self.trip_us = None
        self.rejected = 0
        self.bad = set()
        self.count = 0
        self.columns = ("max_age_us","peak_electrical_deg","peak_current_A",
                        "peak_torque_mNm","peak_error_mNm","peak_vector_V")
        self.maxima = np.zeros((len(self.columns),18))
        self.square = np.zeros((3,18))
        self.trace = []

    def frame(self,us,q,v):
        s = self.spec
        ticks = us+self.tick
        age = self.base_age+self.rng.uniform(-s.jitter_us,s.jitter_us,(8,18))
        stamps = ticks-age
        # Sensor simulator only. Interpolate prior physics intervals and
        # use first-order motion within the pending interval.
        dt = stamps-us
        true = np.where(dt>=0,q+v*dt*1e-6,
               np.where(dt>=-500,q+(q-self.previous)*(dt/500),
                        self.previous+(self.previous-self.prev2)*((dt+500)/500)))
        self.prev2,self.previous = self.previous,q.copy()
        measured = true+np.deg2rad(s.inl_deg)*np.sin(2*true+self.phase)
        code = quantized(measured,s.bits)
        j = s.motor-1
        start = s.start_ms*1000
        if s.bad_frames and us+500>start and us<start+self.h*s.bad_frames:
            for b,t in enumerate(ticks[:,0]):
                if start<=t<start+self.h*s.bad_frames:
                    # Transport injection at the decoder boundary. A repeated
                    # valid angle with a fresh timestamp is not detectable here.
                    if s.fault not in ("crc","no_frame","frozen_stamp"):
                        raise ValueError(s.fault)
                    prev = (code[b-1,j],stamps[b-1,j]) if b else (self.last_code,self.last_stamp)
                    stamp = prev[1] if s.fault=="frozen_stamp" else stamps[b,j]
                    code[b,j],stamps[b,j],rejected = decode(
                        t,code[b,j],stamp,prev,present=s.fault!="no_frame",crc_ok=s.fault!="crc")
                    self.rejected += int(rejected)
            age = ticks-stamps
        self.last_code,self.last_stamp = code[-1,j],stamps[-1,j]
        if self.trip_us is None:
            stale = np.flatnonzero(age[:,j]>s.timeout_us)
            if stale.size:
                self.trip_us = float(ticks[stale[0],0])
                self.bad.add("encoder_trip")
        # Physical projection onto rotor q axis, never used for feedback.
        theta = q+v*(self.tick+self.h*.5)*1e-6
        err = (s.poles_pairs*(code+self.offset-theta)+np.pi)%(2*np.pi)-np.pi
        return age,err

    def apply(self,i,drive):
        d = drive.d
        s = self.spec
        us = i*500
        target = d.ctrl.copy()
        v = d.qvel[drive.v]
        age,err = self.frame(us,d.qpos[drive.q],v)
        # First-order identified-response placeholder. Current magnitudes
        # here use signed q-axis convention. No phase sensor enters policy.
        current = target+(self.amps-target)*self.decay
        end = target+(self.amps-target)*np.exp(-500/s.tau_us)
        j = s.motor-1
        if self.trip_us is not None:
            on = max(0.,self.trip_us-us)
            initial = target[j]+(self.amps[j]-target[j])*np.exp(-on/s.tau_us)
            times = self.tick[:,0]+self.h*.5
            cut = times>on
            current[cut,j] = initial*np.exp(-(times[cut]-on)/s.tau_us)
            end[j] = initial*np.exp(-(500-on)/s.tau_us)
        current_peak = np.maximum(np.abs(current).max(axis=0),np.maximum(abs(end),abs(self.amps)))
        self.amps = end
        projected = current*np.cos(err)
        self.tracked,self.torque_current = current,projected
        volts = KT*abs(v)+P["phase_resistance_ohm"]*current_peak
        if np.any(current_peak>drive.axis_caps+1e-9):
            self.bad.add("foc_current")
        if np.any(volts>P["bus_V"]+1e-9):
            self.bad.add("foc_voltage")
        # Replace ideal I²R term with inner current estimate, leave original
        # temperature derating and rejected-setpoint accounting in place.
        loss = np.mean(current**2,axis=0)
        drive.temp += DT*P["phase_resistance_ohm"]*(loss-target**2)/P["thermal_capacity_J_C"]
        error = projected-target
        self.square += np.array([loss,np.mean(error**2,axis=0),np.mean((current-projected)**2,axis=0)])
        self.count += 1
        peaks = np.array([age.max(axis=0),np.rad2deg(abs(err).max(axis=0)),current_peak,
                          1000*KT*abs(projected).max(axis=0),1000*KT*abs(error).max(axis=0),volts])
        np.maximum(self.maxima,peaks,out=self.maxima)
        if s.bad_frames and abs(us-s.start_ms*1000)<=2000:
            for b,t in enumerate(self.tick[:,0]):
                self.trace.append([us+t,age[b,j],np.rad2deg(err[b,j]),target[j],
                                   current[b,j],projected[b,j]])
        return projected.mean(axis=0)

    def report(self,drive):
        rms = np.sqrt(self.square/self.count)
        return dict(profile=self.profile,assumptions=asdict(self.spec),rejected=self.rejected,
                    trip_us=self.trip_us,errors=sorted(self.bad),trace=self.trace,
                    axes={n:dict(zip(self.columns,self.maxima[:,j].tolist()),
                                cap_A=float(drive.axis_caps[j]),current_rms_A=float(rms[0,j]),
                                torque_error_rms_mNm=float(1000*KT*rms[1,j]),
                                angle_loss_rms_mNm=float(1000*KT*rms[2,j]))
                          for j,n in enumerate(MOTORS)})

// Two independent direct-drive rotors per fingertip. SI units throughout.
// Linearized finger: 25 mm cable moment arm / 50 mm fingertip lever.
const ratio = 0.5;
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));

export function createPair(p) {
  const r = p.spool_radius, k = p.cable_stiffness, kt = p.torque_constant_Nm_A;
  const rotors = [1, -1].map(sign => ({
    sign, angle_rad: p.preload_N / (k*r), speed_rad_s: 0,
    temperature_C: p.ambient_C, energy_J: 0
  }));
  return function step(command, x, v, dt) {
    let force = 0;
    for (const m of rotors) {
      const {sign, angle_rad: a, speed_rad_s: w} = m;
      const stretch = r*a - sign*ratio*x;
      const rate = r*w - sign*ratio*v;
      const tension = stretch > 0 ? Math.max(0, k*stretch + p.cable_damping*rate) : 0;
      force += sign*ratio*tension;
      // Active payout allows the return tendon to track the probe.
      const target = p.preload_N + (sign > 0 ? command/ratio : 0);
      const torque = r*target - 0.00024*w;
      const derate = clamp((p.cutoff_C-m.temperature_C)/(p.cutoff_C-p.derate_C), 0, 1);
      const limit = kt*p.current_limit_A*derate;
      const available = limit*clamp(1-Math.abs(w)*kt/p.bus_V, 0, 1);
      const applied = clamp(torque, w < 0 ? -available : -limit, w > 0 ? available : limit);
      const current = applied/kt;
      const loss = current**2*p.phase_resistance_ohm;
      m.temperature_C += dt*(loss-(m.temperature_C-p.ambient_C)/p.thermal_resistance_C_W)/p.thermal_capacity_J_C;
      m.energy_J += dt*(loss + Math.max(0, applied*w));
      m.speed_rad_s += dt*(applied-r*tension-0.00008*w)/p.inertia;
      m.angle_rad = clamp(a+dt*m.speed_rad_s, -p.spool_limit, p.spool_limit);
      const stop = Math.abs(m.angle_rad) >= p.spool_limit;
      if (stop && m.angle_rad*m.speed_rad_s > 0) m.speed_rad_s = 0;
      Object.assign(m, {tension_N:tension, current_A:current, loss_W:loss,
        limited:Math.abs(torque-applied)>1e-9, stop, slack:tension===0});
    }
    return {command_N:command, force_N:force, motors:rotors.map(m=>({...m}))};
  };
}

"""Run from training with python -m openhand_rl.test_2804 (no saved policy needed)."""
import numpy as np
import torch
from .piano_spool_scale import direct_drive_2804, SpoolParams, SupplyLimits, RealisticSpoolPiano

def main():
    spool, supply = direct_drive_2804(SpoolParams(), SupplyLimits())
    assert np.isclose(spool.motor_stall_Nm, .045)
    # Constant balanced wrist commands isolate the spool actuators.
    plant = RealisticSpoolPiano(roll_net=lambda obs: torch.full((2,), .25),
        driven=(0,1,2,3,4), pitch=True, spool=spool, supply=supply, seed=42)
    plant.start_realism()
    for _ in range(250):
        plant.step()
    report = plant.drive_report()
    assert np.isfinite(plant.data.qpos).all()
    assert np.all(plant.data.actuator_force[plant.pulls] <= 1e-9)
    assert 0 < plant.max_phase_current <= .750001
    assert 0 < plant.max_bus_command <= supply.bus_W + 1e-6
    assert plant.max_temp > supply.ambient_C
    print('PASS native 2804', report['physical_spools'], plant.max_phase_current, plant.max_temp)

if __name__ == '__main__':
    main()

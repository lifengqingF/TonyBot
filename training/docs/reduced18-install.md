# Camera synchronization and mounting errors

The camera installation tests build on the [dual-view experiments](reduced18-witness.md).
From training use empty output directories. For the original source hashes
of the synchronization and mounting batches use commit 265967e.

    python -m openhand_rl.reduced18_install SYNC --faults
    python -m openhand_rl.reduced18_install MOUNT
    python -m openhand_rl.install_report installation.html

Both fixtures known to lose the thumb marker (20305500 crossing and
20306420 scale) used the high-side assembly at 40 ms primary latency.
The synchronized 63° view restored identity in both. A missing backup
and a genuinely rendered backup from the simulation step 1 ms earlier
both latched an abort in each case. There was no subsequent strike or
new contact in these four cases, and no pad contact after key-off.
Minimum gap during an abort was 1.922 mm. These are musical failures.
The skew test models noncoincident captures with accurate timestamps.
A clock reporting false synchronization would evade this test. Hardware
needs a shared exposure trigger and independently verified clock alignment.

The plate check accepted ±0.5 mm common lateral translation or ±1° elevation
changes about the same look-at point. It rejected ±1 mm and ±2° in the
unmodified renderer. The two limits were varied separately. The elevation
perturbation moves each optical center on its 300 mm arc. These are
sampled outcomes of the chosen fiducial gate, not hardware tolerances.

All five accepted placements were tested at 40 ms, with the same two
seeds (20307000–001) and nominal, low and high combined mechanical errors.
29/30 scales sustained all notes. On the right-shifted low-side fixture
20307000 the primary thumb centroid was −9.81 px at receipt 3100 ms.
The target was −1.7 px, so readiness correctly withheld the F4 strike.
This shows why passing a static plate check cannot establish dynamic reach.

## Opt-in thumb lead

    python -m openhand_rl.reduced18_install PILOT --lead --mounts right
    python -m openhand_rl.reduced18_install FRESH --lead --seed 20307100
    python -m openhand_rl.reduced18_install RECHECK --lead --faults

The empirical 900 ms approach correction measures mean horizontal
marker position of the middle, ring and little fingers at E4 + 590 ms.
A lag below column 7 px by up to 1 pixel adds up to −0.010 A of thumb
opposition during E4 + 640–820 ms. The controller receives no mount
offset, tilt, geometry, tendon or key measurements. No altered readiness
thresholds. The gesture ends before the planned F4 key-on.

All six matched right-shifted trials passed. On the previous failure
the centroid was −9.37 px at 3100 ms (7.67 px error). The minimum gap
among those six was 1.989 mm between ring and middle pads. This sub-2 mm
result remains a clearance warning. The static board and the empirical
pixel reference assume a repeatable workspace, renderer optics and
lighting. Do not treat pixel centroids as physical clearance measurements.

The report reads the archived install-* folders from training/artifacts/
reduced18. The fresh screen repeats the same three profiles at five
placements on two new seeds, 20307100 and 20307101. Its trial count
measures performance across matched conditions, not 30 independent builds.

The 30 fresh scales sustained all 240 actual simulated key pairs, with
146–173 ms holds, 14 ms maximum event error, 1.741 N peak and 2.226 mm
minimum every-step gap at thumb/middle. One nominal-camera stackHi run
used the alternate view (20307100). The fault recheck matched the two
synchronized successes and four clean deliberate aborts. No claim of
physical synchronization accuracy, mechanical safety or faster tempo.

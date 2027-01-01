# Passive shoulder support and faster thumb crossing

Use training as the working directory. For example, with a new output directory

    python -m openhand_rl.reduced18_margin OUT scale --radius 42 --profile clearance --beat 1000 --cap .675 --seed 20301200 --count 8 --workers 4
    python -m openhand_rl.tempo_audit OUT
    python -m openhand_rl.sector_report report.html

The default original profile keeps the f93378c mechanics. For exact historical
source hashes use that commit. The passive profile changes support only.
The clearance profile uses the same springs and adds timed motor pulses at
1000 ms. All retain the task clock, visual permission and scoring. Force,
joint coordinates, tendon tension and contact are unavailable to the policy.

## Local fit

Reconstructed from Tony's equations, without importing his cloud bundle.
Before building each fixture a separate neutral CAD model (seed 20295400)
supplies a fixed bias and central-difference gravity torque Jacobian J
at ±0.0001 rad. K = diag(k) − (J + transpose(J))/2. Subtract the absolute
off-diagonal contributions over 1e−5 from each participating diagonal.
Two opposing spring routes realize each cross term with 2 N preload per
branch. Pitch/elbow uses 25 mm, roll/turn, roll/deviation and turn/deviation
use 12 mm. The last three use opposite joint signs. The fitted turn diagonal
is 2.832452 Nm/rad. Run python -m openhand_rl.reduced18_sector_balance to
print the values. No dynamic gravity lookup or active pose correction.
Tests check the reconstructed stiffness, all 44 tendons, 18 motors and
zero body gravity compensation. Passive branches share the slack audit.

The model assumes a stiff, preloaded arm in the local piano workspace.
It has no added support friction model or mounting inertia. Large pitch
excursions, fatigue, calibration error, actual spring routing, mechanical
clearance and continuous thermal limits remain unverified.

## Runs

Each batch uses eight consecutive seeds. Logs are in artifacts/reduced18
with prefix balance-. Use commit 7910b96 for the first two source hashes.

| Suffix | Profile | Beat ms | Cap A | First seed |
|---|---|---:|---:|---:|
| nominal | passive | 1200 | .75 | 20301000 |
| cool | passive | 1200 | .675 | 20301100 |
| fast-cool | clearance | 1000 | .675 | 20301200 |
| fast-normal | clearance | 1000 | .75 | 20301300 |
| loss (mode loss) | clearance | 1000 | .675 | 20301400 |

At 1200 ms all 16 passed including continuous contact, 146–174.5 ms holds,
15.5 ms worst event error, 1.747 N peak, 1.958 mm minimum sampled gap.

Development at 1000 ms, .675 A started at 20298500. The bal-dev pair used
passive with old pulses and reproduced the C5 interruption. In clr-dev
the same pair used the first index lift and little-finger shaping only.
It fixed contact but one F4 hold reached 180.5 ms. To reconstruct that
policy remove the second index lift through the end of the thumb delay
block in reduced18_clearance.py. The final b-dev quartet added the second
lift and delayed thumb attack 4 ms while keeping the release clock.
All four passed. For 20298500 the minimum thumb–index separation rose
from .435 to 1.647 to 3.003 mm across those versions. Measurements use
all 16 thumb/index geometry pairs every .5 ms. The original all-finger
20 ms samples and every-step physical collision checks remain in place.

Fresh 1000 ms results were 8/8 per cap with all 128 press/release pairs
sustained, 146.5–176.5 ms holds, 17 ms worst error and 1.708 N peak rounded
up. Minimum sampled all-finger gap was 2.648 mm and minimum every-step
thumb/index gap was 2.995 mm. Peak current was .640 A without clipping.
M12 peak .48244 A leaves .09705 Nm ideal yaw reserve under derating.
No added parasitic load was tested. Both caps exceed peak demand.

All eight separate loss tests on the short crossing intentionally failed
musical completion with stale, sequence and unready flags. No collision,
slack, post-release contact or other physical fault was reported. Camera
delivery stopped at offsets −30, 10, 50, 90, 110, 130, 150 and 170 ms
from F4. These tests do not establish safety for arbitrary packet loss.

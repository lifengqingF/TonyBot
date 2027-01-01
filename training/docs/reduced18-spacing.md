# Inactive-finger clearance at 900 ms

The opt-in Spacing controller extends the 695ae3c lead policy. Only middle
and ring spread currents change. All original camera and musical gates
remain. The evaluator checks all 160 pairs of finger geometries each
0.5 ms and logs a minimum, time and geometry names per finger pair in
config.pair_gaps. All positions for scoring come from the plant. Control
receives only atomic RGB detections with capture and receipt times.

A −.018 A middle spread pulse starts 15 ms after F4. A .003 A pulse
in the opposite direction before G4 makes room for the index. Ring
spread increases by .011 A starting 360 ms before G4. The gestures
are timed relative to the score. They do not use contact or clearance
feedback. A nominal 3 mm gap is an engineering review target. No new
acceptance rule was added. Distances are model geometry, not measured
hardware accuracy or verified manufacturing tolerances.

## Reproduce from training

    python -m openhand_rl.spacing_trial CHECK pilot
    python -m openhand_rl.spacing_trial BACKUP backup
    python -m openhand_rl.spacing_trial MOUNT mount
    python -m openhand_rl.spacing_trial JITTER jitter
    python -m openhand_rl.spacing_trial STOP stop
    python -m openhand_rl.spacing_report report.html

Use a new directory for each run. The report reads the saved spacing-*
directories in artifacts/reduced18. The controller and checks use the
same 42 mm passive plant, 18 motors, 0.675 A limit and synchronized
witness protocol as the [installation study](reduced18-install.md).

- Pilot and check replay four full scales and two crossings. The first
  policy is in spacing-pilot/policy.txt. Its minimum was 2.906 mm at
  middle/index. The second version increased minimum separation to
  3.238 mm. Left stackHi seed 20307100 went from 2.226 to 3.568 mm
  at thumb/middle. Right stackLo seed 20307000 went from 1.989 to
  3.981 mm at ring/middle. These comparisons are on the same fixtures.
- Backup deliberately drops the primary thumb after detection at
  F4 + 110 ms. Both old dropout fixtures now keep their thumb visible
  with the new movement, so ordinary runs no longer exercise that path
  reliably. The records preserve the five identities before injection.
  The synchronized second image must be complete. Missing and 1 ms
  early secondary exposures must cause physical containment and musical
  failure. The new motor gestures never depend on which test runs.
- Mount repeats three combined mechanical profiles, five camera placements
  and 40 ms delivery, using 20308000 and 20308001. Jitter uses 20308100–103
  with nominal mounts across those same three profiles and 35–45 ms ages.
  Stop uses two other seeds starting at 20308200, three profiles and the
  five 60 ms interruption timings of the earlier 900 ms screen. These are
  matched comparisons with repeated seeds within each batch.

## Fresh results

The fixed mounting study sustained 30/30 scales (minimum overall gap
3.383 mm). All 12 jitter scales sustained with minimum gap 3.215 mm.
Across these 42 simulations on six independent fixtures, the closest
thumb/middle distance was 3.635 mm and ring/middle reached 3.243 mm.
All 336 registered pairs met the contact and timing gates. Durations
were 145.5–171 ms, worst event error 14.5 ms and peak 1.706 N rounded up.
Neither batch used a backup frame. The six forced primary dropout trials
verified two synchronized recoveries and four clean identity aborts with
minimum gap 3.227 mm. The four aborts fail the musical criterion.

All 30 camera stops were physically contained and musically failed.
The early group still has a 2.046 mm thumb/middle minimum during abort.

Use fb3df7e for the original screens. The updated early abort adds
−.032 A of middle and index spread over the same 75 ms. Only this abort
window changes. Replay with python -m openhand_rl.spacing_trial EARLY early
or run the reserve batch with python -m openhand_rl.spacing_trial RESERVE reserve.
All six matched early stops were clean and the minimum gap increased to
2.550 mm. New seeds 20308300–301 also had six clean stops with minimum
2.516 mm. Both are below 3 mm and remain clearance warnings.

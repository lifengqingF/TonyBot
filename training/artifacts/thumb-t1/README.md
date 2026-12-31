# T1 thumb-specific learned controller passed

Actual T0 opposed-thumb model (25 axes), full five-digit geometry present
through all single-thumb trials, actual black/white contacts, no direct
key commands. The four normal digits retain previous P1 model SHA
37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863.
Thumb separately learned 14->48->48->1 depth increment policy at 5ms from 120
physical teacher trials (20 each color/speed cohort), 16,320 measured command
examples, 100 epochs, MSE .01110 -> .001468. Thumb policy SHA
d1ce461f1fccb70eb455751a871252a57b1f7bff317e1144df0f0d5314c78199.
Source def6b01cda0e0644f11ba130d3a88a976ec1a88e clean training and
evaluation. Teacher black vs white speed envelope calibrated separately,
same frozen actual threshold speed bands 50–85 / 88–135 / 135–195 mm/s.
Analytic palm movement and IK remain; axial CMC roll held at zero in
keyboard press strategy; not yet trained thumb-index object pinch.

Dev seed20270124 48/48; independent seed20270125 300/300 complete,
50 trials per color/speed cohort, all 600 on/off events matched. Zero missed,
extra, wrong, nonpad, inter-finger contacts or per-key 4N simulated
force breach; all rearmed, peak1.921N. Actual key velocity
medians white64.73 /100.86 /150.27, black69.83 /102.58 /163.25 mm/s.
p50/p95 press after spatial preparation115/199ms, release55/60ms.
Key load varied nominally (47.5–52.5g down,23.75–26.25g up), yaw both signs,
command speed variation and target keys randomized across 32-key field.
Six actual learned-policy silent six-view traces delivered, one each
color/speed. All model weights, actual demonstration samples and report
available in archive. Next T2 thumb-index intentional force-controlled
pinch, hold and release of simple simulated object; preserve T0/T1.

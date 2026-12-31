# 5-finger and wrist feasibility (developer cases, not held-out)
Model T reference 4 fingers × 2 passive joints, one common motor plus scripted external lift, object 6 DOF: nv=15/nu=2. Add one wrist yaw hinge preserves existing 4 fingers: nv=16/nu=3. Five-finger proxy uses five radial two-link underactuated fingers, five independent tendons, one wrist yaw and lift: nv=18/nu=7 (six controlled hand/wrist actuators; lift separately scripted). This is a radial proxy, not human or hardware geometry.

Six-view geometry per view = 13 object + 3 points ×3 coordinates ×finger count: 49→58, two frames and six views 588→696 float32. Example full observation with 5 finger forces/tensions and explicit wrist pose/goal ~790–830 values vs V4 637. Naive 5 bins/actuation 5→5^6=15,625 combinations; structured continuous targets avoid enumeration. Object yaw is separate from cylinder axis feature; local pose drift measured in palm frame, world yaw separately.

Measured five dev scenarios, seed55001, 30° wrist command, dt2ms/control50ms:
| Variant | Success | Control steps/s | Physics steps/s | Median rotation local drift (mm) | Object angle error (deg) |
|---|---:|---:|---:|---:|---:|
| Four locked |5/5|178.17|24421|1.169|~0 |
| Four wrist rule |5/5|172.83|21219|1.700|0.0176 |
| Four wrist + V4.1 learned grip |5/5|166.59|21927|1.699|0.0176 |
| Five wrist rule |5/5|159.53|22585|0.930|0.0173 |

Five vs four measured control throughput decrease 10.5%, physics step throughput decrease 7.5% on this simple dev workload, not a guaranteed training cost. Scripted wrist trajectory and force rule on five fingers do not constitute a learned wrist or whole five-finger policy. Rule success criteria clearance>8mm, no ground support, local drift<3mm, relative rotation slip<8deg, wrist error<3deg, world-object rotation error<5deg and peak total normal force<=12N simulation limit. No real hardware claims.

References: https://www.eng.yale.edu/grablab/openhand/model_t.html ; https://mujoco.readthedocs.io/en/stable/computation/index.html ; https://openai.com/index/learning-dexterity/

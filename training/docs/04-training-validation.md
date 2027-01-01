# 04 训练方法、实验设计与验收

## 1. 课程
A. 独立抓握/保持/释放与腕转动：历史四指、五指模型；先停用像素，见 training/README.md。历史语义训练曾用精确仿真几何，须当作 oracle 对照。
B. 琴键力学：单键、重复击键、邻键与 idle；验证真实开关及复位。
C. 单指：各指独立垂直按压、释放，学习局部闭环；不同重量、初始角度、接触负载。拇指独立对掌/屈曲，单指扩指夹指。
D. 腕：单独 roll、pitch 与 XYZ/yaw，双侧张力、运动误差、反向与复位，然后与单指协作；检查过腕耦合。
E. 组合：C-D-E，E->F 拇指下穿，F->G 恢复，G-A-B-C，最后八音全部在固定节拍。阶段不可凭一个合成动画跳过。
F. R4 严格传感与指令接口，先复现较慢基准，再降节拍并提高域扰动，最终独立100个样本全部通过250ms。失败必须留档并回到具体瓶颈，不能改变验收标准。

## 2. 方法
当前 scale 是 hybrid controller：冻结的单指/短距/拇指/腕网络、解析轨迹与低层反馈；并非端到端 RL。学习器训练有独立监督/行为克隆与后续 residual 探索。步态调度、IK、payout 补偿属于工程控制。训练/开发参数选择和独立测试完全分开，不得使用独立评估集拟合参数。命令提前量从开发事件相对固定 cue 的残差学习，目标 hold / 节拍永远不改。新策略在相同、独立、冻结随机种子集上与旧版本对照。
每次记录方法/结构、版本、配置、seed、扰动分布、数据样本量、权重 SHA256、失败类型、运行脚本与时长。没有硬件数据就明确称模拟。每个阶段通过后冻结模型，随后采用全新独立种子；若不达标保持之前已验证基线。训练结束时呈现成功/总数而非仅百分比。

## 3. 完整序列严格验收（R3）
- 8个音准确顺序，8次真实 on 与8次真实 off，无额外/缺失（事件一一匹配）。
- 每事件相对于不可变目标最大绝对误差≤35ms，p95≤20ms；实际 hold 140–180ms，目标160ms。另统计相邻目标节拍误差。
- 实际 E-F 穿指：拇指从中指左侧到右侧，横向绝对差≤5mm的时刻垂直差≥12mm且深度差<40mm；不得仅看目标轨迹。
- 真值监视器所有时间步零错键、非指腹、指间接触及4N超限；全键复位（未按下、深度<1mm）。
- 物理驱动：直接代理力<1e-9、腱索力矩一致误差<1e-7 Nm、张力不为负且不超上限、零spool限位样本、电机扭矩不超堵转值。总线/热量需单独报告；R3 总线估计尚非完整全机安全模型。
- 最终目标250ms，独立100/100；当前40/40仅说明这一批测试全部通过，非真实硬件可靠率或任意场景的大概率保证。

## 4. 最新可复现基线
| 模型 | 相邻音时间 | 独立结果 | 范围 |
|---|---:|---:|---|
| Nominal | 333ms | 40/40（历史），fresh regression 4/4 | 理想执行器 |
| R2 | 750ms | 40/40 | 物理 spool，未包含全部 R3 约束 |
| R3 | 1200ms | 38/40 | 严格140–180ms hold，2次真实指间碰撞 |
| R3 | 1250ms | 40/40 | 40独立×8音，320on+320off，hold146–175ms，最坏事件14ms，无碰撞，全部复位 |
R3 来源：代码326ae045，报告8f886e35；完整数据见 ../artifacts/realism-r3/README.md 和 summary.json / gzip原始报告。R4 尚未通过严格 I/O 验收。结果不与真实演奏速度等价。

复现（从仓库根目录，可信冻结权重须放入 runs/scale，虚拟环境见 training/README.md）：
```bash
cd training
../.venv/bin/python -m openhand_rl.piano_spool_scale \
  --p1 ../runs/scale/normal_digit_policy.pt \
  --short ../runs/scale/normal_short_reach_policy.pt \
  --thumb ../runs/scale/thumb_mobile_policy.pt \
  --wrist ../runs/scale/wrist_policy.pt --out ../runs/r3_reproduction.json \
  --seed 20275000 --count 40 --gap 1.25 --retreat 3 --cross .45 --recover .40 \
  --cross-arch .028 --early 12 --margin 1 --thumb-margin 2 --thumb-force-ff .45 \
  --pitch-lift .10 --route-radius .005 --route-jitter .15 --payout --stress --local-feedback \
  --lead-on .174 --thumb-lead .172 --lead-off .091 --pitch-kp .30 --pitch-kd .45 \
  --pre-hover 2 --cross-hover 2 --recovery-hover 2 --cross-lead-extra .016 \
  --recovery-lead-extra .016 --note-leads artifacts/realism-r3/r3_calibrated_leads.json \
  --hold-tol 20 --index-lift -.545
```
先检查输出文件不存在；不得覆盖原实验。复现只用于固定回归，重新优化后须抽取新独立 seed。冻结权重只由可信原始项目快照恢复，使用 weights_only=True。

### R4 sensor-boundary validation (independent 40)
The first full R4 holdout at 1250ms (seed20275300, source c43dc44) achieved 35/40 strict, 315/320 actual note-ons, no collision/overforce, all rearmed, hold133–180ms, worst timing25ms. Lower actual cable stiffness relative to the fixed nominal control parameter caused missed thumb C4/F4 strikes or short holds; the noisy estimated key switch can disagree with the actual switch, as expected. Independent physical acceptance remains unchanged. This is not a released 40/40 R4 baseline; R3 remains a mixed-feedback comparator. See ../artifacts/realism-r4/r4_fresh40_summary.json.

R4 tension compensation experiment (new holdout20275500, source4e83f3a): 34/40 strict, all320 true notes; 3 F4 thumb impact force violations (max4.686N) and 3 C4 hold181–182ms. The measured feedback reduced misses but increased high-stiffness impact/hold failures. Not a passing release. Compare raw and summary in ../artifacts/realism-r4/. Next experiment should infer stiffness from encoders/tension, rather than using true simulated stiffness, and bound actual force/timing through sensor-based feedback.

### R4 first fully passing strict-I/O baseline
20275700 independent40, source4689e4d, 1250ms: **40/40 strict**; 320 real on/320 off, 145–179ms holds, max event16ms, zero collision/overforce, all rearmed; peak1.591N. Estimator median absolute stiffness error2.39 N/m against evaluator truth (only post-run), p95 8.96 N/m, with actual domain1926–2897 N/m and nominal route/assumed calibrated references. This replaces the previous incomplete strict R4 candidates; it does not establish real hardware feasibility. Next shorten intervals without relaxing the same gates. Full report and summary: ../artifacts/realism-r4/r4_estimator_fresh40.json.gz and r4_estimator_fresh40_summary.json.

Speed validation, strict R4: 1150ms gap seed20275900 source5d5a2b8, 40/40 independent, 320 physical ons and offs, zero contact failures. 8% shorter interval than1250ms. Controller unchanged except scheduled crossover/recovery durations. This is the current fastest strict R4 baseline; earlier nominal/mixed controllers are not interchangeable.

1050ms independent seed20276100 source7c9244a, 40/40 strict with 320 physical on/off, zero contact faults, all rearmed. Fastest strict baseline now1050ms (16% shorter than1250ms), retaining measured stiffness, limited actuator commands and independent scoring.

950ms independent seed20276700, source930f5a3: **40/40 fully strict**, 320 physical on/off each, all rearmed and zero wrong/nonpad/interdigit/overforce. Robust estimated-CAD path search and measured precontact velocity limit eliminated prior collision/strike failures. This is the first subsecond strict baseline; interval shortened 24% versus1250ms with same gates. No physical device validation.

850ms independent seed20277200 source9641305, 40/40 strict, 320 true ons + offs, no physical faults. Faster measured handoff combined with F release clearance and raised inactive thumb recovery hover prevented physical recontact. Same gates; 32% shorter interval vs1250ms. See raw R4 report and reproduction instructions.

800ms validated seed20278100, sourcee9622d2: 40/40 strict (320 actual on/off each, zero contacts and all rearmed). Faster recovery via separate pitch reference, selective pinky hover and measured recovery velocity damping; timed targets unchanged, development-only timing fitting. Fastest strict baseline now800ms.

750ms strict independent seed20279300 source0a1da26, 40/40; 320 physical on and 320 off, zero wrong/nonpad/interdigit/overforce and all rearmed. Short-horizon nominal handoff and combined measured finger/Z-axis damping, no tolerance relaxation. This matches the older 750ms mixed comparator in speed, with separate measured-only controller interface.

700ms development remains incomplete: independent seeds20280100 33/40, 20280400 38/40, 20280700 39/40, 20280900 39/40 strict. All four had no actual physical contact or force faults; final failure is a single F preparation deadline (measured pitch -.028rad, return velocity .677rad/s). Candidates use phase-shaped reference, measured inactive thumb and wrist damping, screened nonplaying ring/pinky F-hold preparation; they do not relax physical timing/hold gates. Unfiltered measured tension reaction gain .5 yielded 2/8 and excessive positive pitch; not adopted. Fastest complete strict milestone remains 750ms. Full raw archived.

Hardware scope of 750ms baseline and 700ms candidates: active encoder-backed carriage Z is used, separate from anatomical pitch; actual stage hardware remains uncalibrated. The 750ms report records 1,465 carriage-brake command interventions; not an isolated causal measurement. A fixed-mount hand-only configuration requires separate validation. See 05-hardware-validation.md.

700ms strict independent seed20281200 sourcec6fc5f5 **40/40**, 320 actual on/off each, zero wrong/nonpad/interdigit/overforce, all rearmed. Measured neutral-return pitch residual and screened inactive preparation preserved fixed beat and hold gates. Active encoder-backed carriage Z used, not hand-only; actual hardware uncalibrated. This is fastest fully passing strict baseline.

675/650ms development: 650ms initial 0/8 deadline misses; experimental inactive index preposition during F hold physically collided and was rejected. 675ms measured motion forecast achieved independent36/40 (zero physical faults). Always-on filtered measured reaction gain .20 achieved33/40 (four wrong-key touches during recovery; rejected); crossover-only delayed mode dev7/8 and revised dev5/8, no physical faults, all F deadlines met. No faster released strict result. Raw failure traces preserved.

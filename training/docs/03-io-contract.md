# 03 训练和控制 I/O 合同 — v0.1（R4 规范，待完整实现）

这是强制接口设计，不是 R3 已通过的合规声明。所有训练、模仿教师、在线推理、轨迹规划均须遵守。策略可见的信息必须来源于可实现的传感器、控制器自身历史、任务参考或名义工程模型。离线监督标签及真值验收可使用仿真状态，但不能把该值作为即时动作输入、教师捷径、调参中的留出反馈或在线奖励输入。若真实原型缺少某个传感器，删去该通道或标注不可部署并重新训练检验。

## 1. 输入方向：hardware/simulator -> 控制器
| 字段 | 单位/形状（R4 推荐） | 物理来源与状态 |
|---|---|---|
| t, sample_t, valid, age | 单调时钟 s、时间戳、有效位 | 时钟/通信元数据；源时间与到达时间分开 |
| joint_angle/velocity | 21 指+roll+pitch，rad/rad/s | 各轴独立磁编码器或其他编码器；并非只有电机编码器即可精确获知弹性关节角。仿真假设已安装；R3 量化/噪声/延迟 |
| carriage_pose/velocity | XYZ m、yaw rad，各速率 | 线性/旋转编码器；绝对位姿需回零与标定 |
| spool_angle/velocity | 44，rad/rad/s | 电机轴/减速输出编码器；标定零位 |
| tendon_tension | 44 非负 N | 串联测力/张力传感器或电流模型估算；假设传感器，R3 加噪，后者不能作精确张力 |
| roll_tension | 2 非负 N | 同上；R3 实际策略混用内部量，R4须改为测量估计 |
| key_depth/speed | 每键 m、m/s | 每键位移传感器/光学传感器观测；速度估计/滤波；非普通声学琴默认能力 |
| key_switch | 逐键 0/1, note events | 实际数字琴/MIDI/光电开关可提供，但必须考虑扫描时间/通信延迟；基于测深阈值形成的模拟事件须标记为估计 |
| key_force | 每键非负 N | 假设琴键力传感器，或由指腹传感融合与键归属估计；普通琴不可直接得精确合力 |
| fingertip_xyz / clearance | 5×3 m; 几何距离 m | 估计量，名义 CAD FK + 测得关节、腕姿；不能导出实际仿真接触列表。真实偏差须纳入 |
| scene_graph | 可选六视图观测 | 必须由图像、关键点/深度检测等方法估计，遮挡和不确定度保留；旧真值语义是 oracle，不得用于严格部署训练 |
| desired_note, finger, beat, hold | MIDI 整数、离散指编号、s | 外部任务参考，合法，不含反馈真值 |
| previous_command | 与命令同单位 | 先前发送的有界参考，不是未经测量的实际状态 |

帧通过延时/量化/加噪、快照复制、固定 schema、有限值检查。高层与本地驱动应单独定义更新率：R3 高层 5ms 更新、2–6ms 延时，本地编码器1ms延时；模拟器内部1ms步长不是实际设备可保证的采样率。速度可由编码位置差分，需考虑量化和滤波延迟。未来需测试丢包、过期帧、饱和、故障，且逐项记录当前未覆盖项。

## 2. 输出方向：控制器 -> hardware/simulator
| 指令 | 单位/边界 | 物理解释 |
|---|---|---|
| finger_joint_target[d] | 每指4或5角度 rad，MJCF关节限位 | 本地闭环参考，不是直接关节扭矩或瞬时写姿态 |
| wrist_pitch_target | rad，±0.50 | 通过双 spool/腱控制 |
| roll_tension_target | 2 N，0–70模型上限 | 现为空间张力代理，缺完整电机路线；实机需把张力目标映射到底层驱动并计功率 |
| carriage_target | XYZ m + yaw rad；绝对参考，按 ORIGIN/PALM_RANGES | 有限伺服；需实机丝杠/直线台、速度与负载标定 |
| motor_target | 44 Nm or 实现的等价电流 | torque-speed、张力、电气/温升模型约束；真实电流环待硬件 |
| phase / assign | enum / 目标指键映射 | 任务上下文，不是物理动作或真实接触身份 |

输出必须字段白名单、维数/有限值/单位/范围检查；超限明确拒绝或报告实际限幅。延迟通信、实际输出与命令分开记录；只允许物理驱动接口，禁止 live plant qpos/qvel、直接外力促成按键、伪造 MIDI 或跳过仿真时间。

## 3. 隔离等级和审计
- M: measured（模拟真实传感器途径，包括延时噪声）；E: estimated（只依赖 M、命令、名义模型）；T: truth-only（独立 evaluator）；H: 假设通道，不保证实机已存在。
- T 包括精确 qpos/qvel、精确 tip、实际 contact geom ID / 归属/穿透/力、真实质量摩擦和驱动随机种子、实际事件时间（未经过传感）、未来状态、成功标签。实际状态可供 MuJoCo 力学计算，并给独立验收；不可提供策略。
- CAD 预测碰撞允许，但必须使用独立名义模型和估计位姿，不使用 live plant data 或被随机化的真实参数。训练教师同样受限。
- 评估器不可把逐步通过/碰撞真值传回控制器，只在 episode 结束用于评估/离线客观标签。若训练用真值奖励，须明确其离线用途、部署不依赖奖励和教师输入不含真值。
- 验证：冻结传感帧后扰动真实 qpos 不得改变控制观察；替换隐藏参数不得被直接读取；未知字段/越界指令拒绝；输出只能经 command gateway；验收真值能发现控制估计遗漏的碰撞。复测旧 R3 基线与新 R4，不因隔离而放松验收。

## 4. 当前差距登记
R3 的 Bridge 当前还直接读取 plant.data、真实按键开关及 events，roll 输入仍有真实姿态，历史六视图 oracle 语义泄露遮挡信息。故 R3 40/40 只说明该混合反馈仿真通过，不满足严格 I/O。R4 将拆开控制器/验收器，并用传感口与名义 FK 代替直接读 plant；独立真值继续保留。尚未对相机识别、实体电机/手指/琴键传感器可购性、标定或通信实时性完成实物验证，不可宣称完整实机迁移。

## 5. R4 初始实现
`piano_physical_io.py` 实现独立名义模型及 `SensorFrame`；高层 Bridge 的控制执行与 truth evaluate 拆分，实际 plant 通过命令回调及延迟 frame 接口通信。Key switch 由延迟测深阈值估计，控制层不能读取真实 events/真实接触。驱动使用独立名义 spool 预紧、刚度和导向值，roll 输入改为延迟采样编码器及张力，真实 motor/cable 限制留于物理模型。命令口对明确的小范围测量起点越界作记录限幅（角度≤0.003rad，XYZ≤0.3mm），仍只发送范围内命令，较大越界直接拒绝。R4 的 Python 回调为架构边界，不是安全沙箱；当前模拟预置初始位姿、理想 roll 张力和 carriage 仍需要真实执行器实现，拓扑几何仍是名义假设。未来应做跨进程/真实设备传输和端到端时序测试。

R4 estimator baseline passed 40 independent strict samples using explicit measured I/O only for the controller (1250ms). Local per-cable effective stiffness estimation relies on nominal calibrated geometry/reference and simulated local encoder/tension signals, not actual randomized parameters. A real system must verify cable slack length and spool encoder zero, tension sensor calibration, transport delay and route hysteresis. High-level estimated key feedback can disagree with actual physical switches; evaluator alone uses true events.

Optional R4 cross-specific inactive-thumb damping uses delivered joint and carriage encoder positions/velocities and the independent nominal tip Jacobian. It requests bounded existing joint references, not force or state injection; gain 0–.05s; predicted clearance threshold3.5mm, early cross from35%, joint correction≤.075rad. It is disabled during the scheduled press. Counts/peak correction in io_contract; actual contacts scored independently. Candidate seed20279900 achieved7/8 strict at700ms, no contacts, one wrist settling deadline failure; not a milestone.

Optional cross pitch velocity brake acts only in crossover return/settling, based on the delivered pitch encoder position and velocity, anticipating downward overshoot over25ms and adding at most .025rad to the existing pitch position reference (gain bounded .05s). No change to physical motor/tendon or acceptance constraints; return to neutral reference on handoff. Correction count/peak is logged per trial. The nominal path checker does not simulate controller feedback correction, so the independent actual collision gate remains essential. Candidate not yet validated.

Candidate inactive ring/pinky F-hold preparation (strict-only, --inactive-prep with --prep fraction ≤.4): keep carriage and active thumb targets unchanged, interpolate only two inactive digits toward recovery pose, reject nominal predicted interdigit/keyboard penetration except intended F thumb-pad contact, require those two tips >=5mm above nominal keys. Each update uses delivered state and independent four-sample CAD screening. Actual evaluator still checks every contact, note duration, commands and immutable deadlines. The forecast is not real physical safety assurance; no hardware data.

R4 candidate neutral-return pitch residual: measured signed pitch error, smooth activation as reference approaches zero; gain bounded [0,.8], residual ±.022rad and combined reference offset ±.025rad, no direct force or actual plant state. Counter/maximum logged; default zero preserves prior controller. Stops at handoff, actual physical contact and timing gates unchanged.

650ms candidate optionally prepares inactive index independently during F hold after 35ms, target fraction ≤.3. Nominal segment clearance of ≥2mm for all thumb/index link pairs and index tip ≥5mm above G is required; rejected index update does not cancel ring/pinky preparation. No active thumb motion, no palm change. Independent actual gates remain mandatory. Index accept/reject reports are diagnostic.

675ms candidate separates active G index recovery trajectory completion fraction from other digits (nominal path checker uses identical reference), and optional measured neutral-return wrist correction during recovery uses delayed pitch encoder position and velocity, gain [0,.8], max ±.025rad command offset, fade as reference lift increases. Ends at handoff. No change to physical limits or truth scoring. Experimental index preparation during F hold remains disabled after physical contacts in 650ms trials; its short nominal forecast was insufficient.

Optional trajectory-based preparation handoff forecasts measured encoder position/velocity over 0–18ms using independent nominal geometry. It must reach the existing settled pose envelope (finger error <.085rad, pitch <.025rad, XYZ <2mm, yaw <.04rad) within that horizon, with pitch ≤.04rad throughout, joint residual ≤.12rad at entry, pitch speed ≤1.2rad/s, target tip clearance ≥2mm and all interdigit link pairs ≥.75mm at four samples. It is an internal planning overlap, not a relaxation of independent true physical note/hold/contact/force/rearm acceptance. Forecast extrapolation is imperfect, so actual strict scoring remains decisive. No raw truth or modified deadline.

675ms candidate filtered wrist reaction compensation estimates torque from nominal cross-wrist moment arms × delayed sampled local cable tension, with exponential low-pass time constant ≤50ms and correction bounded ±.020 N·m before the existing cable tension request, motor and spool limits. Gain remains configurable; no direct torque injection. A prior unfiltered gain .5 failed due excessive positive wrist pitch. Filtered candidate starts at gain .20, tau12ms, and actual independent gates unchanged; no real cable calibration.

Optional phase-gated reaction compensation uses an explicit boolean crossover mode command generated by the high-level controller, not evaluator feedback. The hardware-side command FIFO applies the same sampled delay as actuator reference commands; a 6ms exponential blend fades compensation on/off. Local drive uses measured cable tension and nominal route only. When disabled, recovery receives no new compensation apart from bounded filter decay. The phase mode is a physically implementable controller message, but its actual transport and implementation still require hardware verification.

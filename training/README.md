# OpenHand Model T — 训练实验室 v0.1

> **当前五指钢琴工程规范：** [完整设计、物理约束、输入输出合同、训练与实机验证文档](docs/README.md)。下文为历史阶段说明；严格 I/O 隔离以 R4 规范及验证状态为准。

训练的目的是学习**单电机如何根据视觉和力反馈调节收绳量**，不是控制八个独立关节。本项目与 V2.1 网页共享原始 MuJoCo MJCF，独立升降台按固定时序运行，策略仅控制收绳电机。当前模型是示意用 flexure–flexure 动力学模型，未在真实硬件标定；不作为真实夹持力/载荷认证。

## 1. 安装（Linux/macOS）
使用 Python 3.12；示例在 Linux x86-64 / CPU 环境实际测试。macOS 的 GLFW/MPS、GPU 加速和真实硬件尚未验证。
从仓库根目录：

```bash
python3.12 -m venv .venv
source .venv/bin/activate
# Linux CPU：官方 PyTorch CPU wheel；macOS 用 pip install torch==2.9.1
pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r training/requirements.txt
cd training
export MUJOCO_GL=egl  # Linux headless; on macOS unset MUJOCO_GL / use GLFW
python -m pytest -q
```

Linux 需要可用 EGL（GPU 或 Mesa software renderer），如系统未提供，安装适合系统的 Mesa/EGL 库。不使用图形观测的模式可以在无需 offscreen renderer 的环境运行。GPU 使用相应的官方 PyTorch wheel，参数 `--device cuda`；CPU 使用 `--device cpu`。

## 2. 先评估固定收绳基线，再运行 SAC
```bash
# 4 固定 fixture + 6 个留出随机场景
python -m openhand_rl.evaluate --method fixed --out ../runs/fixed-eval --seed 10001
python -m openhand_rl.evaluate --method force --out ../runs/force-eval --seed 10001

# Smoke test: 可运行真正的梯度更新，不代表已收敛
python -m openhand_rl.train --mode vision_force --steps 128 --learning-starts 16 --batch-size 8 --buffer-size 256 --train-freq 4 --device cpu --no-tensorboard --out ../runs/sac-smoke

# 正式训练的起始配置（50k 控制步只是起点，不是保证）
python -m openhand_rl.train --config configs/sac.toml --device cpu --out ../runs/sac-camera-force-seed42

# 对训练出的策略执行与固定基线完全相同的留出场景
python -m openhand_rl.evaluate --method sac --run-dir ../runs/sac-camera-force-seed42 --seed 10001 --out ../runs/sac-eval
```

实验输出目录不可覆盖：`run_config.json`（配置、源码 commit、MJCF SHA256、包版本）、`episodes.monitor.csv`、`logs/progress.csv`、TensorBoard 日志、`model.zip`、`result.json`（步数、优化器更新次数、权重 SHA256）、定期 checkpoints。评估输出 `evaluation.json` 和 `trajectory.csv`。TensorBoard：`tensorboard --logdir ../runs`。

继续训练使用新的输出目录，并传入之前的可信 `--resume RUN/model.zip`，原环境的观察结构须一致。可选 `--save-replay` 保存较大的 replay buffer；若存在相邻 `replay.pkl` 会恢复。SB3 模型/回放文件可能包含 pickle，切勿加载不可信模型。

## 3. 环境定义
- MuJoCo 4.2.0，2 ms 物理步，每 50 ms 一个动作（20 Hz），5.4 s / 108 步一轮。支持 1 ms 复核。
- 动作 `Box(-1,+1,(1,))`：单电机收/放绳位移增量；步内平滑插值；收绳 0–20 mm，假定最大 25 mm/s，分支模拟张力上限 18 N。该参数不是实际硬件安全限值。
- 观测模式：`vision_force`（默认），`vision`，`force`，`proprio`，`state`（特权真值，仅做上界对照）。所有模式都包含 5 维电机命令、升降台位置/速度、上一动作及时间。
- 六台固定正交虚拟 RGB 相机（前后左右上下），每帧 64×64，无 UI 文本、接触点、厚度透视叠加等真值提示；默认前后两个采样帧，tensor `uint8[36,64,64]`，时间在前、每时间内按前/后/左/右/上/下顺序。底视模拟透明支撑台：地面仅在底视渲染时隐藏，真实地面碰撞仍存在；实物迁移时需透明台或删除底视相机。
- 4 个指端/指节接触力汇总为 4 个法向力和 4 个切向力幅值，再加一个共同张力，最近 4 步历史共 36 维，归一化且注入可重现随机噪声/丢包。这是假想的力传感器模型，真实设备必须有对应传感器并校准。
- 共享 CNN（每张 RGB 32 维），力觉/电机状态 MLP，融合 128 维；SAC 连续动作。特权模式额外提供 15 维真实位姿/速度/被动关节数据，不能把这项性能误认为可部署模型。
- 训练随机化参数（假设范围）：摩擦 0.18–1.05、质量 50–260 g、圆柱半径 27–34 mm、X 偏心 ±7 mm、Y ±4 mm、关节刚度 ±15%、传感器噪声/丢包。质量、摩擦和真实位姿**不直接输入普通策略**。
- 奖励：净离地进展、闭合期接触、提起期跟随，惩罚相对滑动、过大接触力与过多动作。终局通过标准与 V2 一致：保持期最低离地 >8 mm、无地面支撑、保持 2 s 最大相对平移 <3 mm、总相对平移 <15 mm。真实物体运动仅用于奖励/评估。
- 留出评估：固定 V2 高低摩擦、偏心和较重圆柱，再加独立随机种子。记录成功率和每轮位移、最大法向力，而非只看训练 reward。样本少时不宣称统计优势。

## 4. 消融实验
同一训练步数、种子集合和留出评估 seed 比较 `--mode vision`、`--mode force`、`--mode vision_force`、`--mode state`。三视图对照：`--views front,left,top`。建议每种模型至少 3 个独立种子。六视图 + 2 帧参考配置 2048 条 replay transition 的图像本身约 0.60 GB（不含模型/其他缓存）；根据 RAM 调大 buffer，不要盲目设置到数十万。

## 5. 仿真一致性与开发
- `node training/scripts/export_model.mjs --check`（仓库根目录）校验原始 MJCF 与网页 `dist/physics.mjs` 的生成结果 byte-for-byte 一致。物理模型修改后先运行导出脚本，再更新 Python 回归测试。虚拟相机只在 Python 训练端增加。
- `tests/` 覆盖 native-vs-WASM V2 参考数值、摄像机方向、所有观察模态、单电机动作、留出基线、重置可重复性、共享 CNN 前/反向。浏览器原实验测试仍用仓库根目录 `node test.mjs`。
- 代码、模型、配置、测试、实验摘要用 Git 管理。训练权重、日志和回放在 `runs/` / `checkpoints/`，保留 SHA256 与源码 commit，避免无意义的大文件和私有数据被提交。见仓库 `AGENTS.md`。
- 官方来源：[Yale Model T](https://www.eng.yale.edu/grablab/openhand/model_t.html)、[MuJoCo](https://mujoco.readthedocs.io/)、[SAC](https://arxiv.org/abs/1812.05905)、[SB3 MultiInputPolicy](https://stable-baselines3.readthedocs.io/en/master/guide/custom_policy.html)。

## 6. 正式对照实验（可恢复分段）
`python -m openhand_rl.formal --state-dir ../runs/formal --snapshot ../runs/OpenHand_Formal_Training_Checkpoint.zip --segment-steps 2500 --target 50000 --device cpu`
每次执行一段，顺序 vision_force、force、vision，每种 50,000 控制步。阶段间保留 SAC 策略、优化器和 replay buffer；从新 episode 和递增的 segment seed 继续，不声称与无中断训练逐位相同。首次冻结相同固定/力觉启发式/无动作基线，完成各模式后用相同 seed 10001 的 10 案例评价，不用这批数据调参。状态、模型、replay 和小型报告可以通过快照恢复到新机器，快照中仅保留最新所需的 replay。每次运行需同一干净源码 commit 和配置 SHA。

## 7. V2.2 结构化六视图语义训练（优先路径）
网页保持六视图画面，并在同一时间帧提供 Scene Graph 展示和 JSON / 全轨迹 JSONL 下载，schema 为 `openhand.scene.v1`。语义直接来自 MuJoCo 的几何状态（包括遮挡关键点），**不是**实际视觉检测器输出。每个视角以手掌为原点，u 向右、v 向上、d 远离相机，原始位置单位 m。侧向/上下坐标遵循 V2.1 同一坐标系。
- 每视图物体存在标记 1、相对中心 3、圆柱轴向 3、投影 bbox 4、半径/半高 2、F1–F4 各 3 关键点 u/v/d 共 36 = 49 个几何值。位置按 0.15 m、尺寸按 0.10 m 归一化并裁剪；形状为本模型唯一圆柱/空载。无物体时物体字段置零，手指仍保留。
- 6 视图 × 2 帧 × 49 个 float32 = 588 维、2352 字节，与像素 uint8 [36,64,64] 的 147456 字节相比，几何观察本身约小 62.7 倍。力历史和电机输入不变。实际速度需测量。
- `semantic_force` 输入结构化几何及模拟力传感器；`semantic` 排除力反馈。几何向量不含接触力、摩擦/质量、奖励、成功标签或真值滑移。力数据在单独的有噪传感器历史里。语义＋力觉模式不初始化相机或 CNN；可选显示另行使用渲染。
- JS/Python 同一数值布局，用固定场景测试跨语言一致性。实物部署需独立的相机检测/关键点估计、多视角重建和传感器校准；用仿真语义真值训练只验证控制器。
```bash
# 使用语义＋力觉而不是像素。
python -m openhand_rl.train --mode semantic_force --steps 50000 --device cpu --out ../runs/semantic-first
# 或可恢复正式训练
python -m openhand_rl.formal --state-dir ../runs/formal-semantic --snapshot ../runs/OpenHand_Semantic_Training_Checkpoint.zip --segment-steps 5000 --target 50000 --modes semantic_force --device cpu
```

## 8. V3 快速命令控制（独立训练环境）
V2.2 的50k语义SAC基线已完成，留出10例0成功：详见
`artifacts/semantic-baseline-20261231/`。V3不覆盖旧环境或权重。

`GoalEnv`（`openhand_rl.goal_env`）只接受六视图语义＋力反馈、5维proprio、3维命令one-hot、5维外部阶段one-hot。动作仍为每50ms的单个有界收放绳增量，不提高旧电机速率（25 mm/s）或模拟张力上限（18N）。升降是独立预定轨迹（每程1.3s），不宣称学会机械臂控制。速度统计从目标命令开始，排除初始物理准备。
- GRASP：双侧接触确认后立即启动外部抬升、达到离地状态、短稳定窗；HOLD另测连续2s保持，离地>8mm、无地面支撑、相对漂移<3mm。GRASP的短稳定窗不能与旧基线完整2s hold成功率直接比较。
- RELEASE：从真实物理参考抓持状态开始，随预定轨迹降到地面，确认支撑再放松；地面稳定、无超限力、命令接近零、接触力近零才算成功，不准空中松手。参考不能抬起的测试场景记录起始条件失败，不伪造物体状态。
- 支持独立随机目标和 GRASP→HOLD→RELEASE 连续任务。高摩擦居中轻量初学场景为课程第一阶段；后续加入原随机范围。
- 实验地面真值用于阶段成功判定及安全失败；接触阶段可见，当前地面支撑是模拟器监督，不是已实现真实传感器。12N法向总力为模拟实验约束，不是实机安全认证。最大逐控制步相对位置变化和保持漂移分别记录。
- 在原中心高摩擦 fixture，固定与力觉规则实际通过三种独立任务（8项V3单测含真实物理、错误释放和无动作失败验证）。

### V3 示范学习与速度优化实验
`python -m openhand_rl.goal_train --state-dir ../runs/formal-goal --snapshot ../runs/OpenHand_Goal_Training_Checkpoint.zip --segment-steps 5000 --target 50000 --device cpu`
每次调用推进一段；达到50k后再次调用执行最终评估。首先只保留成功的真实物理规则控制示范（每目标18次），训练 Gaussian SAC actor 的确定性动作输出（24轮行为克隆）；保存纯BC策略。之后在线SAC加辅助示范损失、阶段课程（前10k easy、中20k mixed、末20k full）、保留约12%完整命令序列。单次段恢复优化器/回放，不保证无断点逐位一致。独立新快照包含BC、SAC、回放、示范、配置及评估，不能覆盖V2基线。
最终使用同一固定与随机10场景（seed10001）分别评估独立GRASP、HOLD、RELEASE与完整序列，包含固定、力觉规则、纯BC及SAC控制器。失效初始抓持条件计入失败，成功时间只计算成功样本，报告样本数、median/p95、失败原因、力、掉落、滑移和保持漂移。p95样本很少仅作描述。

## 9. V4 结构化训练策略（学习目标＋闭环力伺服）
V3 nominal 抓和放各20/20，但保持/序列均6/20，压力场景保持0/10，未达到训练成功门槛。独立开发场景 seed7721 的保持力扫参：4.5N仅4/10，5.5、6.5、8N各10/10，6.5N中位漂移2.013mm，现有12N仿真总接触力失败门槛、18N张力和25mm/s命令速率均不变。seed7713 在8个独立开发场景，抓取阶段4.5N、保持和下降6.5N，完整序列8/8，证明控制补偿有潜力；这是手工参考策略，不是学习成绩。
V4 使用同一 V3 GoalEnv 与判定标准，目标条件网络学习期望法向力和期望收绳量；输入全部六视图语义、力历史、命令/阶段和 proprio。已确定的低层闭环伺服跟踪网络输出，保持阶段教师根据语义相对垂直位移增加小幅力补偿，支持态释放由阶段监管，动作增量仍有物理上限。学习网络不是独立控制升降台，也不是纯 SAC；称为 hybrid learned-target policy。用独立种子物理示范与扰动恢复态进行监督训练；绝不以训练损失宣称目标成功。
```bash
python -m openhand_rl.goal_hybrid --out ../runs/goal-v4 --train --episodes 30 --epochs 60
python -m openhand_rl.goal_hybrid --out ../runs/goal-v4 --suite dev
python -m openhand_rl.goal_hybrid --out ../runs/goal-v4 --suite nominal
python -m openhand_rl.goal_hybrid --out ../runs/goal-v4 --suite stress
```
最终新 nominal seed20270102 和 stress seed20002 分别独立报告；固定、原力规则、新教师以及学习网络同场景评估。名义20例，各动作及完整序列至少16/20且0掉落/unsafe，才算名义成功。阶段升降时间和2秒保持均计入动作完成时间。

V4.1 速度实验：独立开发 seed8442 中，降低下降阶段的目标总法向力至5.5N，仍等真实地面支持后才开指，未改变电机上限、抬升速度或成功条件。教师释放中位2.1s vs 2.2s，序列6.475s vs 6.55s（各12/12，无掉落）；须另训网络并在新留出名义 seed20270103、压力 seed20003 上与保存V4模型对比，若安全/成功变差则保留V4。
```bash
python -m openhand_rl.goal_hybrid --out ../runs/goal-v41 --train --episodes 30 --epochs 60 --release-force 5.5 --train-seed 8402
python -m openhand_rl.goal_hybrid --out ../runs/goal-v41 --suite nominal --seed 20270103 --release-force 5.5 --compare ../runs/goal-v4-20261231/policy.pt
python -m openhand_rl.goal_hybrid --out ../runs/goal-v41 --suite stress --seed 20003 --release-force 5.5 --compare ../runs/goal-v4-20261231/policy.pt
```

## 10. V5 五指径向原型＋单轴转腕
独立的 `wrist_feasibility.py` 与 `five_wrist_goal.py` 将 Model T 参考4指拓展至5个独立腱索（每指两个被动弯曲关节）及绕掌轴的旋转腕。五指为对称径向代理几何，不是仿生五指/对掌拇指的硬件设计。升降台独立预设，当前训练目标为持物整体世界坐标旋转，不是手内重定向。详见 `artifacts/wrist-feasibility-v5-dev/`。
- 五指+腕状态18物理自由度（含物体与升降台），7仿真执行器（升降台独立、6个学习控制量）；观察为791维浮点，含6视图×2帧×58几何（696）、4帧×15模拟力（60）、24本体和4目标+7阶段。
- V5动作：每50ms五个腱索增量（原25mm/s假设）加一个腕目标角增量（模拟设定60°/s、±110°软范围）。一轴旋转命令±15/30/60/90°。不宣称真实硬件极限且不需要额外摄像头像素。
- 目标序列 GRASP→HOLD(2s)→ROTATE→RELEASE，抓取时确认至少4指接触，抬升外部轨迹，旋转时独立学习腕部目标速率且保持各指闭环，旋转目标以世界物体角误差≤5°、腕误差≤3°、掌局部漂移<3mm、相对角滑移<8°与稳定窗口为判定；地面确认支撑才松指，保持原仿真12N总接触力上限。测试未涵盖真实摩擦/传感器/几何。
- 学习方法：模拟教师六动作独立闭环 + 观察噪声和恢复扰动，网络预测5指目标力、5指目标驱动与腕目标速度，解析低层伺服按既定范围执行；不是预设腕角轨迹的演示。目标输入明确，学习的只是仿真控制；外部升降台固定。
```bash
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v5 --train --episodes 80 --epochs 60
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v5 --suite dev
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v5 --suite nominal
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v5 --suite stress
```
训练 seed58101；独立开发 seed58102（12）；预注册新名义 seed20270104（20例全部完整序列，固定轮换正负角，包含90°），压力 seed20004（10）。名义成功门槛≥16/20序列且0掉落或unsafe，后续阶段未执行计入分母失败；成功时间含受控旋转和规定2秒保持。

V5.1 下放稳定性实验：V5名义19/20完整序列，其中一次下降阶段仍有约5.9N接触力但离地过早低于8mm，触发保守失败判据。保留全部物理、安全与成功标准。独立开发 seed58103 的5.5N下放19/20、6.5N + 0–0.5N语义位移自适应补偿20/20、零掉落或超限，作为新教师；不使用首批留出案例训练。新训练 seed58104，重新预注册 nominal seed20270105、stress seed20005，并与旧模型同场景对比。
```bash
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v51 --train --episodes 80 --epochs 60 --train-seed 58104 --release-force 6.5 --release-compensation .5
python -m openhand_rl.five_wrist_train --out ../runs/five-wrist-v51 --suite nominal --seed 20270105 --release-force 6.5 --release-compensation .5 --compare ../runs/five-wrist-v5-20261231/policy.pt
```

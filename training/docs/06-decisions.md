# 06 工程决策记录与维护规则

| 决策 | 理由 | 影响/状态 |
|---|---|---|
| D01 以 Model T 为灵感而非实机克隆 | 用户希望评估生物肌腱式控制 | 五指模型独立，硬件规格未绑定 |
| D02 语义+力觉优先、六视图按需展示 | 避免像素计算影响实验成本 | 历史 oracle 语义仅诊断，真实检测尚未建立 |
| D03 分层控制并单轴/单指先训 | 先确认可控性，再组合 | 当前 hybrid 不是端到端策略 |
| D04 真实 spool + 双腱替代直接关节驱动 | 避免不真实瞬时关节扭矩 | R3 指/pitch 44个；roll/carriage 不完整 |
| D05 过腕腱索耦合与独立本地反馈 | 更贴近设备耦合及迟滞 | R3有效，仍未实机标定 |
| D06 持续推进但不放宽验收 | 速度不能靠事后修改节拍或碰撞门槛 | 1250ms R3严格通过，250ms未实现 |
| D07 独立 I/O 合同、禁止真值输入 | 2027-01-01 Fred 要求真实可操作性 | R4 计划，旧 R3不合规 |
| D08 文档与 Git 同步 | 2027-01-01 Fred 要求完整记录 | 本目录作为规范入口，后续与实现同提交更新 |

每个新实验需写：问题、假设、独立训练/开发/验证集及 seed、配置、代码/权重哈希、测量结果、实际通过数、失败原因、未验证物理限制、下一轮动作。见 [Git 规则](../../AGENTS.md)。每次修改保留小而有意义的 commit；参数改变需同步约束表，接口改变需同步合同及测试，架构/训练方法变化要更新对应文档，失败实验保留，不覆盖旧结果。设备或仿真假设未验证时用 H 标记；实机确认才可改为 measured，附测量证据。可行性不符合也必须写出来。

项目正式命名 TonyBot（2027-01-01；Dextra 名称撤回）。旧 Dextra 目标从未推送。Fred 确认新公开仓库为 https://github.com/lifengqingF/TonyBot；提交历史须完整保留，未验证推送前不宣称已发布。授权在 Fred 的连接电脑上使用已有 Git 身份批量同步，避免高频访问。云电脑只保留本地提交/备份；不强推、不覆盖远端已有工作。相关实验实测结果存入 artifacts，模型大文件由可信快照另存和哈希绑定。无需等待普通实验失败的人工批准，继续下一轮并保留结果，不伪造证明。

D09: independent 700ms holdout seed20280100 had33/40 strict, seven deadline misses and zero contact/force faults; keep all previous physical gates. Earlier completion of reference motion is adjustable separately for crossover pitch, recovery pitch and inactive fingers, and nominal collision screening uses the same reference shape as the executed command. No change in physical actuator range, beat clock or measured-only interface. Prior fastest fully validated 750ms.

## D10 · Reduced18 feedback boundary

Fred specifies motor commands only. Controller observations are visual positions
and limited force sensors at explicitly selected joints. No joint sensor locations
are selected yet, so the first compliant index benchmark uses vision alone.
Time, task targets, fixed calibration and command history are allowed. Joint angles,
motor encoder readings, tendon tensions, contact truth, key events, hidden fixture
offsets and sound cannot enter the policy. Physics, electrical limiting and scoring
may use internal state without returning it. Preserve earlier encoder-based index,
thumb and arm controllers only as comparators. Use the visual entry point in
[reduced18 dynamics](reduced18-dynamics.md) for current index work.

## D11 · Grouped and layered control

Use reduced18_group_bench as the current four-digit D10 entry point. Preserve
the isolated digit and legacy comparisons. The task planner assigns keys and
beats. The hand coordinator gates individual strikes from visual alignment and
spacing. Finger controllers combine timed flexion and visually corrected spread.
Only the motor layer emits current commands. See [group experiment](reduced18-groups.md).

## D12 · Thumb and arm integration

See [thumb trials](reduced18-thumb.md). Use the attached motor-only benchmark
for M9–18. It preserves D10 and D11. Visual feedback acts on thumb alignment
and readiness. The wrist trajectory and load compensation remain timed.

## D13 · Complete assembly

The [complete benchmark](reduced18-full.md) connects M1–18. Score ordered
events and uninterrupted pad contact separately. Reject mixed camera time,
out-of-order or overlapping identities before new actions.

## D14 · Octave

Use [octave validation](reduced18-octave.md) at 2 s per note. Full assembly
has a separate G3–C5 keyboard entry point. Keep the original three-note
benchmark frozen. Apply the same physical, timing and sustained gates.

## D15 · Staged octave qualification

Use [tempo runs](reduced18-tempo.md) for 1800 through 1200 ms. Advance only
on fresh sustained full-scale passes. Inspect post-release contact even for
failed or aborted sequences. Keep the b1b0cfc reference and fixed support.

## D16 · Shoulder yaw leverage

Keep the [42 mm sector](reduced18-margin.md) as an experimental comparison.
Preserve the 25 mm benchmark and reject any clipped motor request.

## D17 · Passive 42 mm assembly

Use the [passive sector experiments](reduced18-passive-sector.md) to compare
local coupled springs and faster grouped currents. Preserve the original default.

## D18 · Mechanical tolerance screen

Keep the [matched mechanical screen](reduced18-tolerance.md) separate from
nominal qualification. Flag narrow sampled gaps independently of contact faults.

## D19 · Capture timing and approach

Keep the [two camera profiles](reduced18-capture.md) opt-in. Preserve the
original readiness and the failed screen alongside matched follow-up runs.

## D20 · 900 ms delivery and mechanics

Use the [paired 900 ms screen](reduced18-nine-screen.md) for combined
errors and jitter. Keep clean aborts separate from successful scales.

## D21 · Synchronized thumb visibility

Keep the [secondary camera](reduced18-witness.md) opt-in. It can preserve
identity only. All strike permissions require primary measurements.

## D22 · Camera installation and synchronization

Keep the [mounting and skew experiments](reduced18-install.md) separate
from the original dual-view controller. Preserve the 8 px readiness test.

## D23 · Inactive finger spread

Retain the [900 ms spacing model](reduced18-spacing.md) as an opt-in
controller. Evaluate all ten finger pairs on every step. These checks
use the simplified plant and do not validate CAD or physical clearances.

## D24 · Shared three-view observations

Use [semantic fingertip packets](reduced18-semantic.md) for reduced18 training.
Keep the RGB comparison and all earlier benchmarks available independently.

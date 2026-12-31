# 初次训练环境验证（2026-12-31，Sydney）

本次验证针对完整训练环境的可运行性，而不是策略收敛。代码 commit：`7f99303291e97c18f9df60cea017e33bf7d55c06`。所有 JSON 报告都来自该干净 source commit。网页 V2.1 不变。

| 检查 | 实测结果 |
|---|---|
| Canonical MJCF export | 与网页生成模型及默认参数逐字一致 |
| Native MuJoCo vs WASM | 1 ms 和 2 ms 的 V2 高低摩擦结果匹配，误差 <0.1 mm |
| pytest | 10/10；全新隔离 venv 安装后再次 10/10（Linux CPU/EGL） |
| 六视角 + 2 帧图像 | uint8 [36,64,64]，6 个实际 MuJoCo 摄像机；共享 CNN 反向梯度 |
| SAC smoke | 128 环境控制步、28 次优化器更新，CPU 实测约 14.2 s；模型保存并成功重新加载评估 |
| 固定收绳基线 | 10 个固定/留出测试例，1/10 按严格保持标准成功 |
| 力反馈启发式基线 | 相同 10 个测试例，1/10 成功 |
| SAC smoke checkpoint | 4 个固定测试例，0/4 成功；这是短管线检查，尚未训练收敛 |

高摩擦默认固定基线离地 ~74.6 mm、保持漂移 ~2.96 mm；低摩擦未提起。若物体已离地但漂移超出 3 mm，判为未通过；不要把两个概念混淆。

- `smoke_run_config.json`、`smoke_training_result.json`：可复现配置/版本/源 commit/weight SHA256。
- `fixed_evaluation.json`、`force_evaluation.json`、`smoke_policy_evaluation.json`：逐测试案例结果，前两项种子相同。最后一项仅四个固定 fixture，不是完整10例基线对比。
- `environment_linux_cpu.freeze.txt`：干净 Linux CPU Python 3.12.16 环境实装版本，非跨平台锁。
- `camera_sample.png`：3.75 s、默认高摩擦、固定基线六张实际摄像机图像，64×64 原图放大供人查看；训练输入不含标题。
- `pytest_result.txt`：首次实际测试结果。全新隔离环境复测 10 passed in 13.89s。
- smoke 权重 `model.zip` 独立交付，不作为有效抓取策略，不提交大型 checkpoint。SHA256：`363c292490153b0c09051f2d6ef666dc808547da0a2c6f96349e39f487957fd4`。

正式训练需进一步运行多种 seed、分阶段随机化、完整留出评估。没有任何硬件验证或物理负载认证。

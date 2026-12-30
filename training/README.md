# ORCA V2 翻方块训练

这里使用 [官方 ORCA 仿真仓库](https://github.com/orcahand/orca_sim)的 `OrcaHandRightCubeOrientation(version="v2")`。训练使用官方场景、奖励和终止条件，Gymnasium 包装器把策略的 `[-1, 1]` 动作映射到原有执行器范围。脚本仅访问仿真。

Windows 入门可在资源管理器双击 [ORCA 仿真与续训入门 HTML](ORCA仿真与续训入门.html)。页面提供目录入口、可复制的 PowerShell 命令、从零开始的训练练习和续训参数。安装完成后，双击 `打开ORCA仿真.cmd` 可以从本目录打开 3D 场景。

[多组续训和独立评估](../reports/2026-12-30-ORCA-V2多组续训对照.md) · [模型输入和真机串口验收](ORCA真机部署入门.md)

## Windows 环境

在仓库根目录运行 PowerShell。这里固定官方仿真的 Git 提交和主要依赖版本。该提交打包后的 wheel 缺少场景引用的 `models/v2/assets/scene.xml`，因此从官方源码目录做可编辑安装，使 MuJoCo 能读取完整资产。

```powershell
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD 'training/.python'
$env:UV_CACHE_DIR = Join-Path $PWD 'training/.cache'
uv python install 3.11
uv venv --python 3.11 training/.venv
uv pip install --python training/.venv/Scripts/python.exe --index-url https://download.pytorch.org/whl/cpu 'torch==2.7.1+cpu'
uv pip install --python training/.venv/Scripts/python.exe -r training/requirements.txt
git clone https://github.com/orcahand/orca_sim.git training/.upstream/orca_sim
git -C training/.upstream/orca_sim checkout --detach 05e00dafd0a6eb2186d69d4e351c252a7bcffadd
uv pip install --python training/.venv/Scripts/python.exe -e training/.upstream/orca_sim
uv pip check --python training/.venv/Scripts/python.exe
```

`uv` 可提前在 Windows 上安装。本机还保留了 `training/.bootstrap/bin/uv.exe`，可用其绝对路径代替命令中的 `uv`。

## 训练与评估

```powershell
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
& .\training\.venv\Scripts\python.exe -u .\training\train_cube.py --steps 4096 --rollout 256 --envs 2 --eval-episodes 4 --out training/runs/my-first-ppo
```

- `--out` 指向一个尚未存在的目录，训练结束后包含 `model.zip` 和 `metrics.json`。
- 默认使用官方固定起点，红面朝下。也可用 `--train-start random` 随机化初始姿态并在 XY 方向添加 5 mm 范围的扰动。
- 4,096 步的快速练习走完整训练流程。要复现首轮约 20 万步实验，将 `--steps` 改为 `200000`、`--rollout` 改为 `1024`，并用 `--eval-episodes 32`。
- 评估比较随机动作、训练前策略和训练后策略。每组包含一次官方固定起点，以及 `--eval-episodes` 个随机起点。随机起点由固定种子生成，三组使用同一批起点。
- 成功采用官方的 15° 朝向阈值，同时排除掉落。官方环境一达到目标就结束回合，保持时间需另测。训练每次按完整 rollout 采样，实际步数可能略高于指定值。

## 观看策略和续训

```powershell
& .\training\.venv\Scripts\python.exe .\training\view_cube.py --model training/runs/v2-cube-ppo-200k/model.zip --start random --seed 30006
& .\training\.venv\Scripts\python.exe -u .\training\train_cube.py --resume-from training/runs/v2-cube-ppo-200k/model.zip --steps 256 --rollout 128 --envs 2 --train-start down --xy-jitter-mm 2 --eval-episodes 4 --out training/runs/resume-check
```

续训保存到新目录，`--steps` 表示追加步数。指标文件记录起始和累计步数。续训前评估使用加载的策略。把命令中的 `--steps` 和 `--rollout` 分别改为 `100000` 和 `1024`，把 `--eval-episodes` 改为 `32`，可以沿用首轮的评估条件做一次较长的专项训练。`--goal-bonus 30` 会在训练中成功翻面时加一次分，评估仍使用官方评分。

可用 `evaluate_cube.py` 做独立测试，重复指定 `--model` 让多份模型使用相同起点。`inspect_cube_policy.py` 可在仿真里打印单步预测和模拟关节目标。

```powershell
& .\training\.venv\Scripts\python.exe .\training\evaluate_cube.py --model training/runs/my-first-ppo/model.zip --episodes 20 --seed 41000
& .\training\.venv\Scripts\python.exe .\training\inspect_cube_policy.py training/runs/my-first-ppo/model.zip
```

在支持 MuJoCo 离屏渲染的环境里，可以导出同一起点的训练前后对照 GIF。

```powershell
& .\training\.venv\Scripts\python.exe .\training\replay_cube.py training/runs/v2-cube-ppo-200k
```

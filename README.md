# ORCA Hand 学习与实践记录

与朋友共同开展的 ORCA Hand 项目，记录 Windows 环境搭建、舵机通信排查、组装进度和后续验证。

本仓库当前用于保存学习与实验报告。使用的控制软件来自上游 ORCA Core；本阶段没有修改其控制代码。

## 当前进度

更新日期：**2026-12-03**。

| 项目 | 状态 | 依据 |
| --- | --- | --- |
| Windows / Anaconda 环境 | 已完成；Python 3.13.0，环境名 `orcahand` | 2026-12-01 检查，2026-12-03 复查 |
| ORCA Core 0.14.0 | 安装、导入和依赖检查通过 | `import orca_core`、`python -m pip check` |
| V2 右手配置 | 已生成完整独立配置，使用飞特通信设置 | 配置解析和字段对比通过 |
| 舵机 ID 1、3–17 | 据项目成员反馈，已完成编号 | 尚未在本记录中重新逐颗验收 |
| 准备用于 ID 2 的替换舵机 | 未能建立通信，内部原因未确定 | ORCA 查询无回复，成员反馈 FD 同样搜索不到 |
| 再次购买的新舵机 | **已下单，尚未到货** | 2026-12-03 项目成员确认 |
| 新件设置为 ID 2、接回整链及整手调试 | 待完成 | 需等待新件到货 |

## 报告与记录

- [第一阶段报告：环境搭建与舵机通信排查](reports/2026-12-03-环境搭建与舵机排查报告.md)
- [更新记录](CHANGELOG.md)

报告区分直接检测结果、项目成员反馈和待验证事项。后续到货验收、编号、组装与调试将沿用这一方式记录。

## 已验证的软件准备方式

以下命令用于 **Anaconda Prompt**。本项目采用 Python 3.13.0 和 ORCA Core 0.14.0；安装成功不等于整手硬件调试完成。

首次创建环境：

```bat
conda create -n orcahand python=3.13 -y
conda activate orcahand
```

从 PyPI 下载并解压 `orca_core-0.14.0.tar.gz`，进入包含 `pyproject.toml` 的源码根目录，然后执行：

```bat
python -m pip install .
python -m pip check
python -c "import orca_core; from importlib.metadata import version; print(version('orca-core'))"
```

重新打开终端后先执行 `conda activate orcahand`，再进入源码目录。环境已经安装成功时，无需反复安装。

0.14.0 的模型配置包含共享参数。首次准备自有配置时，在源码根目录使用上游提供的完整导出方法；已有 `config.yaml` 时应保留，不重复覆盖：

```bat
python -c "from orca_core import write_standalone_config; write_standalone_config('config.yaml', model_version='v2', model_name='orcahand-right')"
```

本次配置中的通信字段为：

```yaml
port: auto
motor_type: feetech
baudrate: 1000000
```

串口检查和只读扫描命令：

```bat
python -m serial.tools.list_ports -v
python scripts/configure_motor_chain.py config.yaml --motor-type feetech --scan
```

`--scan` 在本版本中查询 ID 1–40。**省略 `--scan` 会进入编号流程**，不能用于单颗补号件的纯检测。该流程按 17→1 的顺序组织整链，不能直接假定它会将单独接入的新件设为 ID 2。

## 新件到货后的下一步

1. 记录外壳型号，核对适用电压、接口和针序，断电接线。
2. 只接新件，先搜索并记录它实际回复的 ID、波特率和型号。
3. 通信确认后，单独将新件设为 ID 2；断电重启，再验证能否以 ID 2 回复。
4. 保留已编号的其他舵机，接回后检查 ID 1–17 是否齐全、是否重复，再继续组装。

当前无法据既有扫描结果判断异常件的内部损坏位置或责任原因。

## 参考资料与本地文件

- [ORCA Hand 项目](https://orcahand.com/)
- [ORCA Core 上游仓库](https://github.com/orcahand/orca_core)
- [ORCA Core 0.14.0 / PyPI](https://pypi.org/project/orca-core/0.14.0/)
- [本次参考的中文组装教程](https://orcahand.axisdot.com/#assembly)：26A 软件准备、26B 舵机编号；会话中核对的教程使用 0.13.0，本地实际使用 0.14.0。
- [飞特 FD 使用说明](https://ftservo.github.io/ftservo-wiki/tools/fd/)
- [飞特软件下载页](https://www.feetechrc.com/service/software.html)

本次仅同步报告和项目说明。下载的上游源码、压缩包、`FD.exe`、实际设备配置、环境及本地交接记录保留在本地；克隆本仓库后，需要另行准备上述工具。

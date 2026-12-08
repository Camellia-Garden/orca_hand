# ORCA Hand 学习与实践记录

与朋友共同开展的 ORCA Hand 项目，记录 Windows 环境搭建、舵机通信排查、组装进度和后续验证。

本仓库当前用于保存学习与实验报告。使用的控制软件来自上游 ORCA Core；本阶段没有修改其控制代码。

## 当前进度

更新日期：**2026-12-08**。

| 项目 | 状态 | 依据 |
| --- | --- | --- |
| Windows / Anaconda 环境 | 已完成；Python 3.13.0，环境名 `orcahand` | 2026-12-01 检查，2026-12-03 复查 |
| ORCA Core 0.14.0 | 安装、导入和依赖检查通过 | `import orca_core`、`python -m pip check` |
| V2 右手配置 | 已生成完整独立配置，使用飞特通信设置 | 配置解析和字段对比通过 |
| 手指舵机 ID 2–17 | **据成员最新反馈，全部已编号；通信验收待完成** | 2026-12-08 最新说明，尚未提供验收输出 |
| 主舵机 / 腕部 ID 1 | 据成员最新反馈，尚未完成编号 | 以最新说明为当前状态，早期记录保留在报告中 |
| 此前无回复的替换件 | 内部原因未确定 | 历史 ORCA 查询无回复，成员反馈 FD 同样搜索不到 |
| 再次购买的新舵机 | 已到货；成员随后确认除 1 号外均已编号 | 未将该反馈写成助手已独立复验 |
| 整手调试 | 待完成 | 先验收 2–17，再完成 1 号及整链复验 |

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

## 当前验收：已编号的 ID 2–17

1. 关闭外部电源并拔下 USB，暂不接入尚未完成的 1 号，将已编号的 16 颗手指舵机连接到 URT-2 的 TTL 总线；检查针序、接头和额定供电后恢复供电。
2. 关闭 FD 或其他占用串口的程序。在 Anaconda Prompt 执行 `conda activate orcahand`，进入解压的 `orca_core-0.14.0` 源码目录，运行上方带 `--scan` 的命令。
3. 查看 **`feetech @ 1,000,000 bps`** 对应行，逐项核对是否包含 `2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17`。当前不要求 1 号出现。若缺号、只有其他波特率回复或出现非预期 ID，先保留日志排查。
4. 该命令遍历多个协议与波特率，最后的总数是扫描结果累计值，不能替代指定波特率下的 ID 集合核对；命令成功退出也不表示 16 颗全部通过。
5. 连续扫描两次，再完全断电重启后复扫一次；每次都应在 1 Mbps 下找到 2–17，用于初步检查通信重复性及编号保存情况。

本验收仅确认编号与基本通信，不证明每个 ID 对应的实物安装位置、力矩和机械动作均正确。若同总线有重复 ID，扫描本身不能可靠列出重复的实物，应断电后拆分单颗核对。1 号和整链尚未完成时，先不运行整手张紧、校准或动作示例。

本次已核对本地扫描实现，没有代替用户运行硬件检测；等待扫描输出再记录通过情况。

## 到货时制定的接线与验收流程

2026-12-08，成员转述老师提醒：应接线完成后再上电，带电插接时各引脚接触先后可能引发损坏。本项目将其作为操作风险记录；没有证据确认此前异常件就是因此损坏。

1. **切断 V1/G 外部供电，并拔下 URT-2 的 USB。** 改接、更换舵机前都先这样处理。
2. 仅连接新件，核对外壳型号、适用电压、接口和针序，把 TTL 三针插头插稳。成员确认新件与之前同型号，但本次没有独立读取新件规格书或实测供电；使用此前 12 V 电源须以该型号规格允许为前提。
3. 按所用组装教程的恢复供电步骤，接回 USB，再恢复外部供电；接线完成后的供电恢复顺序与带电插接舵机是两件事。通电期间不插拔舵机三针线。
4. 使用上面的 `--scan` 命令先查询，记录实际回复的 ID、波特率和型号。
5. 通信确认后，单独将新件设为 ID 2；断电重启，再验证能否以 ID 2 回复。此后成员已反馈 2–17 均完成编号，当前按上一节进行验收，不重复写号。
6. 待 1 号也完成后，再次断开两路供电后接回整链，上电检查 ID 1–17，再继续组装。

操作依据见下方组装教程和飞特接线资料；老师提醒及原理参考已追加到阶段报告的 2026-12-08 补记中。

当前无法据既有扫描结果判断异常件的内部损坏位置或责任原因。

## 参考资料与本地文件

- [ORCA Hand 项目](https://orcahand.com/)
- [ORCA Core 上游仓库](https://github.com/orcahand/orca_core)
- [ORCA Core 0.14.0 / PyPI](https://pypi.org/project/orca-core/0.14.0/)
- [本次参考的中文组装教程](https://orcahand.axisdot.com/#assembly)：26A 软件准备、26B 舵机编号；会话中核对的教程使用 0.13.0，本地实际使用 0.14.0。
- [飞特 FD 使用说明](https://ftservo.github.io/ftservo-wiki/tools/fd/)
- [飞特调试板与接线说明](https://ftservo.github.io/ftservo-wiki/tools/adapters/)：要求断电接线并核对针序、电压。
- [飞特软件下载页](https://www.feetechrc.com/service/software.html)

本次仅同步报告和项目说明。下载的上游源码、压缩包、`FD.exe`、实际设备配置、环境及本地交接记录保留在本地；克隆本仓库后，需要另行准备上述工具。

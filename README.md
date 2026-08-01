# ECE652 S26 Take-Home Final - Deadline Monotonic Simulator

## 完成状态

项目已经完成 PDF 中列出的程序、测试、Git 历史和提交结构要求。主程序是仓库顶层的 `ece_652_final.py`，使用 Python 3.10 可用的标准库，不依赖第三方包，也不会在标准输出中打印题目要求之外的调试信息。

最终提交文件夹：

```text
D:\学习资源\杨欣妍研究生\第三学期\ECE652\take home final\Take-Home-Final-Finish
```

最终可上传到 Learn 的 ZIP 文件：

```text
ECE652_take_home_final_Wenhao_Fang.zip
```

该 ZIP 直接以仓库内容为顶层，包含隐藏的 `.git` 目录；`ece_652_final.py` 不在任何嵌套文件夹中。

## 环境决定

不需要创建虚拟环境。项目只使用 Python 3.10 默认安装中自带的模块：`dataclasses`、`decimal`、`fractions`、`heapq`、`math`、`pathlib`、`sys` 和 `typing`。测试也只使用标准库 `unittest`。

建议使用 Python 3.10，以便与老师的运行环境完全一致。代码另外通过了 Python 3.10 语法兼容检查，并在本机 Python 3.12 和 3.13 环境完成了测试。

## 如何运行

先进入提交文件夹：

```powershell
cd "D:\学习资源\杨欣妍研究生\第三学期\ECE652\take home final\Take-Home-Final-Finish"
```

Windows：

```powershell
python ece_652_final.py workload1.txt
```

Linux、macOS 或老师给出的命令格式：

```bash
python3 ece_652_final.py workload1.txt
```

对于 `workload1.txt`，标准输出严格为：

```text
1
0,1
```

第一行 `1` 表示可调度，第二行按输入顺序列出每个任务在第一个超周期内的抢占次数。不可调度时输出第一行 `0`，第二行为空行。

## 如何运行测试

在仓库顶层执行：

```powershell
python -m unittest -v
```

或：

```bash
python3 -m unittest -v
```

测试覆盖老师给出的全部 workload，以及以下边界情况：

- 精确到 0.001 的小数时间与超周期计算；
- 相对截止期大于周期、同一任务作业可能跨越下一次释放；
- 相同相对截止期时按输入顺序稳定决定优先级；
- 一个作业恰好在高优先级任务释放时完成，不误算为抢占；
- 超周期右边界的释放不计入第一个超周期；
- 非法输入仍保持恰好两行标准输出。

## 老师提供的测试结果

`ece_652_final.py` 的实际输出已与 `expected_results_652.txt` 逐字符比较，结果全部一致：

| Workload | 可调度 | 抢占次数/第二行 |
| --- | --- | --- |
| `workload1.txt` | 1 | `0,1` |
| `workload2.txt` | 0 | 空行 |
| `workload3.txt` | 1 | `0,0,0,7,0` |
| `workload4.txt` | 1 | `0,1,0,0` |
| `workload5.txt` | 1 | `0,3,0,0` |
| `workload6.txt` | 0 | 空行 |

## 实现说明

### 输入和时间精度

每一行严格解析为 `execution,period,deadline`。所有值使用 `Decimal` 读入并乘以 1000 转换为整数 tick，因此 `0.001` 精度的释放、完成和截止期比较不会出现二进制浮点误差。任务编号就是文件中的行号顺序，从 `T0` 开始。

### Deadline Monotonic 优先级

相对截止期越短，静态优先级越高。若两个任务的相对截止期相同，使用输入顺序作为确定性的优先级决胜规则，靠前的任务优先级更高。

### 可调度性

实现没有把利用率调度界误当成必要条件。程序对 Deadline Monotonic 的固定优先级顺序执行任意截止期响应时间检查，并检查每个任务在其 level-i busy period 中可能出现的所有作业。因此，题目允许的 `deadline > period` 情况也被覆盖，而不是只检查第一个作业或只支持 constrained deadline。

### 抢占模拟

程序使用事件驱动方式实际模拟区间 `[0, H)`，其中 `H` 是所有任务周期的最小公倍数。释放队列和就绪队列都使用标准库堆结构，只在释放、完成和调度切换事件处推进时间，不按 0.001 逐 tick 空转。

当一个尚未完成的运行作业因更高优先级任务就绪而被切走时，原任务的抢占计数增加一次。恰好完成后发生的调度切换不算抢占；时间 `H` 上的释放属于下一个超周期，也不计入第一个超周期。

### 性能

官方 6 个 workload、完整单元测试和额外随机验证的执行时间远低于题目规定的单个 workload 60 秒上限。事件驱动设计也避免了按最小时间精度遍历整个超周期。

## PDF 要求与文件对应关系

| PDF 要求 | 对应文件/实现 | 状态 |
| --- | --- | --- |
| Python 3 主文件名必须为 `ece_652_final.py` | `ece_652_final.py` 位于仓库顶层 | 完成 |
| 接受一个 workload 文件名参数 | `main()` 和 `load_tasks()` | 完成 |
| 每行三个正数，精度可到 0.001 | `Decimal` 解析并转为整数 tick | 完成 |
| 单核 Deadline Monotonic 调度 | 静态 DM 优先级和事件驱动就绪队列 | 完成 |
| 判断任务集是否可调度 | 任意截止期固定优先级响应时间检查 | 完成 |
| 统计第一个超周期的每任务抢占次数 | `simulate_first_hyperperiod()` | 完成 |
| 可调度时输出 `1` 及逗号分隔计数 | `main()` 的两行输出 | 完成 |
| 不可调度时输出 `0` 及空白第二行 | `main()` 的两行输出 | 完成 |
| 不使用 Python 3.10 之后的新特性 | 已执行 Python 3.10 AST 语法检查 | 完成 |
| 不使用默认 Python 3.10 之外的库 | 主程序和测试均仅使用标准库 | 完成 |
| 不产生额外输出 | 6 组 CLI 测试确认 stdout 精确且 stderr 为空 | 完成 |
| 使用额外测试文件验证 | `test_ece_652_final.py` 和 workload 1-6 | 完成 |
| Git 仓库有规律、含义明确的提交历史 | 隐藏目录 `.git` | 完成 |
| ZIP 顶层含主程序和 `.git` | 最终 `ECE652_take_home_final_Wenhao_Fang.zip` | 完成 |

## 每个文件的用途

| 文件/目录 | 来源 | 用途 |
| --- | --- | --- |
| `ece_652_final.py` | 本项目实现 | 老师要求的唯一程序入口、调度性判断和抢占模拟 |
| `test_ece_652_final.py` | 本项目测试 | 标准库单元测试和边界条件回归测试 |
| `workload1.txt` - `workload6.txt` | 老师提供的 ZIP | 官方测试输入，已解压到仓库顶层便于直接运行 |
| `expected_results_652.txt` | 老师提供的 ZIP | 官方期望结果，用于逐字符核对 |
| `README.md` | 本项目文档 | 运行方法、设计说明、验证结果和要求映射 |
| `.gitignore` | 本项目配置 | 忽略缓存、虚拟环境、临时文件和生成的提交 ZIP |
| `.git/` | Git 自动生成 | 完整开发提交历史和仓库本地配置；必须包含在提交 ZIP 中 |

原始 `ece_652_final_exam_extra_files.zip` 的作用就是提供 6 个 workload 和对应结果；这些内容已经原样解压到仓库顶层。原始考试 PDF 和原始额外文件 ZIP 不属于老师列出的运行必需文件，因此没有复制进提交仓库。

## Git 配置和提交历史

本仓库的本地 Git 身份已经设置为：

```text
user.name  = Wenhao Fang
user.email = fwh2042670206@gmail.com
```

它只覆盖本项目，不会意外修改其他仓库的身份。查看开发历史：

```powershell
git log --oneline --decorate
```

提交按初始化测试数据、输入模型、核心模拟器、测试和文档分阶段完成，每条提交消息都描述对应开发进度。

## 提交前复核命令

```powershell
python -m unittest -v
python ece_652_final.py workload1.txt
git status
git log --oneline --decorate
```

Learn 上应上传 `ECE652_take_home_final_Wenhao_Fang.zip`，不是只上传单个 `.py` 文件。解压后应立即看到 `ece_652_final.py`、`.git`、本 README 和测试数据，不能再多一层 `Take-Home-Final-Finish` 文件夹。


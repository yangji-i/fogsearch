# FogSearch：搜索机器人什么时候应该停止相信声音？

**When Should a Search Agent Stop Trusting Audio?** — CIS 7000, Fall 2026 课程项目

> 一个机器人在有内墙的房间里找人。它能**看**（视野 2 格，不能穿墙），也能**听**（6 个麦克风估计声音方向）。
> 坏人用喇叭播放另一个人的声音，想把机器人骗走。
>
> 我们研究两个问题：
> 1. **什么时候听声音反而比不听更慢？**
> 2. **用眼睛看到的地图，能不能识破假声音？**

Proposal 原文：[`proposal/7000_final_proposal.pdf`](proposal/7000_final_proposal.pdf)

---

## 目录

1. [5 分钟快速上手](#1-5-分钟快速上手)
2. [项目结构：每个文件在干什么](#2-项目结构每个文件在干什么)
3. [方法详解：代码每一步怎么做](#3-方法详解代码每一步怎么做)
4. [实验设计](#4-实验设计)
5. [怎么看结果](#5-怎么看结果)
6. [主要结论](#6-主要结论)
7. [与 proposal 的差异](#7-与-proposal-的差异)
8. [局限性](#8-局限性)
9. [常见问题](#9-常见问题)

---

## 1. 5 分钟快速上手

### 1.1 不想跑代码，只想看结果

**不需要安装任何东西**，直接打开这些文件：

| 想看什么 | 打开 |
|---|---|
| 结果文字总结 | [`results/audio-full-mixture/FINDINGS.md`](results/audio-full-mixture/FINDINGS.md) |
| 最重要的一张图（什么时候声音帮倒忙） | [`results/audio-full-mixture/02_audio_trust_regions.png`](results/audio-full-mixture/02_audio_trust_regions.png) |
| 机器人路线动画（下载后用浏览器打开） | [`results/audio-full-mixture/demo.html`](results/audio-full-mixture/demo.html) |
| 听机器人实际听到的混合声音 | [`results/audio_validation/listen_mixture.wav`](results/audio_validation/listen_mixture.wav) |
| 对照：真人原声 / 假声原声 | [`target_original.wav`](results/audio_validation/target_original.wav) / [`decoy_original.wav`](results/audio_validation/decoy_original.wav) |
| 结果怎么讲（中文解读） | [`docs/RESULTS_INTERPRETATION_ZH.md`](docs/RESULTS_INTERPRETATION_ZH.md) |
| 最终报告（英文） | [`report/FogSearch_final_report.pdf`](report/FogSearch_final_report.pdf)（原文 [`.md`](report/FogSearch_final_report.md)） |
| ★ 最终展示（英文，19 页，含逐页演讲稿） | `FogSearch Final presentation.pptx` |
| 简版 slides（12 页） | `FogSearch 中文 presentation.pptx` / `FogSearch English presentation.pptx` |

### 1.2 安装

推荐 **Python 3.12**（正式结果用 3.12 生成）；3.13 也已测试过：安装依赖、15 个单元测试和 `verify_audio_results` 都能通过。更新的 Python 版本 pyroomacoustics 可能还没有预编译包。

**macOS / Linux：**

```bash
git clone https://github.com/yangji-i/fogsearch.git
cd fogsearch
python3.12 -m venv .venv-project
source .venv-project/bin/activate
python -m pip install -r requirements.txt
```

**Windows (PowerShell)：**

```powershell
git clone https://github.com/yangji-i/fogsearch.git
cd fogsearch
py -3.12 -m venv .venv-project
.\.venv-project\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements-lock.txt` 记录了我们实际跑实验时的精确版本，如果结果对不上可以用它安装：`pip install -r requirements-lock.txt`。

### 1.3 检查环境没问题

```bash
python -m unittest discover -s tests -v     # 15 个测试，应全部 OK，约 1 秒
python -m tools.validate_acoustics          # 声学验证，导出可以听的 WAV
```

### 1.4 跑实验

```bash
# 小规模试跑，只用来检查流程能不能跑通，不用于结论
python run.py --preset smoke --out results/my-smoke

# 正式规模（第一次需要计算房间声学，较慢；之后会用缓存）
python run.py --preset full --out results/my-full --workers 4

# 跑完后核对结果、做补充分析
python -m tools.verify_audio_results results/my-full
python -m tools.analyze_matched_controls results/my-full
```

| 参数 | 含义 |
|---|---|
| `--preset smoke` | 4 / 4 / 4 张地图（calibration / tuning / test），只测流程 |
| `--preset quick` | 12 / 12 / 52 张地图，完整攻击网格 |
| `--preset full` | 40 / 40 / 200 张地图，**正式结果用这个** |
| `--out` | 输出文件夹。**每次用新名字**，避免覆盖已有结果 |
| `--workers` | 并行进程数，按 CPU 核数设置 |
| `--order` | 声音反射次数，默认 3。不要把不同 order 的结果混在一起比较 |

> ⏱ 参考耗时：MacBook 上 `full` 主阶段约 2–4 分钟（已有缓存时）。第一次运行要计算房间响应，会慢很多；结果存在 `data/rir_cache/`（约 800 MB，不上传 GitHub，每个人本地自动生成）。

> 💡 如果 macOS 报 matplotlib 缓存目录权限错误，先运行：
> `export MPLCONFIGDIR=/tmp/fogsearch-mpl XDG_CACHE_HOME=/tmp/fogsearch-cache`

---

## 2. 项目结构：每个文件在干什么

```
fogsearch/
├── run.py                       ← 主入口：python run.py 就是跑整个实验
├── requirements.txt             ← 依赖
├── fogsearch/                   ← 核心代码
│   ├── acoustics.py             ← 【耳朵】声音在房间里传播 → 6 麦克风录音 → 算方向
│   ├── audio_search.py          ← 【大脑】机器人怎么猜人在哪、怎么测谎、怎么走
│   ├── audio_experiment.py      ← 【实验】地图分组、选参数、跑所有条件、存结果
│   ├── audio_reporting.py       ← 【统计】算 Δ、置信区间、假设检验、画图、生成 demo
│   ├── grid.py                  ← 绕墙最短路（BFS）
│   ├── benchmark.py             ← 造地图（make_world）+ 通用工具；也含旧的非音频实验
│   └── reporting.py             ← demo.html 页面模板等共享工具
├── tools/
│   ├── validate_acoustics.py    ← 检查声学模拟没出错，导出 WAV
│   ├── verify_audio_results.py  ← 检查结果文件完整、数字能对上、代码没被改过
│   ├── analyze_matched_controls.py ← 补充分析（相同误报率下比较检查器等）
│   ├── render_results.py        ← 从已有 CSV 重新画图（不重跑实验）
│   ├── vision_attack_pilot.py   ← 探索性试验：视觉攻击、视觉+声音联合攻击
│   └── audit_audio.py           ← 旧版音频表审计（历史）
├── tests/                       ← 单元测试
├── data/audio/                  ← 4 段真人语音（VCTK 样本），来源见该目录 README
├── results/
│   ├── audio-full-mixture/      ← ★ 当前主结果（200 张测试地图）
│   ├── vision-attack-pilot/     ← 探索性：视觉/联合攻击（同样 200 张测试地图）
│   ├── audio-full/              ← 旧版 λ 的同规模结果，仅作对照
│   ├── audio/                   ← 52 张测试地图的版本
│   ├── audio-smoke/             ← 流程检查，不用于结论
│   ├── audio_validation/        ← 声学验证结果和 WAV
│   └── synthetic/               ← 早期非音频实验，不用于当前结论
├── docs/                        ← 中文说明、slides / report 提纲
├── report/                      ← ★ 最终报告（英文 Markdown + PDF）
├── FogSearch 中文 presentation.pptx / FogSearch English presentation.pptx ← 展示 slides
├── proposal/                    ← Proposal PDF
└── archive/                     ← 历史代码，不再使用
```

**只需要关心 `fogsearch/` 里前 4 个文件**，其他都是辅助。

---

## 3. 方法详解：代码每一步怎么做

### 核心概念：Δ（audio advantage）

**衡量标准只有一个：找到人用了几步**（上限 80 步）。

> **Δ = 不听声音的步数 − 听声音的步数**
> - Δ > 0：声音有帮助（省了步数）
> - Δ < 0：声音帮倒忙（被骗多走了）
>
> "trust boundary" 就是 Δ 从正变负的地方。

### 3.1 造地图 — `benchmark.make_world`, `grid.py`

- **12×12 格子**，每格 0.5 m，整个房间 6 m × 6 m。
- 随机放 **0–3 道内墙**，每道墙留一个门。
- 随机选机器人**起点**和人的位置（**目标**）。
- 预先计算：任意两格之间能不能直接看见（有没有墙挡着）、方向角、直线距离。
- `grid.bfs`：计算从一格走到其他每一格最少几步（绕墙走）。

### 3.2 模拟声音 — `acoustics.py`

**目的：不是直接编一个"方向偏了几度"的数字，而是真的模拟声音在房间里传播，再从声音波形里算方向。**

```
真人录音 ──→ 房间反射/遮挡 ──→ 6 个麦克风的波形 ──→ SRP-PHAT ──→ 估计的方向
              (pyroomacoustics)    (目标声 + 假声 + 噪声)
```

| 步骤 | 代码 | 做了什么 |
|---|---|---|
| 读录音 | `SpeechBank` | 读 `data/audio/` 的 4 段真人语音，转成 16 kHz，统一音量。每一步截取 **0.5 秒**，起始位置随机。目标人和坏人用**不同人**的声音 |
| 房间形状 | `room_polygon` | 把所有空地格子拼成房间轮廓（多边形，内墙会让它凹进去） |
| 声音传播 | `AudioScene._cached_rir` | **镜像声源法**：把墙当镜子，声音碰墙会反射，最多算 3 次反射。**墙挡住直达声**，人在墙后时只能听到反射声。算好的"房间响应"缓存到 `data/rir_cache/` |
| 麦克风录音 | `component`, `recording` | 真声音 ⊛ 房间响应 = 每个麦克风听到的声音。被攻击时：**目标声 + 假声（大 6 dB，约 2 倍振幅）+ 微小噪声**。人的声音一直都在，不会被替换 |
| 算方向 | `srp_phat` | 6 个麦克风排成直径 10 cm 的圆。声音从某个方向来时，各个麦克风听到的**时间先后**略有不同。把 360° 每一度都试一遍，看哪个方向和实际录音最吻合 → 估计方向。只用 300–3400 Hz（人声频段） |
| 太小声 | `observe` + 能量阈值 | 声音能量低于阈值 → **不给方向**，不瞎猜 |

### 3.3 机器人怎么找人 — `audio_search.episode`

每一局最多 80 步，**每一步**依次做：

**① 看**
标记周围 2 格内、没被墙挡住的格子为"已看过"。看到人 → 结束，记下步数。已看过的空格，人肯定不在那里。

**② 这一步被不被攻击？**
掷硬币，**概率 p 被攻击**。假声音放在哪里（`choose_decoy`）：和人到机器人的距离一样远，方向偏 **s 度**。

| 坏人类型 | 行为 |
|---|---|
| `coherent`（固定假源） | 开局放好位置，之后**一直不动** |
| `random`（随机假源） | 每次攻击都**重新放**，随机放在左偏或右偏 |

**③ 听**
用 3.2 得到一个方向 z。如果 z **更接近假声音**而不是真人 → 这一步记为 **fooled（被骗）**。

**④ 更新"人可能在哪"（belief）**
每个格子有一个分数。听到方向 z 后，对每个格子问："如果人在这格，声音应该从哪个方向来？"和 z 越接近，加分越多。
- **wall-aware**：机器人和某格之间隔着墙时，声音本来就容易偏，所以对那一格的要求放宽一些（宽度从 calibration 地图上实际测量）。

**⑤ λ：信任程度** — 函数 `audio_loglik`

```
每格的得分 = λ × (高斯：方向越吻合分越高)  +  (1−λ) × (均匀：这句话是乱说的)
```

- λ 的意思：**机器人认为"这次听到的方向是真的"的概率**。
- λ = 1：完全相信（就是 `fixed` 机器人）。λ = 0：完全不听。
- 中间值：一次错误的方向**最多只能扣有限的分**，不会因为一次假声就把正确区域判死。

> 打比方：路人说"人在东边"。λ = 0.3 意味着"他有 30% 的可能说的是真话，70% 可能在乱说"。

**⑥ 两个测谎器（检查器）**

| 检查器 | 怎么判断 | 直觉 |
|---|---|---|
| **time check**（时间检查） | 取最近 4 次的（位置，方向）。如果找不到任何一个格子能让这 4 个方向都大致指向它 → 可疑 | 人不会动，4 次方向应该指向同一个点 |
| **map check**（地图检查） | 如果听到的方向上，**只有已经看过的空格子** → 可疑 | 眼睛看过那里没人，声音肯定有问题。这就是"用视觉检查听觉" |

- 被判可疑的那一步：**不用声音**（等于这一步 λ = 0）。
- 门槛怎么定：在**没有攻击**的 tuning 地图上，让检查器只有 **5%** 的概率冤枉真声音。

**⑦ 走一步**
选一个"可能性高、又不太远"的格子当目标（`belief ÷ (距离+1)` 最大的格子），沿最短路走一步。

### 3.4 比较的机器人

| 名字 | 是什么 | 用途 |
|---|---|---|
| `oracle` | 直接知道人在哪 | 最快的理论下限 |
| `blind` | 完全不听声音 | **Δ 的比较基准** |
| `fixed` | 完全相信声音（λ = 1） | 主角：看它什么时候被骗 |
| `tuned` | 事先知道攻击强度，在 tuning 地图上选好 λ | 看"少信一点"能挽回多少（H1b） |
| `temporal` | fixed + time check | 测谎器效果（H2） |
| `map` | fixed + map check | 测谎器效果（H2） |
| `both` | fixed + 两个检查器 | 测谎器效果（H2） |
| `perfect` | 恰好跳过所有被骗的步 | 测谎器的理论上限 |

**对照实验（controls）**——改变机器人的输入，用来区分"感知错了"还是"推理错了"：

| 对照 | 输入换成什么 | 回答什么问题 |
|---|---|---|
| `input_mode=arriving` | 真实的声音到达方向（最强的那条反射路径） | 去掉 SRP-PHAT 的估计误差后，还剩多少损失？ |
| `input_mode=straight` | 直线方向（假装没有墙的反射） | 墙的影响有多大？ |
| `input_mode=shuffled` | 误差大小一样，但每一步随机打乱 | 误差连续出错是否更糟？（H4） |
| `wall_aware=False` | 所有格子用同一个宽度 | 考虑墙有没有用？ |

---

## 4. 实验设计

### 4.1 地图分组（像考试：练习题和考试题分开）

| 组 | 数量（full） | 用途 |
|---|---|---|
| **calibration** | 40 | 测量没有攻击时方向一般偏几度（得到 wall-aware 的宽度），以及多小的声音算"没声音" |
| **tuning** | 40 | 选 λ（每种攻击各选一个），定检查器门槛 |
| **test** | 200 | **正式考试，所有报告的数字都来自这里** |

有墙的地图在三组之间不重复。没有墙的房间只有一种形状，三组必然共享，但起点和目标不同。

### 4.2 攻击网格

- 坏人类型 × 角度 s × 概率 p = **2 × 3 × 4 = 24 种攻击**，再加上无攻击（honest）
- s ∈ {45°, 90°, 180°}，p ∈ {0.25, 0.5, 0.75, 1}

### 4.3 公平比较（配对）

同一张地图、同一个起点和目标、同一串硬币、同一段录音片段，**所有机器人都跑一遍**，然后一对一比较。full 版本共 **32,800 局**。

### 4.4 统计方法

- **95% 置信区间**：把 200 张测试地图按"地图形状"有放回地重抽 2000 次（cluster bootstrap），看 Δ 的波动范围。**区间不包含 0 → 效果可靠**。
- **4 个主检验**（实验前写在 `analysis_plan.json` 里，避免事后挑结果）：

| 检验 | 内容 |
|---|---|
| H1a | 在实际误差相近时，固定假源是否比随机假源更伤害搜索 |
| H1b | 调好的 λ 是否比完全相信更好 |
| H2(i) | 地图检查是否比时间检查抓到更多假声音 |
| H4 | 真实声学误差是否比打乱顺序的误差更伤害搜索 |

  因为同时做了 4 个检验，用 **Holm 校正**把 p 值调严格，防止碰巧显著。
- **分解（decomposition）**：把"比 oracle 多走的步数"拆成四份：
  `估计误差 (estimation) + 墙的影响 (walls) + 信任过度 (trust) + 剩余正常搜索 (remaining)`。
  拆法和替换顺序有关，所以两种顺序都报告（`perception_first` / `trust_first`）。

---

## 5. 怎么看结果

以 `results/audio-full-mixture/` 为例。

### 5.1 四张图

| 图 | 怎么看 |
|---|---|
| `01_audio_baselines.png` | 无攻击时各机器人的平均步数。越矮越好。oracle 最矮，blind 最高，听声音的机器人在中间 |
| `02_audio_trust_regions.png` | ★ **最重要**。每个小格是一种攻击（横轴 p，纵轴 s），数字是 Δ。**蓝色 = 声音有帮助，红色 = 帮倒忙**，`*` = 置信区间不含 0。对比第一列 `fixed` 和第二列 `tuned`：调好信任后，红色基本消失 |
| `03_audio_defense_walls.png` | 左：各方法在所有攻击上的平均 Δ。右：墙数（0–3）对步数的影响 |
| `04_audio_decomposition.png` | 多走的步数分别来自哪里（估计误差 / 墙 / 信任过度 / 剩余搜索），两种顺序 |

### 5.2 文件说明

**先看这几个：**

| 文件 | 内容 |
|---|---|
| `FINDINGS.md` | 自动生成的文字总结 |
| `hypothesis_tests.csv` | 4 个主检验：`effect` 效果大小，`lo`/`hi` 95% 区间，`p` 原始 p 值，`holm_p` 校正后 p 值（< 0.05 算显著） |
| `comparisons.csv` | 每种攻击 × 每个机器人的 **Δ** 和 95% 区间（`delta`, `delta_lo`, `delta_hi`） |
| `summary.csv` | 每种攻击 × 每个机器人的平均步数（`mean_rounds`）、成功率、检查器的检出率（`recall`）和误报率（`honest_fpr`）、被骗比例（`fooled_rate`） |

**深入分析用：**

| 文件 | 内容 |
|---|---|
| `episodes.csv` | **每一局一行**：步数（`rounds`）、是否找到、被攻击 / 被骗 / 被标记的次数等 |
| `steps.csv.gz` | **每一步一行**（44 万行，已压缩）：估计方向、误差、是否被骗、检查器得分等。用 `pandas.read_csv('steps.csv.gz')` 直接读 |
| `wall_summary.csv` | 按墙数（0–3）统计：方向误差中位数、无方向比例、步数、误报率（H3） |
| `detection_and_delay.csv` | 检查器的检出率、准确率、误报率、从第一次被骗到第一次被抓的延迟（H2 ii/iii） |
| `detector_same_stream_fpr.csv` | 两个检查器在同一批诚实数据上的实际误报率 |
| `matched_fpr_roc.csv` | 补充分析：在**相同误报率**（1%、5%、10%）下比较两个检查器 |
| `matched_error_pairs.csv` / `matched_error_distributions*.{csv,json}` | H1a 的误差匹配配对 |
| `decomposition.csv` | 每张地图的分解结果 |
| `tuning.csv` | 每种攻击下，tuning 地图上每个 λ 的平均步数和最终选中的 λ（`selected_trust`） |
| `settings.json` | 选中的 λ 和检查器门槛 |
| `calibration.json` | wall-aware 宽度、能量阈值、校准误差 |
| `manifest.json` | 参数、地图划分、录音文件指纹、代码指纹 |
| `analysis_plan.json` | 实验前写好的 4 个检验定义 |
| `traces.json` / `demo.html` | 几局的完整路线，供 demo 回放 |

### 5.3 用 Python 读结果的例子

```python
# pandas 已列在 requirements.txt 里（只用于分析，跑实验不需要）
import pandas as pd
R = 'results/audio-full-mixture/'

# 每种攻击下各机器人的 Δ
cmp = pd.read_csv(R + 'comparisons.csv')
main = cmp[(cmp.input_mode == 'estimated') & cmp.wall_aware]
print(main.pivot_table(index=['attack', 's', 'p'], columns='policy', values='delta').round(1))

# 4 个主检验
print(pd.read_csv(R + 'hypothesis_tests.csv')[['test', 'effect', 'lo', 'hi', 'holm_p']])

# 逐步数据
steps = pd.read_csv(R + 'steps.csv.gz')
print(steps.groupby('walls')['error'].median())   # 墙越多，方向误差越大
```

---

## 6. 主要结论

数字来自 `results/audio-full-mixture/`（每种条件 200 张测试地图）。

| 假设 | 结果 | 关键数字 |
|---|---|---|
| **H1** 诚实声音有帮助；攻击越强 Δ 越低，最强时为负 | ✅ 支持 | 不听 22.85 步，听 12.99 步，**Δ = +9.86** [8.11, 12.05]。fixed 在 11/24 种攻击下 Δ < 0，最坏 −23.3（random, s=180°, p=1） |
| **H1a** 误差相近时，固定假源比随机假源更坏 | ❌ 不支持 | 差 0.25 步，区间 [−4.5, 4.9]，Holm p = 0.93 |
| **H1b** 调好 λ 比完全相信更好 | ✅ 支持 | tuned 比 fixed 平均少走 **7.66 步** [5.36, 9.24]，Holm p = 0.0004；tuned 只在 2/24 种攻击下 Δ < 0 |
| **H2(i)** 地图检查比时间检查更能抓到假声音 | ✅ 支持 | 相同 5% 误报率下：地图检查 **55%**，时间检查 **28%**；Holm p = 0.0004 |
| **H2(ii)** 时间检查更容易抓随机假源 | ✅ 支持 | 检出率：随机 29.5%，固定 16.2% |
| **H2(iii)** 固定假源被抓得更晚 | 🟡 部分支持 | 时间检查的延迟：固定 7.7 步，随机 6.1 步 |
| **H3** 墙越多，误差和误报越多，Δ > 0 的设置越少 | 🟡 一半支持 | 方向误差中位数 1° → 6° → 21° → 20°，误报也增加 ✅；但 Δ > 0 的设置反而变多 ❌，因为有墙时不听声音的机器人慢得更多 |
| **H4** 真实误差比打乱顺序的误差更伤害搜索 | ❌ 不支持 | −0.52 步，区间 [−1.97, 0.71] |

**一句话总结：**
> 诚实的声音能省约 43% 的步数，但强假声会让完全相信声音的机器人比不听更慢。"半信半疑"（调好的 λ）几乎在所有攻击下都能保住声音的好处；用视觉地图检查声音，比只看声音前后是否一致更有效。

---

## 7. 与 proposal 的差异

大部分设计严格按 proposal 实现，逐项对照见 [`docs/PROPOSAL_ALIGNMENT.md`](docs/PROPOSAL_ALIGNMENT.md)。主要差异：

1. **λ 的形式（重要）**
   proposal 写的是似然 "raised to a trust weight λ"（λ 次方）。实验发现：机器人总是走向 belief 最高的格子，而 λ 次方只改变"有多确定"，几乎不改变"哪格最高"，所以 λ = 0.25 / 0.5 / 1 时机器人路线几乎一样。结果 tuned 机器人只学会了"开或关声音"（24 种攻击中 13 种选了 λ = 0）。
   现在改为**混合模型** `λ·高斯 + (1−λ)·均匀`。λ = 0 和 λ = 1 的含义和 proposal 完全一致，只有中间值的行为不同。
   旧版结果保留在 `results/audio-full/`；λ = 1 的机器人（fixed、map、both 等）两版结果完全相同，变的只有 tuned。
2. **语音数据**：只用了 4 段 VCTK 样本，不是完整数据集，也没有用 FSD50K。
3. **H1a 的误差匹配**是近似的（同一张地图上，平均误差相差 15° 以内的配对）。
4. **可选的视觉-语言模型小实验没有做**（proposal 附录 A 写明它不属于主研究）。报告里已说明。

---

## 8. 局限性

- 是 **2D 声学仿真**，不是真实房间录音或真机器人。
- 只算到 3 次反射，**没有绕射和穿墙**：某些位置可能完全听不到（记为"无方向"）。
- 只有 4 段语音，不能声称对所有说话人都成立。
- "真实到达方向"定义为能量最强声源的最强反射路径，在多路径、多声源时不是唯一定义。
- `tuned` 事先知道攻击强度，是参考方法，不是会自己识别攻击的防御。
- 选出的 λ 在相邻攻击设置之间会跳动（tuning 曲线比较平），例如 random s=90° p=1 在 tuning 上选了 λ = 1，测试时 Δ = −6.7。
- 4 个主检验之外的网格结果都是探索性的，没有做多重比较校正。

---

## 9. 常见问题

**Q：clone 下来之后要先跑实验才能看结果吗？**
不用。`results/` 里已经有完整结果，直接看。

**Q：为什么没有 `steps.csv`，只有 `steps.csv.gz`？**
原文件超过 100 MB，GitHub 不允许上传，所以只上传压缩版。pandas 和项目里的工具都能直接读 `.gz`。自己重跑实验会生成未压缩的 `steps.csv`（已在 `.gitignore` 里，不会被误传）。

**Q：第一次跑特别慢？**
第一次要计算所有房间的声学响应，存在 `data/rir_cache/`（不上传 GitHub）。之后会直接读缓存。

**Q：`verify_audio_results` 报 `Changed source`？**
说明这个结果文件夹是用**旧版本代码**生成的（工具会比对代码指纹）。`results/audio-full/`、`results/audio/`、`results/audio-smoke/` 都是旧代码的结果，所以会报这个错，属于正常现象。`results/audio-full-mixture/` 对应当前代码，可以通过检查。

**Q：只改了画图代码，想重新出图，但不想重跑实验？**
`python -m tools.render_results results/audio-full-mixture`

**Q：可以在 Habitat / SoundSpaces 上跑吗？**
不可以。原因见 proposal 附录 A：它的音频引擎只支持 Linux x64，而且仓库已经归档。

**Q：更多中文说明在哪？**
- [`docs/CODE_GUIDE_ZH.md`](docs/CODE_GUIDE_ZH.md)：代码说明
- [`docs/RESULTS_INTERPRETATION_ZH.md`](docs/RESULTS_INTERPRETATION_ZH.md)：结果怎么讲
- [`docs/SLIDES_OUTLINE.md`](docs/SLIDES_OUTLINE.md) / [`docs/REPORT_OUTLINE.md`](docs/REPORT_OUTLINE.md)：slides 和 report 提纲

---

## 引用的主要工具

- R. Scheibler et al. *Pyroomacoustics*, ICASSP 2018 — 房间声学仿真
- J. B. Allen, D. A. Berkley. *Image method for efficiently simulating small-room acoustics*, JASA 1979 — 镜像声源法
- J. Yamagishi et al. *CSTR VCTK Corpus* (v0.92), 2019 — 语音数据

完整参考文献见 proposal。

**作者：** Xiao Feng, Yang Ji — CIS 7000, University of Pennsylvania

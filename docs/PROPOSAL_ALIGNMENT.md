# 对照原 proposal：主线已经恢复为 audio

原文件：`proposal/7000_final_proposal.pdf`。这里按新版 proposal 的真实要求核对，不以旧方向/距离实验替代。

| Proposal 要求 | 当前实现与证据 |
|---|---|
| 12×12，0.5m 网格，0–3 内墙与门 | 非凸自由空间边界由同一格子地图生成；导航、视觉和声学使用同一几何 |
| 两格视野且墙遮挡 | `make_world`/`episode` 的 LOS 与可见范围 |
| 真实 VCTK/FSD50K clip | 使用研究作者仓库公开的四条 VCTK 命名语音样本；不是全数据集，也未宣称完整 0.92 来源 |
| 0.5s、6 麦克风、随机 clip offset | 16kHz、半径5cm圆阵列；每步独立编号的片段偏移，不同 agent 配对复用 |
| pyroomacoustics 非凸边界、反射/遮挡 | `Room.from_corners` + image source model，默认三阶，材料吸收0.3 |
| 无绕射或墙透射 | 明确不模拟；无可达反射声路时是无信号，不添加虚假直达声 |
| SRP-PHAT | 六通道波形→STFT→PHAT→1°方向扫描，300–3400Hz |
| 低能量不提供方向 | 阈值在噪声校准样本上设置，记录 missing/no estimate |
| 目标声与假声同时存在、假声约+6dB | 两条语音分别经过 RIR 后相加；假声在源端加6dB，不删除目标、不在接收端强行调整比例 |
| 先验证 LOS/blocked | `tools.validate_acoustics`；12个验证配置、105个位置读数、四方向检查、阻挡直达声检查 |
| 随机/固定假源 | random 每次攻击随机侧重新放置；coherent 初始放置后固定；记录实际偏角 |
| s={45,90,180},p={.25,.5,.75,1} | quick/full 完整网格；smoke 仅检查流程 |
| belief、λ、共用最短路 planner | `audio_search.episode`；所有普通策略共用规划规则 |
| wall-aware likelihood | 按实际校准音频的 LOS/blocked 误差拟合 RMS 宽度，遮挡组不比直达组更窄；有 pooled-width 消融 |
| calibration/tuning/test | 独立起点/目标种子，有墙几何互斥；无墙 canonical room 几何必然共享，已单独声明 |
| 缓存与复用 | 几何/阶数/库版本区分的磁盘 RIR 缓存；同场景实际音频观测复用 |
| ≥50 / aim100–200 | quick 每个主条件52次测试，full支持200；墙数子组分别13和50 |
| H1b tuning λ，不能 test 挑最好 | λ 是混合权重：似然 = λ·Gaussian + (1−λ)·均匀分布（λ=0 忽略音频，λ=1 即 fixed）。λ∈{0,.05,.1,.25,.5,.75,.9,1}，只在 tuning 选择，再固定到 test。旧版把 λ 当指数乘在 log 似然上，中间值几乎不改变贪心路线，tuned 实际退化成"开/关声音"；旧结果保留在 `results/audio-full/` |
| time k=4 / map / both | 时间用最近4次角残差；地图用校准宽度标准化的可行候选锥；没有观测时清空连续窗口 |
| perfect checker 按 fooled | 用方向更接近假源而不是真目标定义 fooled，不等同于攻击发生 |
| H2 检测、误报、延迟 | 同一 fixed 轨迹评价两种检测器；另记各防御的 on-policy 成绩；延迟保留右删失 |
| H3 墙数 | 从实际音频估计误差、无方向比例、搜索与误报统计；不是预设墙后高斯噪声 |
| H4 校准组随机误差 | 按墙数、LOS/blocked、距离分组从真实校准误差重采样，稀疏组回退并保留组池供检查；保留当前路径的能量缺失 |
| estimated/arriving/straight 对照 | 正常音频、能量占优源的最强可见镜像路径、同一占优源的直线方向 |
| 感知/推理分解，两种顺序 | `decomposition.csv`；每行四项严格相加等于 estimated 与 oracle 的总差 |
| bootstrap 按 floor plan | 按实际障碍图 hash 聚类；重复无墙几何不被假装成独立建筑 |
| 四项主对比、Holm | 测试开始前写 `analysis_plan.json`，生成单侧 cluster sign-flip p 和四项 Holm 校正；不是外部预注册 |
| H1a matched observed errors | 同地图、同s90/p.75，episode 平均被攻击误差差≤15°的近似匹配；输出保留配对。**不是完整分布匹配，不支持独立因果归因。** |
| H2 matched FAR | 两检查器在独立 tuning 诚实轨迹均取名义95%分位数；**test实际FAR不保证严格相同**，单独报告 |

## 不能夸大的地方

- 物理链条已实现，但仍是 2D 反射仿真，没有真实机器人或真实房间录音。
- 有限阶反射可能漏掉高阶路径；无可达声路不能被解释为现实中完全听不到。
- 验证得到的 blocked 误差与 proposal 中早期 pilot 数字不同，报告只引用新数据。
- 到达方向在多径、多源条件下并非天然唯一。项目明确采用“接收能量占优声源的最强可见镜像路径”。这是一个可计算的诊断定义。
- H1a 近似误差匹配和 H2 名义 FAR 是有限样本实现，不能说已完成严格因果隔离或精确 test-FAR 匹配。
- 四条语音样本足以检查实际音频处理链，但不足以代表全部说话人和环境音分布。

## 可选扩展的位置

proposal 附录 A 的可选视觉-语言模型小实验（给 VLM 俯视地图和声音方向，判断是否相信）没有做；proposal 写明它不属于主研究，最终报告第 8 节已说明。


之前的 range/合成方向研究已经降为历史/可选扩展，不影响 audio 主线。结果在 `results/synthetic/`，旧文档在 `archive/synthetic_docs/`。本轮没有靠添加 range 来替代 proposal。


## 补充匹配检查

`tools/analyze_matched_controls.py` 在主分析完成后另外输出：

- 相同实际FAR：对同一测试轨迹的time/map分数作经验ROC比较，在1%、5%、10%误报率上比较检测率。相同分数的边界用ROC插值；bootstrap每次重新估计阈值。它是测试集上的检测器评价，不是把测试阈值用于主搜索或参数调优。
- 误差分布匹配：同地图、s90/p.75，整组被攻击角误差的Wasserstein距离≤15°后再比较成本，比仅匹配均值更严格；仍为观测后的条件分析，不是因果保证。

这两个检查清楚标注为 supplementary，不事后改写主四项检验。

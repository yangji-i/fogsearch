# 12 页 slides（8–10 分钟）

这是内容提纲，不是已生成 PPTX。数字统一来自 `results/full`；如用 quick，整套标 n=50，不能混用。

| 页 | 标题与内容 | 图与讲述重点 |
|---|---|---|
| 1 | When Should a Search Agent Stop Trusting an Auxiliary Sensor? | 更多信息何时反而增加搜索成本？ |
| 2 | Search task | demo 初始截图；12×12、0–3 walls、两格 LOS、80 steps；地图已知目标未知 |
| 3 | Why not only audio? | 方向扇形 vs 距离环形；audio 是动机，研究核心是辅助观测信任；合成模型非真实硬件 |
| 4 | Agent loop | Observe→Check→Belief→Goal→Move；`log b += λ log likelihood`；统一 planner |
| 5 | Attack geometry and verification | random 每步换侧/位置；coherent 固定源；time 看自洽、map 看是否仍有未探索候选 |
| 6 | Evaluation | calibration→tuning→test；实际 n；paired Δ；bootstrap by layout；探索性网格 |
| 7 | Honest benefit | `01_honest_baselines.png`；从 FINDINGS 引用 honest Δ 与 CI；oracle 是到可见目标位置 |
| 8 | Trust regions | `02_trust_regions.png`；蓝正红负；行 s 列 p；* 为未调整 CI；不自动推断一致性的因果效应 |
| 9 | Defenses and memory | `03_defense_ablation.png`；拒绝新观测不等于删除旧污染；reset 的收益与误报代价 |
| 10 | Synthetic sensitivity | `04_wall_sensitivity.png`；control_comparisons；明确不是物理 H3/H4 |
| 11 | Live replay | 同 seed：honest/fixed→coherent/fixed→both/reset；逐步解释 belief 和 flag |
| 12 | Findings and limits | 三条实测结论、合成传感器/简单 planner/源替换/未完成物理验证等限制 |

## 演示讲稿主线

“机器人有一张地图，但不知道人在哪。视觉只能排除附近空位置，额外方向或距离读数让它优先探索某些地方。攻击让观测偏向假源。我们不只问读数错了多少，还问它最终多走了多少步。一致性检查可以拒绝无法解释的读数，但不能证明一个尚未访问、看似合理的假源不存在。我们通过独立测试地图比较固定信任、调参信任、检查器和历史信念重置。”

展示真实失败例子也有价值；不要为了漂亮故事伪造或修改轨迹。demo 为预先固定的前四个 test seeds。

## 教授问答

- 为什么 audio？不必限定 audio；方向和距离提供不同几何信息，本研究隔离信任机制。没有证明真实音频与 RF 等价。
- 训练了什么？没有神经网络；校准 likelihood、阈值和 trust，重点是受控行为研究。
- 为什么不永远忽略传感器？诚实时有价值；目标是保留收益和限制损失。
- 检查通过就是可信？不是，未探索假源可以完全自洽。
- Perfect 为什么不是最优？只知道 fooled，不知道最优探索动作，旧 belief 仍会影响路径。
- range random attack 为何可能较弱？假源尽量保持同距离，攻击几何对方向和距离破坏不相同。
- 是否完整实现 proposal？核心 synthetic trust study 已完成，物理内墙声学和确认性分析未完成，明确列入限制。

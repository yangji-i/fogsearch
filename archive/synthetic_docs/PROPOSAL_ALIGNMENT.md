# Revised proposal 对照

来源：`proposal/7000_final_proposal.pdf`，5 页。原 PDF 保持不变。

| 要求 | 本次完成状态 |
|---|---|
| 12×12、0–3 内墙/门、两格遮挡视野 | 完成平行隔墙房间族、连通性与 LOS |
| 6-mic / SRP-PHAT | 保留历史 shoebox 前端，审计现有表；新 benchmark 不调用波形 |
| 非凸内墙声学、LOS/blocked 声学验证 | **未完成** |
| VCTK/FSD50K、能量阈值、no estimate | **未完成**；历史输入是 speech-band noise |
| 第二 speaker 高 6dB、双源波形同时播放 | **未完成**；当前为观测源替换 |
| Random decoy 每步随机换边 | 完成离散假源；修正旧固定符号 naive |
| Coherent decoy 固定位置 | 完成；记录实际角度累计值 |
| s×p 网格 | 完成两传感器×两攻击×3 s×4 p |
| Calibration / tuning / test | 完成互不重叠的 seed 集 |
| Wall-aware likelihood | 完成合成条件宽度与 single-width 消融 |
| H1 honest / trust regions | 完成 synthetic 配对实验，不预设单调 |
| H1a matched observed error | **确认性匹配未完成**；保留 episode 误差用于后续 |
| H1b attack-informed λ | 完成 tuning 选择，test 评估，不保证优于 blind |
| H2 time / map / both | 完成、记录实际 FAR 与 fooled 指标 |
| H2 matched-test-FAR / 分层检验 | **正式检验未完成**；同 tuning 量级不等于 test FAR 相同 |
| Perfect checker flags fooled | 完成；旧版 flags attacked 的定义已区分 |
| Flag delay | 完成首次 fooled 后首次 flag；未检出标删失 |
| H3 walls | 完成合成敏感性；**物理声学未验证** |
| H4 shuffled acoustics | 完成有限序列置换的合成时间对照；**不是声学 H4** |
| True arriving / straight-line 分解及两种顺序 | **未完成**，没有虚构 arriving direction |
| ≥50，aim 100–200 per main setting | quick 50、full 200；墙数分组后更少 |
| Paired bootstrap by floor plan | 完成 2000 次，每地图一个 episode |
| 预指定检验与 Holm correction | **未完成确认性检验**；网格标探索性 |
| 可复现与展示 | 完成统一 CLI、manifest、CSV、图、离线回放 |

## 新增内容

1. 距离传感器：回答“为什么一定 audio”，比较两种观测几何。
2. Reset 防御：区分拒绝当前读数与清除历史错误证据。
3. 可检查的离线轨迹，真值可隐藏。
4. 机制测试与环境锁定，明确指标分母与成功边界。

## 推荐范围声明

> We retain the proposal's core closed-loop trust question, but the completed main study is a synthetic observation-level benchmark with directional and range cues. We implement held-out trust tuning, room visibility, attack and defense ablations, and paired evaluation. The existing shoebox audio front end is a historical prototype. Inner-wall waveform acoustics, simultaneous speech-source attacks, matched-error confirmatory testing, and the acoustic perception–reasoning decomposition remain outside the completed scope.

若课程严格要求原 proposal 所有条目，这次交付仍有明确缺项；不能通过改标题或增加 range 宣称全部满足。下一步应先在少量经过验证的内墙几何上实现双源波形→SRP-PHAT→导航，再扩大地图数量。

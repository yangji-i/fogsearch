# Report 写作框架（建议 6–8 页，课程格式优先）

这是内容框架，不是伪装成完成论文。数字必须来自同一个结果目录。原 proposal 的引用需逐条核实后使用，特别是未核实的 2026 年条目。

## Abstract

We study when an auxiliary sensor helps or harms closed-loop search under spoofing. A belief-based agent searches a partially observed grid with known walls and doors, combining local visual exclusion with directional or range observations. We compare fixed trust, attack-informed trust selected on separate tuning layouts, temporal and map consistency checks, and a belief-reset ablation. Evaluation uses paired held-out layouts, capped search cost, success rate, and bootstrap confidence intervals. Insert the measured honest benefit, harmful settings, and defense outcome here. The completed experiments use synthetic observation models; realistic inner-wall acoustics and simultaneous speech-source attacks are not validated by this study.

提交前将上面的 Insert 句替换成 FINDINGS 的真实结果。

## 1 Introduction

动机：辅助通道提供局部视觉之外的信息，但闭环行动可能不断积累错误证据。关注最终搜索成本，而非单帧准确率。

研究问题：诚实收益何时反转？独立调参和一致性检查有何作用？不同观测几何是否改变攻击效应？贡献限定为 benchmark、配对协议、基线/消融与轨迹证据，不写 SOTA 或普遍规律。

## 2 Relation to proposal / related work

引用 PROPOSAL_ALIGNMENT 的范围声明。audio-visual navigation、sensor spoofing、verification 是背景；SoundSpaces 等并非新 benchmark 的实际依赖。历史音频表单独列为 prototype appendix。

## 3 Environment and observations

已知布局、未知目标、起点距离、墙门采样、两格 LOS 和终止规则。方向使用 wrapped residual、距离使用 signed residual；给出噪声参数、calibration RMS、条件宽度与近似 likelihood。

明确无 SLAM、无语义视觉、无真实麦克风、无波形混合、无 energy dropout。距离保留 Gaussian 负值，是抽象测量，不是硬件距离输出。

## 4 Attacks and agents

解释 source substitution、random/coherent、名义 s/实际偏差、p/fooled 的区别。给 belief 更新公式和 goal score。列 blind/fixed/tuned/time/map/both/reset/perfect/oracle；说明诊断真值基线不可部署。

## 5 Protocol

从 manifest 引用样本数、seeds、Python/NumPy、source hash；从 settings 引用宽度/阈值；从 tuning 引用 λ 选择。2000 次地图配对 bootstrap、95% percentile CI。网格为探索性，未做预指定 Holm 确认性检验。

## 6 Results

### Honest benefit

图 1：`01_honest_baselines.png`。引用 capped T、success 和 paired Δ，不对两个均值区间做相减。

### Trust regions

图 2：`02_trust_regions.png`。分别报告负均值设置数和 CI 全负设置数。不称精确连续边界，不声称单调，不在 matched-error 未做时作一致性因果推断。

### Defense and trust

图 3：`03_defense_ablation.png`。从 comparisons 引 defense gain，从 summary 引 recall/precision/honest_fpr。Tuned 在 test 可能低于 blind，reset 也有误报成本。

### Synthetic controls

图 4：`04_wall_sensitivity.png`。引用 control_comparisons 的 related-order 和模型消融。称 synthetic sensitivity，不称 validated acoustics。负结果如实呈现。

### Case study

从 demo 固定 seed 选解释性轨迹，注明 qualitative illustration，不能替代总体统计。解释地图什么时候证伪假源，以及 flag 之前的 belief 是否已经污染。

## 7 Discussion / limitations

完整列 matched-error H1a、equal-test-FAR H2 分层检验、物理 H3/H4、arriving-direction 分解的缺项。讨论简单 planner、有限房间族、预设噪声、小 tuning 集和外部有效性。

## 8 Conclusion

按本次实测结果回答问题，保留不确定性。可用结尾：The benchmark makes the benefits, liabilities, and verification limits of auxiliary observations directly measurable and reproducible.

## Appendix

README 实际运行命令、manifest/settings、CSV、指标分母、成功边界和删失规则。旧表审计 `results/audio_table_audit.json` 单独附，不混入新结果。

## 提交前检查

- 图和数字来自同一 preset/source revision；所有结论能在 CSV 找到。
- * 不是 Holm-adjusted；attack scheduled 不是 fooled。
- `.npz` metadata 标 pra 不等于已重新验证其生成来源。
- 不把方向/range 称为两个真实硬件。
- 不把 proposal 预期结论当实际发现。

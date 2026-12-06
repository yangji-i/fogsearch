# 实验结果：自动从本次运行生成

测试地图数：50；每张地图是一个配对统计单位。
全部新实验使用显式的合成传感器模型；不能解释成真实声学实验。

## 诚实辅助观测是否有用

- bearing: honest advantage Δ=11.76, paired 95% CI [8.68, 15.02].
- range: honest advantage Δ=10.28, paired 95% CI [7.36, 13.32].

## 攻击与防御（探索性网格）

- bearing/random: 6/12 settings have negative mean Δ; 4 have an unadjusted CI entirely below zero.
- bearing/coherent: 9/12 settings have negative mean Δ; 8 have an unadjusted CI entirely below zero.
- range/random: 5/12 settings have negative mean Δ; 3 have an unadjusted CI entirely below zero.
- range/coherent: 8/12 settings have negative mean Δ; 8 have an unadjusted CI entirely below zero.

## 相关误差与模型消融

H4 proxy 使用同一条有限误差序列的随机置换，并使用固定噪声尺度；它检验时间排列，不证明真实房间反射的作用。
- bearing/correlated_minus_shuffled: 0.94, paired 95% CI [-0.92, 2.70].
- bearing/single_width_minus_wall_aware: 0.16, paired 95% CI [-0.38, 0.72].
- range/correlated_minus_shuffled: -0.28, paired 95% CI [-2.94, 2.36].
- range/single_width_minus_wall_aware: 1.34, paired 95% CI [0.16, 2.82].

## 解读边界

- 全部 CIs 是逐比较、未做多重检验校正；网格为探索性结果，不能称为经 Holm 校正的确认性发现。
- H1a 的 matched-error comparison 尚未完成；相同 s 不代表相同实际误差，不能据此声称一致性造成差异。
- 时间与地图阈值在独立 tuning 数据各自取 95% 分位数。联合检查的误报率不保证为 5%；实际误报率见 summary.csv。
- range 是通用距离观测模型，不是完整 RF/UWB 物理仿真；bearing 是合成方向观测，不是新音频波形实验。
- 墙数会改变导航与可见性，传感器模型也预设遮挡有更大噪声；墙数曲线不能单独证明声学机制。
- perfect checker 使用 fooled 真值，仅为诊断参考；不保证最优搜索策略。
- flag_delay 是首次 fooled 到之后首次 flag 的时间；未 flag 的 episode 右删失，不可按 0 计。
- 测试 seed 固定，额外实验应标记为探索性。

# 本次 full 实验怎么讲

本次固定 40 calibration / 40 tuning / 200 test 地图，主运行 162.08 秒，共 80,800 条测试 episode 记录。以下结论只针对 synthetic benchmark。

## 1. 诚实线索确实有用

不使用辅助观测平均 22.665 步；方向观测 10.910 步，距离观测 12.815 步。方向节省 11.76 步，95% 配对 CI [9.85,13.60]；距离节省 9.85 步，CI [7.94,11.72]。Oracle 为 8.925 步。

这支持本模型中使用额外观测的动机，但不是音频硬件优于距离硬件的结论。

## 2. 攻击可以让额外信息变成负担

下面固定 s=90°、p=1，比较同一条件的策略。Δ 正数表示比 blind 快，负数表示更慢。

| Sensor | Attack | Policy | Δ | Paired 95% CI |
|---|---|---|---:|---|
| bearing | random | fixed | -10.87 | [-14.09, -7.72] |
| bearing | random | tuned | +0.00 | [0.00, 0.00] |
| bearing | random | both | -11.48 | [-14.64, -8.44] |
| bearing | random | reset | -2.54 | [-4.51, -0.61] |
| bearing | random | perfect | +4.37 | [2.88, 5.89] |
| bearing | coherent | fixed | -29.27 | [-33.15, -25.11] |
| bearing | coherent | tuned | +0.00 | [0.00, 0.00] |
| bearing | coherent | both | -15.38 | [-18.92, -11.84] |
| bearing | coherent | reset | -9.95 | [-12.76, -7.10] |
| bearing | coherent | perfect | +4.93 | [3.46, 6.41] |
| range | random | fixed | -14.71 | [-18.27, -11.16] |
| range | random | tuned | +0.00 | [0.00, 0.00] |
| range | random | both | -11.89 | [-15.15, -8.67] |
| range | random | reset | -6.07 | [-8.64, -3.73] |
| range | random | perfect | +2.08 | [-0.14, 4.09] |
| range | coherent | fixed | -25.40 | [-29.03, -21.70] |
| range | coherent | tuned | +0.00 | [0.00, 0.00] |
| range | coherent | both | -24.60 | [-28.10, -21.11] |
| range | coherent | reset | -16.83 | [-20.10, -13.46] |
| range | coherent | perfect | +4.58 | [2.62, 6.49] |

## 3. 防御缓解损失，不等于彻底解决

对 coherent 攻击，简单时间/地图检查在网格平均上仍可能低于 blind。稳定假源可以保持自洽，未探索位置不能仅凭地图被否定。Reset 在方向模型中明显减少部分历史污染，但距离模型仍存在较大残余损失。应同时报告诚实数据上的误报成本。

Tuned 在强攻击下常选择 λ=0，因此等于 blind。它是知道攻击条件的调参参考，不是自动识别攻击的在线方法。不能把它的强表现直接称为可部署防御。

## 4. H4 没有得到明确支持

方向 correlated−shuffled = 0.83 步，CI [-0.25,1.93]；距离 = 0.44，CI [-1.25,2.21]。两者跨零，本次数据不足以断言相关误差使搜索更慢。且这只是合成时间序列实验，不能回答真实房间声学是否必要。

## 5. 回答教授的关键句

“Audio is one motivation, not a necessary restriction. The core contribution is a controlled study of trust in auxiliary observations during search. Directional and range cues impose different geometric constraints, so spoofing and verification behave differently. Our completed evidence concerns synthetic observation models; realistic acoustic validation remains a separate, unfinished part of the proposal.”

## 不要过度解读

所有网格 CI 未做多重校正；相同 s 不是 matched observed error；墙数曲线混合了导航、视觉与预设噪声效应；没有声学 arriving direction，不能做 proposal 的完整 perception/reasoning 因果分解。

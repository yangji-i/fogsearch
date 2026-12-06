# Audio 项目：本次实际实验结果

本次使用 4 个测试 episode 配置（每个主条件），pyroomacoustics 0.10.1，反射阶数 3。
每一步从真实语音波形、房间响应、六麦克风混合录音计算 SRP-PHAT 方向；不是人工设置角度误差。

## 诚实音频

- oracle: 平均 7.25 步，成功率 100.0%。
- blind: 平均 40.00 步，成功率 100.0%。
- fixed: 平均 10.50 步，成功率 100.0%。
- temporal: 平均 10.25 步，成功率 100.0%。
- map: 平均 11.00 步，成功率 100.0%。
- both: 平均 10.25 步，成功率 100.0%。
- 音频收益 Δ=29.50 步，按实际 floor-plan 分组 bootstrap 95% CI [20.75, 45.25]。

## 攻击网格

- random: 0/1 个设置的平均 Δ 为负；0 个设置的逐比较 CI 完全为负。
- coherent: 0/1 个设置的平均 Δ 为负；0 个设置的逐比较 CI 完全为负。

## 四项预先写明的对比（Holm 校正）

- H1a: n=2, effect=-20.0, CI=[-46.0, 6.0], p=None, Holm p=None。Same seed,s90,p.75; episode mean attacked error within 15deg. Descriptive post-exposure matching, not causal identification.
- H1b: n=4, effect=2.75, CI=[0.0, 7.5], p=None, Holm p=None。Grid-average paired fixed minus held-out tuned cost.
- H2i: n=3, effect=0.005482456140350885, CI=[-0.42105263157894735, 0.25], p=None, Holm p=None。Map minus time recall on shared fixed-policy fooled steps with already-seen decoy; nominal tuning FAR 5%, actual FAR also reported.
- H4: n=4, effect=0.5, CI=[-1.0, 2.0], p=None, Holm p=None。Actual honest audio minus calibration-group error resampling; preserves current-path energy missingness.

## 不应省略的限制

- 真实语音子集仅四条录音，取不同片段，不是完整语音数据集或未知说话人泛化实验。
- 是真实波形的房间仿真，不是实际房间录音或机器人硬件实验。
- 内墙确实参与反射与遮挡；有限阶镜像法没有绕射/透射，可能给出无声路，必须记录 no estimate。
- 无墙房间的几何无法在集合间互斥；其起点/目标独立。其余有墙几何互斥，CI 按实际几何聚类。
- H1a 按 episode 平均误差近似匹配，只是条件描述，不能识别一致性的独立因果效应。
- H2 使用 tuning 上的名义 5% FAR，测试实际 FAR 不会严格相同；见 detector_same_stream_fpr.csv。
- arriving 定义为接收能量占优声源的最强可见镜像路径，非任意混响场的唯一真方向。
- 网格星号为未多重校正的 CI；只有 hypothesis_tests.csv 中四项 p 值使用 Holm。
- 分解是按替换顺序的行为对比，不是唯一因果归因。

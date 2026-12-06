# Audio report 写作框架

## 1 Introduction

找人机器人在看不到目标时使用声音。反射和假声源可能让方向估计错误；错误信息进入belief后可能改变整条搜索路线。研究问题是音频什么时候帮助/拖累，以及地图能检查哪些错误。

## 2 Setup

写实际配置：12×12、0.5m、0–3内墙/门、两格LOS、80步。四条公开VCTK命名语音样本，半秒窗口、16kHz、6麦克风半径5cm、吸收0.3、默认三阶镜像法。引用 `data/audio/README.md` 与 manifest 的来源和hash。

明确这是人声波形的物理房间仿真，不是实地录音，也不是完整VCTK泛化。

## 3 Acoustic validation

引用 `results/audio_validation/validation.json`、`los_blocked.csv`、波形与扫描图。报告直达与遮挡的实际错误、无声路比例，不能搬用原proposal的pilot数字。说明无路径时零响应，低能量不产生估计。

## 4 Attacks and agent

目标始终播放；假源源端+6dB，同时传播后混合。random/coherent，名义s与实际偏角分开。音频方向进入belief，已观察空格清零，统一最短路goal-score。列blind/fixed/tuned/time/map/both/perfect/oracle。

## 5 Protocol

从 manifest 读本次样本数与所有参数。独立calibration/tuning/test；有墙几何互斥，无墙房间共享但起点目标不同。按真实floor-plan hash聚类bootstrap。四项对比定义在 test 输出之前写入analysis_plan；使用单侧cluster sign-flip及Holm。探索网格的星号不是Holm校正。

H1a使用同地图/同s90/p.75、平均被攻击误差差≤15°的近似匹配。明确这不是完整误差分布匹配；不能把条件差异说成一致性的纯因果效应。

H2用相同fixed-policy观测轨迹比较检测，阈值按tuning名义5%FAR设置，实际testFAR单独给出。Delay报告未检出删失，不把它们记成0。

## 6 Results

- 图1 `01_audio_baselines.png`：诚实音频收益、成功率。
- 图2 `02_audio_trust_regions.png`：哪些测试区域Δ转负。
- 图3 `03_audio_defense_walls.png`：防御与实际墙体影响。
- 图4 `04_audio_decomposition.png`：两种替换顺序，分项可为负。
- `hypothesis_tests.csv`：四项效应、CI、原始p、Holm p；不支持假设时如实写。
- `matched_error_pairs.csv`：H1a保留多少配对、实际匹配误差。
- `detector_same_stream_fpr.csv` / `detection_and_delay.csv`：H2实际误报、检测与删失。
- `wall_summary.csv`：实际误差/no-estimate与墙数。

## 7 Perception vs reasoning

Estimated 是SRP输出；arriving 是接收能量占优源的最强可见镜像路径方向；straight 是同一占优源的直线方向。使用分别在tuning选好的λ。四项和严格等于总差，但不是唯一因果分解。

H4从校准的墙数/LOS/距离组中重采样实际误差，保留当前路径的能量缺失。稀疏组会回退，可能存在calibration/test分布差异。不能把任何差异只归因为相关性。

## 8 Limitations and conclusion

2D镜面反射、无绕射透射、有限反射阶数、四条语音、已知布局、简单planner、近似H1a匹配、testFAR不同、到达方向操作定义。给出本次真正支持的结论，不把proposal预期写成结果。

参考技术来源：
- pyroomacoustics official room API: https://pyroomacoustics.readthedocs.io/en/pypi-release/pyroomacoustics.room.html
- pyroomacoustics source: https://github.com/LCAV/pyroomacoustics
- VCTK official record: https://datashare.ed.ac.uk/items/30e7453c-9ea8-48b4-8e18-f96d0dc62928/full
- 本地样本直接来源: https://github.com/quickvc/QuickVC-VoiceConversion/tree/main/test_data

其他相关文献从proposal逐条核对，不随意添加未核实的引用。

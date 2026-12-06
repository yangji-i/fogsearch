# Audio 主项目：12 页展示（8–10 分钟）

只使用 `results/audio-full-mixture/` 的新数字和图。旧 synthetic 结果不用于证明音频结论。

| 页 | 标题与内容 | 配图/演示 |
|---|---|---|
| 1 | When Should a Search Agent Stop Trusting Audio? | 动机：声音在看不见目标时有用，但假声源可能误导 |
| 2 | 房间里的找人任务 | 12×12、0–3墙/门、两格LOS、80步预算，目标位置未知 |
| 3 | 这次确实使用 audio | 目标WAV+假WAV→两组RIR→六麦克风混合→SRP-PHAT→方向 |
| 4 | 声学验证 | `results/audio_validation/waveform_and_direction.png`；播放混合WAV；解释无遮挡/遮挡和no-estimate |
| 5 | 攻击如何工作 | random 每步换侧/位置；coherent 固定；+6dB源端；真声音始终存在 |
| 6 | 机器人和检查器 | belief更新、time四步、map未观察候选、λ；不是识别语音内容 |
| 7 | 公平比较 | calibration/tuning/test，实际地图聚类bootstrap，无墙共享几何例外 |
| 8 | Honest audio | `01_audio_baselines.png`，读本次FINDINGS的Δ与CI |
| 9 | Trust boundary | `02_audio_trust_regions.png`，正Δ帮助、负Δ拖累，只报告测试网格区域 |
| 10 | 防御和墙 | `03_audio_defense_walls.png`；检测收益、误报、无方向现象 |
| 11 | 感知 vs 推理 | `04_audio_decomposition.png`；从音频估计/到达路径/直线输入与λ逐个替换，两种顺序 |
| 12 | 结果、限制和下一步 | 四项Holm结果；语音子集、有限阶2D声学、近似匹配、不是真实机器人 |

可把回放放在第6页：同一个seed，honest/fixed→coherent/fixed→coherent/both。回放中的试听是独立验证场景，不是当前每一步的同步录音。

## “为什么一定是 audio”怎么回答

声音能在目标不可见时提供线索，但墙的反射与竞争声源会改变麦克风估计的方向。我们研究这种音频感知错误怎样影响后续行动，以及视觉地图能否帮助检查声音。真正的音频处理链让“感知出了问题”与“相信错误信息出了问题”可以分开比较。

不要回答成“我们改做 range 了”。Range 不再是这次主项目。

## 可以直接使用的英文方法句

We render target speech and a competing speech source separately through the same non-convex room geometry, sum their six-channel microphone signals, and estimate azimuth with SRP-PHAT. Search decisions use this estimated direction, not a manually corrupted bearing. We compare fixed trust, independently tuned trust, and temporal and map consistency checks.

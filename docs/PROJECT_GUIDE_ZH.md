# 主项目已恢复到 proposal 的音频路线

先读 CODE_GUIDE_ZH.md，那里逐个解释每个文件和函数。

研究问题：诚实音频是否节约搜索步数；竞争声源何时让音频变成负担；时间和地图检查能否缓解；墙造成的实际音频错误与信任决策各自贡献多少搜索代价。

实现路线：SpeechBank 真实语音→非凸房间镜像声源RIR→目标与假源分别卷积→六麦克风混合→SRP-PHAT→能量门限→belief搜索→时间/地图检查→配对统计。

主运行 `python run.py --preset quick --out results/my-audio --workers 4`；它不会执行之前的range实验。

## 今天先做什么

1. 打开 results/audio_validation/listen_mixture.wav，确认能听到实际录音。
2. 读 results/audio-full-mixture/FINDINGS.md，确认新音频结果，而不是旧synthetic数字。
3. 打开 results/audio-full-mixture/demo.html，对同一地图比较fixed和both。
4. 用 results/audio-full-mixture/ 下四张PNG图做slides。
5. 按 PROPOSAL_ALIGNMENT 写实现与限制，按 REPORT_OUTLINE 写报告。

## 如何回答教授

Audio不是一个随便换掉的名字。声音可能在视野外提供信息；反射与竞争说话声改变了估计方向；这个错误进入行动后会累积。我们实际模拟音频并做感知/推理替换对照，研究地图能否验证声音。这才是本项目选择audio的理由。

## 不要混用

旧非音频结果在 results/synthetic/，旧文档在 archive/synthetic_docs/。主报告不使用那些步数、图、p值证明audio假设。原proposal中的pilot数字也不是本轮结果。

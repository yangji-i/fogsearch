# 实验中实际使用的语音样本

四条 WAV 来自 QuickVC 研究作者公开仓库的 `test_data/`：

- p225_001.wav
- p226_005.wav
- p229_003.wav
- p252_003.wav

直接来源：https://github.com/quickvc/QuickVC-VoiceConversion/tree/main/test_data

下载 URL 为 `https://raw.githubusercontent.com/quickvc/QuickVC-VoiceConversion/main/test_data/<文件名>`。
这些是仓库提供的 VCTK 命名语音样本。仅使用这个小子集，并未下载完整 VCTK 0.92；不能声称完成了全语料或 speaker-held-out 实验。每次运行的 manifest 保存本地文件 SHA256、长度，保证实际输入可核对。

VCTK 原始数据集与许可信息：
https://datashare.ed.ac.uk/items/30e7453c-9ea8-48b4-8e18-f96d0dc62928/full

QuickVC 作者代码说明：https://github.com/quickvc/QuickVC-VoiceConversion

程序把整条语音统一 RMS，重采样为 16kHz，按独立随机偏移取 0.5 秒窗口。目标与攻击者使用不同文件；攻击者源幅度增加 6dB，再分别通过各自的房间响应，在六麦克风位置相加。没有对接收到的假声重新归一化，因此距离与遮挡仍会改变它的强弱。

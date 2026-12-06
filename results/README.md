# 结果目录

- **audio-full-mixture/**：★ 当前主结果（λ 为混合权重），200 张测试地图/条件。汇报只用这个。
- audio-full/：旧版 λ（指数权重）的同规模结果，仅作对照；λ=1 的方法两版完全相同。
- audio/：52 张测试地图/条件的旧版快速结果，与 full 有部分样本重叠。
- audio-smoke/：小规模流程检查，不用于结论。
- audio_validation/：声学验证、目标/假声/混合六通道 WAV、方向扫描图。
- synthetic/：早期非音频实验，历史保留，不作为当前证据。
- audio_table_audit.json：旧 shoebox 音频表审计。

`steps.csv` 超过 GitHub 的 100 MB 限制，仓库里只有 `steps.csv.gz`；pandas 和 tools/ 都能直接读。
每个文件的含义见根目录 README 第 5 节。

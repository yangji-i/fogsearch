# 历史材料：第一次看项目可以跳过

## legacy/

原始项目的脚本、旧结果、旧音频表和旧文档放在同一目录。保持它们原来的相互位置，避免旧脚本找不到数据。

如果确实要复现旧实验，先在根目录激活 `.venv-project`，再 `cd archive/legacy`，按这个目录中的旧说明运行。旧文档记录的是历史设计，不是现在主项目的使用指南。新主项目从根目录 `python run.py` 启动。

`RUN_AUDIO.md` 中引用的新 README、audit 工具位于项目根目录；审计命令必须回到根目录运行 `python -m tools.audit_audio`。

## source_before_reorganization/

这里保存整理前的 benchmark.py、reporting.py、fogsearch.py 原样副本。已有 results/full 和 results/quick 的 manifest 中记录了旧 benchmark.py 的文件指纹；可以与这个副本核对。

本次整理只移动代码、调整导入、提取原样最短路函数，并增加统一入口。旧结果未改写成新运行，也没有修改其历史指纹。新生成的结果会记录 fogsearch/benchmark.py 的新指纹。

不要把这里当成第三个版本继续开发；继续修改时只改根目录下的 fogsearch/。

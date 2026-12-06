"""主入口：严格使用音频波形，运行 proposal 的搜索实验。"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('VECLIB_MAXIMUM_THREADS','1')
from fogsearch.audio_experiment import main

if __name__=='__main__':
    main()

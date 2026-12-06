"""检查音频结果是否完整、可追溯；不修改实验结果。"""
import argparse,csv,json,hashlib
from pathlib import Path
import soundfile as sf


def verify(folder):
    out=Path(folder);m=json.loads((out/'manifest.json').read_text())
    assert m['engine']=='pyroomacoustics'
    for path,sha in m['code_sha256'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==sha, f'Changed source: {path}'
    for a in m['audio']:
        assert hashlib.sha256(Path(a['file']).read_bytes()).hexdigest()==a['sha256']
    for first,second in [('calibration','tuning'),('calibration','test'),('tuning','test')]:
        x=m['splits'][first];y=m['splits'][second]
        assert not ({p['seed'] for p in x}&{p['seed'] for p in y})
        assert not ({p['plan_id'] for p in x if p['walls']}&{p['plan_id'] for p in y if p['walls']})
    rows=list(csv.DictReader((out/'episodes.csv').open()))
    expected=m['n_test']*(6+6*len(m['conditions'])+2+12)
    assert len(rows)==expected,(len(rows),expected)
    keys=set()
    for r in rows:
        key=tuple(r[k] for k in ['seed','attack','s','p','policy','input_mode','wall_aware','control'])
        assert key not in keys,('Duplicate episode',key)
        keys.add(key)
        assert 0<=int(r['rounds'])<=80
        assert int(r['flagged_fooled'])<=int(r['fooled'])<=int(r['attacked'])<=int(r['heard'])
        if r['policy']=='perfect':assert r['flagged']==r['fooled']
    for r in csv.DictReader((out/'decomposition.csv').open()):
        assert sum(int(r[k]) for k in ['estimation','walls','trust','remaining'])==int(r['total'])
    traces=json.loads((out/'traces.json').read_text())
    for t in traces:
        assert len(t['frames'])==t['result']['rounds']+1
        for f,g in zip(t['frames'],t['frames'][1:]):
            assert sum(abs(x-y) for x,y in zip(f['pos'],g['pos']))==1
            assert not t['obstacles'][g['pos'][0]][g['pos'][1]]
            assert abs(sum(f['belief'])-1)<1e-6
    wav,sr=sf.read('results/audio_validation/mixed_mics.wav')
    assert sr==16000 and wav.shape==(8000,6)
    print(f'PASS: {len(rows)} episodes; {m["n_test"]} test configurations per condition; {len(traces)} traces; source/audio hashes; splits; detector counts; decomposition; actual 6-channel WAV.')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('folder',nargs='?',default='results/audio');args=ap.parse_args();verify(args.folder)

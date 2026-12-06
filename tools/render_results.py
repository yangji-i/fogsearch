"""Regenerate figures/viewer without rerunning experiments."""
import argparse
import csv
import json
from pathlib import Path
from fogsearch.reporting import build_report


def convert(value):
    if value == '':
        return None
    if value in ['True', 'False']:
        return value == 'True'
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('directory', nargs='?', default='results/audio')
    args = ap.parse_args()
    out = Path(args.directory)
    def read(name):
        path = out/name
        if not path.exists() and (out/(name+'.gz')).exists():
            import gzip
            f = gzip.open(str(path)+'.gz', 'rt')
        else:
            f = open(path)
        with f:
            return [{k: convert(v) for k, v in r.items()} for r in csv.DictReader(f)]
    manifest=json.loads((out/'manifest.json').read_text())
    if manifest.get('engine')=='pyroomacoustics':
        from fogsearch.audio_reporting import report
        report(out,read('episodes.csv'),read('steps.csv'),json.loads((out/'traces.json').read_text()),manifest)
    else:
        build_report(out, read('episodes.csv'), read('comparisons.csv'),
                     json.loads((out/'traces.json').read_text()), manifest)
    print(f'Rendered {out}')

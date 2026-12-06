"""Audit bundled historical DOA table without loading SciPy or changing it."""
import json
from pathlib import Path
import numpy as np


def main():
    table = Path('archive/legacy/doa_table.npz')
    z = np.load(table)
    est = z['est']
    rr, cc = np.divmod(np.arange(144), 12)
    truth = np.arctan2(rr[None, :]-rr[:, None], cc[None, :]-cc[:, None])
    errors = (est-truth[:, :, None]+np.pi) % (2*np.pi)-np.pi
    mask = np.maximum(np.abs(rr[:, None]-rr[None, :]), np.abs(cc[:, None]-cc[None, :])) >= 2
    e = np.rad2deg(np.abs(errors[mask]))
    info = dict(file=str(table), shape=list(est.shape), metadata={k:z[k].item() for k in z.files if k != 'est'},
                valid_fraction=float(np.isfinite(e).mean()), median_abs_degrees=float(np.nanmedian(e)),
                p90_abs_degrees=float(np.nanpercentile(e, 90)),
                over_30_degrees=float(np.mean(e > 30)),
                scope='Historical shoebox table. No inner-wall dependence, no two-source mixture, no speech clips. Metadata is not independently verified provenance.')
    Path('results').mkdir(exist_ok=True)
    Path('results/audio_table_audit.json').write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()

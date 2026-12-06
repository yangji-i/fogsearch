"""Reproducible sensor-trust benchmark. Synthetic sensors, not room acoustics.

Run: python benchmark.py --preset quick
All reported comparisons use held-out layouts; attack-informed trust is tuned separately.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import platform
import time
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import fogsearch as fs

N, LIMIT = 12, 80
TRUSTS = [0., .25, .5, 1.]
POLICIES = ['blind', 'fixed', 'tuned', 'temporal', 'map', 'both', 'reset', 'perfect']


def wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def line_clear(obstacles, a, b):
    """Conservative sampled LOS; touching a wall cell blocks sight."""
    a, b = np.asarray(a), np.asarray(b)
    count = max(2, int(np.max(np.abs(a-b))) * 8 + 1)
    points = np.rint(np.linspace(a, b, count)).astype(int)
    return not obstacles[points[:, 0], points[:, 1]].any()


@dataclass
class World:
    seed: int
    walls: int
    obstacles: np.ndarray
    cells: np.ndarray
    start: int
    target: int
    distance: np.ndarray
    bearing: np.ndarray
    euclidean: np.ndarray
    los: np.ndarray
    visible: np.ndarray


def make_world(seed, walls):
    rng = np.random.default_rng(seed)
    for _ in range(1000):
        ob = np.zeros((N, N), bool)
        # Parallel room partitions with two-cell doors; randomized orientation/positions.
        vertical = bool(rng.integers(2))
        for x in sorted(rng.choice(np.arange(2, N-2), walls, replace=False)):
            door = int(rng.integers(1, N-2))
            if vertical:
                ob[:, x] = True
                ob[door:door+2, x] = False
            else:
                ob[x, :] = True
                ob[x, door:door+2] = False
        cells = np.argwhere(~ob)
        ds = np.stack([fs.bfs(ob, tuple(c))[~ob] for c in cells])
        if not np.isfinite(ds).all():
            continue
        start = int(rng.integers(len(cells)))
        far = np.flatnonzero(ds[start] >= 8)
        if not len(far):
            continue
        target = int(rng.choice(far))
        delta = cells[None, :, :] - cells[:, None, :]
        euclidean = np.linalg.norm(delta, axis=2)
        bearing = np.arctan2(delta[:, :, 0], delta[:, :, 1])
        los = np.eye(len(cells), dtype=bool)
        for i in range(len(cells)):
            for j in range(i+1, len(cells)):
                los[i, j] = los[j, i] = line_clear(ob, cells[i], cells[j])
        visible = los & (np.max(np.abs(delta), axis=2) <= 2)
        return World(seed, walls, ob, cells, start, target, ds, bearing, euclidean, los, visible)
    raise RuntimeError('Unable to sample connected world')


def sensor_sigma(sensor, blocked, profile='iid'):
    # Explicit generative assumptions, not measured acoustic effects.
    if sensor == 'bearing':
        return np.deg2rad(np.where(blocked, 55., 20.) if profile != 'correlated' else 35.)
    return np.asarray(1.75) if profile == 'correlated' else np.where(blocked, 2.5, 1.)


def calibration(worlds, sensor):
    groups = {False: [], True: []}
    for w in worlds:
        rng = np.random.default_rng([101, w.seed])
        for blocked in groups:
            pairs = np.argwhere((~w.los if blocked else w.los) & (w.euclidean > 0))
            if len(pairs):
                e = rng.normal(0, sensor_sigma(sensor, blocked), 500)
                groups[blocked].extend(wrap(e) if sensor == 'bearing' else e)
    # No blocked calibration samples => use pooled width, explicitly recorded.
    pooled = np.concatenate([np.asarray(x) for x in groups.values() if len(x)])
    return {str(k): float(np.sqrt(np.mean(np.square(v if len(v) else pooled))))
            for k, v in groups.items()}


def decoy_cell(w, pos, strength, sign):
    want = w.bearing[pos, w.target] + sign * np.deg2rad(strength)
    cost = np.abs(wrap(w.bearing[pos] - want))
    cost += .3 * np.abs(w.euclidean[pos] - w.euclidean[pos, w.target]) / max(1., w.euclidean[pos, w.target])
    cost[(w.euclidean[w.target] <= 2) | (w.euclidean[pos] == 0)] = np.inf
    return int(np.argmin(cost))


def simulate(w, sensor, attack='honest', strength=90, probability=.75,
             policy='fixed', trust=1., widths=None, thresholds=None,
             profile='iid', shuffle=False, wall_aware=True, trace=False):
    rng = np.random.default_rng([202, w.seed])
    coins, signs = rng.random(LIMIT), rng.choice([-1, 1], LIMIT)
    noise = rng.normal(size=LIMIT)
    if profile == 'correlated':
        for t in range(1, LIMIT):
            noise[t] = .85 * noise[t-1] + np.sqrt(1-.85**2) * noise[t]
    if shuffle:
        noise = np.random.default_rng([303, w.seed]).permutation(noise)
    fixed_decoy = decoy_cell(w, w.start, strength, signs[0])
    pos, logb = w.start, np.zeros(len(w.cells))
    seen = np.zeros(len(w.cells), bool)
    hist, frames, stats = [], [], []
    counts = dict(heard=0, attacked=0, fooled=0, flagged=0, flagged_fooled=0,
                  flagged_unfooled=0, honest_heard=0, honest_flagged=0,
                  blocked=0, abs_error_sum=0., actual_angle_sum=0.)
    first_fooled = first_flag = None
    attacked_errors = []
    widths = widths or {str(b): float(sensor_sigma(sensor, b)) for b in [False, True]}
    thresholds = thresholds or {'temporal': np.inf, 'map': np.inf}
    for t in range(LIMIT+1):
        seen |= w.visible[pos]
        found = bool(w.visible[pos, w.target])
        if found or t == LIMIT:
            if trace:
                frames.append(dict(t=t, pos=w.cells[pos].tolist(), seen=w.cells[seen].tolist(),
                                   found=found, terminal=True))
            result = dict(seed=w.seed, walls=w.walls, sensor=sensor, attack=attack,
                          strength=strength, probability=probability, policy=policy,
                          trust=trust, rounds=t, success=int(found), profile=profile,
                          shuffle=shuffle, wall_aware=wall_aware, **counts,
                          flag_delay=(first_flag-first_fooled if first_flag is not None else None),
                          delay_censored=int(first_fooled is not None and first_flag is None),
                          fooled_episode=int(first_fooled is not None),
                          mean_attacked_error=float(np.mean(attacked_errors)) if attacked_errors else None)
            return result, frames, stats
        attacked = attack != 'honest' and coins[t] < probability
        src = w.target
        if attacked:
            src = fixed_decoy if attack == 'coherent' else decoy_cell(w, pos, strength, signs[t])
        expected = w.bearing[pos] if sensor == 'bearing' else w.euclidean[pos]
        blocked = not w.los[pos, src]
        z = expected[src] + float(sensor_sigma(sensor, blocked, profile)) * noise[t]
        # Range is an abstract signed Gaussian distance reading; negative readings are
        # retained to avoid a clipping-induced likelihood mismatch.
        residual = wrap(z-expected) if sensor == 'bearing' else z-expected
        fooled = bool(attacked and abs(residual[src]) < abs(residual[w.target]))
        sig = np.where(w.los[pos], widths['False'], widths['True'])
        if not wall_aware:
            sig = np.full(len(sig), widths['False'])
        standardized = np.abs(residual) / np.maximum(sig, 1e-6)
        # Current/past robot cells cannot be the source of a directional observation.
        standardized[pos] = np.inf
        hist = (hist + [standardized.copy()])[-4:]
        ts = float(np.min(np.mean(hist, axis=0))) if len(hist) == 4 else 0.
        ms = float(standardized[~seen].min()) if (~seen).any() else np.inf
        stats.append((ts if len(hist) == 4 else None, ms))
        flag = ((policy == 'temporal' and ts > thresholds['temporal']) or
                (policy == 'map' and ms > thresholds['map']) or
                (policy in ['both', 'reset'] and (ts > thresholds['temporal'] or ms > thresholds['map'])) or
                (policy == 'perfect' and fooled))
        if fooled and first_fooled is None:
            first_fooled = t
        if flag and first_fooled is not None and first_flag is None:
            first_flag = t
        counts['heard'] += 1
        counts['attacked'] += int(attacked)
        counts['fooled'] += int(fooled)
        counts['flagged'] += int(flag)
        counts['flagged_fooled'] += int(flag and fooled)
        counts['flagged_unfooled'] += int(flag and not fooled)
        counts['honest_heard'] += int(not attacked)
        counts['honest_flagged'] += int(flag and not attacked)
        counts['blocked'] += int(blocked)
        counts['abs_error_sum'] += float(abs(residual[w.target]))
        angle = float(abs(wrap(w.bearing[pos, src]-w.bearing[pos, w.target])))
        counts['actual_angle_sum'] += angle if attacked else 0.
        if attacked:
            attacked_errors.append(float(abs(residual[w.target])))
        weight = 0. if policy in ['blind', 'oracle'] or flag else trust
        if flag and policy == 'reset':
            logb[:] = 0.  # explicit extra ablation: remove accumulated poisoned evidence
        if weight:
            logb += weight * (-.5 * (residual / sig)**2 - np.log(sig))
        belief = np.where(seen, -np.inf, logb)
        belief = np.exp(belief - belief.max())
        belief /= belief.sum()
        if policy == 'oracle':
            # True minimum distance to any state that can SEE the target.
            goals = np.flatnonzero(w.visible[:, w.target])
            goal = int(goals[np.argmin(w.distance[pos, goals])])
        else:
            goal = int(np.argmax(belief / (w.distance[pos] + 1)))
        if trace:
            frames.append(dict(t=t, pos=w.cells[pos].tolist(), seen=w.cells[seen].tolist(),
                               belief=belief.tolist(), z=float(z), flagged=bool(flag),
                               attacked=bool(attacked), fooled=fooled, source=w.cells[src].tolist(),
                               trust=weight, temporal=ts, map=ms, found=False, terminal=False))
        neighbors = np.flatnonzero(w.distance[pos] == 1)
        pos = int(neighbors[np.argmin(w.distance[neighbors, goal])])


def bootstrap(values):
    x = np.asarray(values, float)
    means = x[np.random.default_rng(404).integers(len(x), size=(2000, len(x)))].mean(axis=1)
    return [float(x.mean()), *np.quantile(means, [.025, .975]).tolist()]


def write_csv(path, rows):
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    keys = ['sensor', 'attack', 'strength', 'probability', 'policy', 'profile', 'shuffle', 'wall_aware']
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), []).append(row)
    out = []
    for group, data in groups.items():
        d = dict(zip(keys, group))
        m, lo, hi = bootstrap([x['rounds'] for x in data])
        d.update(n=len(data), mean_rounds=m, rounds_ci_lo=lo, rounds_ci_hi=hi,
                 success=np.mean([x['success'] for x in data]))
        for name, num, den in [('recall', 'flagged_fooled', 'fooled'),
                               ('precision', 'flagged_fooled', 'flagged'),
                               ('honest_fpr', 'honest_flagged', 'honest_heard'),
                               ('fooled_rate', 'fooled', 'attacked')]:
            denominator = sum(x[den] for x in data)
            d[name] = sum(x[num] for x in data)/denominator if denominator else None
        out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preset', choices=['smoke', 'quick', 'full'], default='quick')
    ap.add_argument('--out', default='results/quick')
    ap.add_argument('--n-test', type=int)
    args = ap.parse_args()
    nc, nt, ne = {'smoke': (4, 4, 8), 'quick': (12, 12, 50), 'full': (40, 40, 200)}[args.preset]
    ne = args.n_test or ne
    if ne < 2:
        ap.error('--n-test must be at least 2')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    sets = {}
    for name, offset, count in [('calibration', 10000, nc), ('tuning', 20000, nt), ('test', 30000, ne)]:
        sets[name] = [make_world(offset+i, i % 4) for i in range(count)]
        print(f'{name}: {count} unique layouts', flush=True)
    manifest = dict(preset=args.preset, synthetic=True, n_calibration=nc, n_tuning=nt, n_test=ne,
                    limit=LIMIT, splits={k: [w.seed for w in v] for k, v in sets.items()},
                    numpy=np.__version__, python=platform.python_version(),
                    source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    warning='No physical inner-wall acoustics or real speech; H3/H4 are synthetic sensitivity controls.')
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))
    strengths = [90] if args.preset == 'smoke' else [45, 90, 180]
    probabilities = [.5, 1.] if args.preset == 'smoke' else [.25, .5, .75, 1.]
    rows, comparisons, tuning_records, settings, demos = [], [], [], {}, []
    for sensor in ['bearing', 'range']:
        widths = calibration(sets['calibration'], sensor)
        collected = [s for w in sets['tuning'] for s in simulate(w, sensor, widths=widths)[2]]
        thresholds = {'temporal': float(np.quantile([s[0] for s in collected if s[0] is not None], .95)),
                      'map': float(np.quantile([s[1] for s in collected], .95))}
        settings[sensor] = dict(widths=widths, thresholds=thresholds)
        print(f'{sensor}: widths={widths}, thresholds={thresholds}', flush=True)
        common = dict(sensor=sensor, widths=widths, thresholds=thresholds)
        blind = {}
        for w in sets['test']:
            for policy in ['blind', 'oracle', 'fixed', 'temporal', 'map', 'both', 'reset']:
                r = simulate(w, policy=policy, **common)[0]
                rows.append(r)
                if policy == 'blind':
                    blind[w.seed] = r['rounds']
        for attack in ['random', 'coherent']:
            for strength in strengths:
                for probability in probabilities:
                    condition = dict(attack=attack, strength=strength, probability=probability)
                    means = [np.mean([simulate(w, trust=tr, **common, **condition)[0]['rounds']
                                      for w in sets['tuning']]) for tr in TRUSTS]
                    trust = TRUSTS[int(np.argmin(means))]
                    tuning_records.append(dict(sensor=sensor, **condition, selected_trust=trust,
                                                **{f'trust_{tr:g}': v for tr, v in zip(TRUSTS, means)}))
                    condition_rows = []
                    for w in sets['test']:
                        for policy in POLICIES:
                            r = simulate(w, policy=policy, trust=trust if policy == 'tuned' else 1.,
                                         **common, **condition)[0]
                            rows.append(r)
                            condition_rows.append(r)
                    for policy in POLICIES:
                        selected = [r for r in condition_rows if r['policy'] == policy]
                        delta = bootstrap([blind[r['seed']]-r['rounds'] for r in selected])
                        fixed = {r['seed']: r['rounds'] for r in condition_rows if r['policy'] == 'fixed'}
                        gain = bootstrap([fixed[r['seed']]-r['rounds'] for r in selected])
                        comparisons.append(dict(sensor=sensor, **condition, policy=policy,
                                                delta=delta[0], delta_lo=delta[1], delta_hi=delta[2],
                                                gain=gain[0], gain_lo=gain[1], gain_hi=gain[2]))
                    print(f'{sensor} {attack} s={strength} p={probability}: tuned lambda={trust}', flush=True)
        # H4: SAME finite standardized error sequence, shuffled order; homogeneous
        # width removes path-dependent LOS confounding. Synthetic temporal control.
        for w in sets['test']:
            for shuffled in [False, True]:
                rows.append(simulate(w, profile='correlated', shuffle=shuffled, **common)[0])
            rows.append(simulate(w, wall_aware=False, **common)[0])
        # Preselected first four test layouts; no cherry-picking a successful defense.
        for w in sets['test'][:4]:
            for attack in ['honest', 'random', 'coherent']:
                for policy in ['blind', 'fixed', 'both', 'reset']:
                    result, frames, _ = simulate(w, attack=attack, strength=90, probability=.75,
                                                 policy=policy, trace=True, **common)
                    demos.append(dict(sensor=sensor, attack=attack, policy=policy, seed=w.seed,
                                      walls=w.walls, cells=w.cells.tolist(), obstacles=w.obstacles.astype(int).tolist(),
                                      target=w.cells[w.target].tolist(), result=result, frames=frames))
    write_csv(out/'episodes.csv', rows)
    write_csv(out/'summary.csv', summarize(rows))
    write_csv(out/'comparisons.csv', comparisons)
    write_csv(out/'tuning.csv', tuning_records)
    (out/'settings.json').write_text(json.dumps(settings, indent=2))
    (out/'traces.json').write_text(json.dumps(demos, separators=(',', ':')))
    from reporting import build_report
    build_report(out, rows, comparisons, demos, manifest)
    manifest['runtime_seconds'] = round(time.time()-t0, 2)
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(f'Done in {time.time()-t0:.1f}s. Open {out}/demo.html and {out}/FINDINGS.md', flush=True)


if __name__ == '__main__':
    main()

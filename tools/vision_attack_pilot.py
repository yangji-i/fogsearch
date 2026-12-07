"""Exploratory pilot: visual attacks and joint (vision + audio) attacks.

The main study only attacks hearing. This pilot also lets the attacker fool the robot's eyes.
It reuses the main study's calibration, detector thresholds and test layouts
(results/audio-full-mixture), and leaves fogsearch/ and the main results unchanged.

Attacks (strength x in {0.25, 0.5, 0.75, 1}):
  audio      random decoy at 180 deg on each step with probability x (main-study attack, sanity check)
  camouflage when the person is in view, the robot misses them with probability x and marks the cell empty
  fake_empty on each step, with probability x, a 3x3 patch of unseen cells is falsely marked "seen, empty"
  map_fool   joint: on each attacked step (probability x) the cells in a 15 deg cone toward the person
             are falsely marked "seen, empty", and a random decoy at 180 deg plays; this makes the map
             check reject the true direction
  lure_hide  joint: random decoy at 180 deg with probability x, plus camouflage with probability x

If a vision attack leaves no unseen cell, the robot forgets its map and starts searching again.

Run from the repository root:  python -m tools.vision_attack_pilot --workers 4
"""
from pathlib import Path
import argparse, hashlib, json, time
from multiprocessing import get_context
import numpy as np
from fogsearch.benchmark import make_world, write_csv, wrap
from fogsearch.acoustics import AudioScene, SpeechBank
from fogsearch.audio_search import choose_decoy, audio_loglik, LIMIT

MAIN = Path('results/audio-full-mixture')
ATTACKS = ['audio', 'camouflage', 'fake_empty', 'map_fool', 'lure_hide']
STRENGTHS = [.25, .5, .75, 1.]
POLICIES = ['blind', 'fixed', 'temporal', 'map', 'both', 'perfect']
CONE = np.deg2rad(15)


def episode(scene, cal, thresholds, attack='honest', x=0., policy='fixed'):
    """Same agent as fogsearch.audio_search.episode (fixed trust, estimated input, wall-aware
    widths), plus optional attacks on vision."""
    w = scene.world
    rng = np.random.default_rng([w.seed, 2026])
    coins = rng.random(LIMIT); sides = rng.choice([-1, 1], LIMIT)
    vrng = np.random.default_rng([w.seed, 7007])          # vision-attack randomness, separate stream
    vcoins = vrng.random(LIMIT + 1); camo = vrng.random(LIMIT + 1)
    audio_on = attack in ['audio', 'map_fool', 'lure_hide']
    camo_on = attack in ['camouflage', 'lure_hide']
    pos = w.start; seen = np.zeros(len(w.cells), bool); logb = np.zeros(len(w.cells)); history = []
    c = dict(heard=0, honest_heard=0, honest_flagged=0, attacked=0, fooled=0, flagged_fooled=0,
             missed_target=0, poisoned=0, resets=0)
    widths = cal['widths']
    for t in range(LIMIT + 1):
        seen |= w.visible[pos]
        in_view = bool(w.visible[pos, w.target])
        found = in_view and not (camo_on and camo[t] < x)
        if in_view and not found:
            c['missed_target'] += 1                         # target cell stays marked "seen, empty"
        if found or t == LIMIT:
            return dict(seed=w.seed, walls=w.walls, attack=attack, x=x, policy=policy, rounds=t,
                        success=int(found), **c)
        att = bool(audio_on and coins[t] < x)
        fake = choose_decoy(w, pos, 180, sides[t])
        # vision attacks on the map
        if attack == 'fake_empty' and vcoins[t] < x:
            unseen = np.flatnonzero(~seen)
            if len(unseen):
                centre = w.cells[vrng.choice(unseen)]
                patch = np.max(np.abs(w.cells - centre), axis=1) <= 1
                c['poisoned'] += int((patch & ~seen).sum()); seen |= patch
        if attack == 'map_fool' and att:
            cone = (np.abs(wrap(w.bearing[pos] - w.bearing[pos, w.target])) <= CONE) & (w.euclidean[pos] > 2.5)
            cone[w.target] = True
            c['poisoned'] += int((cone & ~seen).sum()); seen |= cone
        if seen.all():                                       # nothing left to search: forget and restart
            seen = w.visible[pos].copy(); logb[:] = 0; history = []; c['resets'] += 1
        obs = None if policy == 'blind' else scene.observe(pos, fake if att else None, t)
        measured = obs is not None and obs['rms'] > cal['energy_threshold'] and np.isfinite(obs['estimated'])
        if measured:
            z = obs['estimated']
            error = float(abs(wrap(z - w.bearing[pos, w.target])))
            fooled = bool(att and abs(wrap(z - w.bearing[pos, fake])) < error)
            history = (history + [(pos, z)])[-4:]
            ts = 0.
            if len(history) == 4:
                costs = np.stack([np.abs(wrap(zz - w.bearing[pp])) for pp, zz in history])
                for pp, _ in history: costs[:, pp] = np.inf
                ts = float(np.min(costs.mean(axis=0)))
            residual = wrap(z - w.bearing[pos])
            sig = np.where(w.los[pos], widths['0'], widths['1'])
            ms = float(np.min(np.abs(residual[~seen]) / sig[~seen]))
            timeflag = len(history) == 4 and ts > thresholds['temporal']
            mapflag = ms > thresholds['map']
            flag = bool((policy == 'temporal' and timeflag) or (policy == 'map' and mapflag) or
                        (policy == 'both' and (timeflag or mapflag)) or (policy == 'perfect' and fooled))
            c['heard'] += 1; c['attacked'] += int(att); c['fooled'] += int(fooled)
            c['flagged_fooled'] += int(flag and fooled)
            c['honest_heard'] += int(not att); c['honest_flagged'] += int(flag and not att)
            if not flag:
                logb += audio_loglik(residual, sig, 1.)
        else:
            history = []
        lb = np.where(seen, -np.inf, logb)
        belief = np.exp(lb - lb.max()); belief /= belief.sum()
        goal = int(np.argmax(belief / (w.distance[pos] + 1)))
        neighbors = np.flatnonzero(w.distance[pos] == 1)
        pos = int(neighbors[np.argmin(w.distance[neighbors, goal])])


def job(args):
    plan, cal, thresholds = args
    w = make_world(plan['seed'], plan['walls']); scene = AudioScene(w, SpeechBank(), order=3)
    rows = [episode(scene, cal, thresholds, policy=p) for p in POLICIES]
    for a in ATTACKS:
        for x in STRENGTHS:
            for p in POLICIES:
                rows.append(episode(scene, cal, thresholds, attack=a, x=x, policy=p))
    for r in rows: r['plan_id'] = plan['plan_id']
    scene.clear(); return rows


def cluster_ci(values, groups, n=2000):
    values = np.asarray(values, float); groups = np.asarray(groups); u = np.unique(groups)
    sums = np.array([values[groups == g].sum() for g in u]); cnt = np.array([(groups == g).sum() for g in u])
    ix = np.random.default_rng(104).integers(len(u), size=(n, len(u)))
    means = sums[ix].sum(1) / cnt[ix].sum(1)
    return float(values.mean()), *np.quantile(means, [.025, .975]).tolist()


def summarize(rows):
    import pandas as pd
    d = pd.DataFrame(rows)
    key = ['attack', 'x']
    blind = d[d.policy == 'blind'].set_index(key + ['seed'])['rounds']
    out = []
    for (a, x, p), g in d.groupby(['attack', 'x', 'policy']):
        g = g.set_index(key + ['seed'])
        delta = blind.loc[g.index] - g['rounds']
        m, lo, hi = cluster_ci(delta.values, g['plan_id'].values)
        hh = g['honest_heard'].sum()
        out.append(dict(attack=a, x=x, policy=p, steps=g['rounds'].mean(), success=g['success'].mean(),
                        delta=m, delta_lo=lo, delta_hi=hi,
                        honest_flag_rate=g['honest_flagged'].sum() / hh if hh else None,
                        fooled_caught=g['flagged_fooled'].sum() / g['fooled'].sum() if g['fooled'].sum() else None,
                        resets=g['resets'].mean(), n=len(g)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', default='results/vision-attack-pilot')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--n', type=int, default=200, help='number of test layouts (from the main study)')
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    m = json.loads((MAIN / 'manifest.json').read_text())
    cal = json.loads((MAIN / 'calibration.json').read_text())
    thresholds = json.loads((MAIN / 'settings.json').read_text())['thresholds']
    plans = m['splits']['test'][:args.n]
    start = time.time(); rows = []
    with get_context('spawn').Pool(args.workers) as pool:
        for i, rr in enumerate(pool.imap(job, [(p, cal, thresholds) for p in plans])):
            rows += rr; print(f'layout {i + 1}/{len(plans)}', flush=True)
    write_csv(out / 'episodes.csv', rows)
    write_csv(out / 'summary.csv', summarize(rows))
    src = [Path(__file__)] + sorted(Path('fogsearch').glob('*.py'))
    (out / 'manifest.json').write_text(json.dumps(dict(
        status='exploratory pilot; not part of the pre-specified hypothesis family',
        reuses=str(MAIN), n_test=len(plans), attacks=ATTACKS, strengths=STRENGTHS, policies=POLICIES,
        decoy_offset_deg=180, cone_deg=15, runtime_seconds=time.time() - start,
        code_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in src}), indent=2))
    print(f'done: {len(rows)} episodes in {time.time() - start:.0f}s', flush=True)


if __name__ == '__main__':
    main()

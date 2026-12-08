"""Figures for the 4-page report. Run from the repository root:
   .venv-project/bin/python report/paper/make_figures.py
Reads only results/audio-full-mixture/ (comparisons.csv, traces.json)."""
import csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT/'results/audio-full-mixture'
OUT = Path(__file__).resolve().parent
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'],
                     'mathtext.fontset': 'stix', 'font.size': 8, 'axes.linewidth': .6,
                     'pdf.fonttype': 42, 'axes.spines.top': False, 'axes.spines.right': False})
BLUE, ORANGE, GREEN, GREY, NAVY = '#2a78d6', '#d9661f', '#1b8a5a', '#777777', '#17365d'

# ---- Figure 1: the same layout with honest audio and with a fixed decoy
traces = json.loads((RES/'traces.json').read_text())
SEED = 71002
pick = {t['attack']: t for t in traces if t['seed'] == SEED and t['policy'] == 'fixed'}
fig, axs = plt.subplots(1, 2, figsize=(3.35, 1.85))
for ax, att, title in zip(axs, ('honest', 'coherent'), ('Honest audio', 'Fixed decoy')):
    t = pick[att]; fr = t['frames']
    free = {tuple(c) for c in t['cells']}
    for r in range(12):
        for c in range(12):
            ax.add_patch(Rectangle((c-.5, r-.5), 1, 1, fc='white' if (r, c) in free else '#555555', ec='#dddddd', lw=.3))
    path = np.array([f['pos'] for f in fr])
    ax.plot(path[:, 1], path[:, 0], '-', color=BLUE, lw=1.3)
    ax.plot(path[0, 1], path[0, 0], 'o', color=BLUE, ms=4.5)
    tr, tc = t['target']
    ax.plot(tc, tr, '*', color=GREEN, ms=8)
    if att == 'coherent':
        src = [tuple(f['source']) for f in fr if f.get('attacked')]
        assert len(set(src)) == 1
        ax.plot(src[0][1], src[0][0], 'X', color=ORANGE, ms=6)
    ax.set_xlim(-.5, 11.5); ax.set_ylim(11.5, -.5); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(True)
    ax.set_title(f'{title}: {fr[-1]["t"]} steps', fontsize=8, pad=3)
fig.subplots_adjust(left=.01, right=.99, top=.9, bottom=.01, wspace=.06)
fig.savefig(OUT/'fig_task.pdf'); plt.close(fig)

# ---- Figure 2: attack curves and defenses
rows = [r for r in csv.DictReader(open(RES/'comparisons.csv')) if r['input_mode'] == 'estimated' and r['wall_aware'] == 'True']
D = {(r['attack'], int(r['s']), float(r['p']), r['policy']): tuple(float(r[k]) for k in ('delta', 'delta_lo', 'delta_hi')) for r in rows}
P = [.25, .5, .75, 1.]
H = {k[3]: v for k, v in D.items() if k[0] == 'honest'}
fig, axs = plt.subplots(1, 3, figsize=(7, 2.2), sharey=True)
for ax, att, title in zip(axs, ('random', 'coherent'), ('(a) Random decoy, full trust', '(b) Fixed decoy, full trust')):
    for s, col, mk in ((45, '#7fb0e8', 'o'), (90, BLUE, 's'), (180, NAVY, '^')):
        v = np.array([H['fixed']]+[D[att, s, p, 'fixed'] for p in P])
        ax.fill_between([0]+P, v[:, 1], v[:, 2], color=col, alpha=.13, lw=0)
        ax.plot([0]+P, v[:, 0], color=col, marker=mk, ms=3.5, lw=1.3, label=f'$s={s}°$')
    ax.set_title(title, fontsize=8.5, pad=4)
    ax.legend(frameon=False, fontsize=7.5, loc='lower left', handlelength=1.8)
ax = axs[2]
for pol, lab, col, ls, mk in (('perfect', 'Perfect checker', GREEN, ':', 'D'), ('tuned', r'Tuned $\lambda$', NAVY, '--', 's'),
                              ('both', 'Both checks', BLUE, '-', 'o'), ('map', 'Map check', '#7fb0e8', '-', '^'),
                              ('temporal', 'Time check', GREY, '-', 'v'), ('fixed', 'Full trust', ORANGE, '-', 'o')):
    y = [np.mean([D[a, s, p, pol][0] for a in ('random', 'coherent') for s in (45, 90, 180)]) for p in P]
    ax.plot(P, y, color=col, ls=ls, marker=mk, ms=3.5, lw=1.3, label=lab)
    print(pol, np.round(y, 2))
ax.set_title('(c) All agents, mean over six attacks', fontsize=8.5, pad=4)
ax.legend(frameon=False, fontsize=7.5, loc='lower left', handlelength=2.2, ncol=2, columnspacing=1)
for ax in axs:
    ax.axhline(0, color='#333333', lw=.7); ax.set_xlim(-.03, 1.03); ax.set_ylim(-30, 14)
    ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(['0', '.25', '.5', '.75', '1'])
    ax.set_xlabel('Attack probability $p$', labelpad=1); ax.tick_params(width=.6, length=2.5)
axs[0].set_ylabel(r'Audio advantage $\Delta$ (steps)')
fig.subplots_adjust(left=.065, right=.995, top=.9, bottom=.17, wspace=.06)
fig.savefig(OUT/'fig_results.pdf'); plt.close(fig)

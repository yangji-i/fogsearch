"""Curves for the exploratory vision/joint attack pilot.

Reads results/vision-attack-pilot/summary.csv; writes curve_vision_attacks.png next to this file.
Run from the repository root: python report/figures/make_vision_curves.py
"""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(__file__).resolve().parent
for f in fm.findSystemFonts('/usr/share/fonts/opentype/inter'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Inter', 'font.size': 13, 'axes.edgecolor': '#BBBBBB'})
BG = '#FBFBF9'; ORANGE = '#E9984B'; NAVY = '#15213B'
d = pd.read_csv(ROOT / 'results/vision-attack-pilot/summary.csv')
# Camouflage at 100% means the person is never recognized: every agent fails, so Δ = 0 by construction. Drop it.
d = d[~(d.attack.isin(['camouflage', 'lure_hide']) & (d.x == 1))]
honest = d[d.attack == 'honest'].set_index('policy')
pols = [('fixed', 'trust everything', ORANGE, '-', 3), ('temporal', 'time check', '#9AA7BD', '-', 2.2),
        ('map', 'map check', '#4A78B8', '-', 2.2), ('both', 'both checks', NAVY, '-', 3),
        ('perfect', 'perfect lie detector', '#2E8B57', ':', 2.4)]
panels = [('camouflage', 'Eyes fooled: person camouflaged', 'how often the person is missed'),
          ('fake_empty', 'Eyes fooled: fake empty rooms', 'how often a fake patch is added'),
          ('map_fool', 'Both fooled: map check misled', 'how often both are faked'),
          ('lure_hide', 'Both fooled: lure away + hide', 'how often both are faked')]
fig, axs = plt.subplots(1, 4, figsize=(14, 5.16), dpi=150, facecolor=BG, sharey=True)
for ax, (a, title, xl) in zip(axs, panels):
    ax.set_facecolor(BG); ax.axhline(0, color='#C0392B', lw=1.2); ax.axhspan(-40, 0, color='#E3484A', alpha=.06)
    for pol, lab, col, ls, lw in pols:
        g = d[(d.attack == a) & (d.policy == pol)].sort_values('x')
        x = [0] + g.x.tolist(); y = [honest.loc[pol, 'delta']] + g.delta.tolist()
        ax.fill_between(g.x, g.delta_lo, g.delta_hi, color=col, alpha=.08, lw=0)
        ax.plot(x, y, ls=ls, marker='o', ms=5, color=col, lw=lw, label=lab)
    ax.set_title(title, fontsize=12.5, color='#111', pad=6)
    ax.set_xlim(-.05, 1.05); ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(['0', '25%', '50%', '75%', '100%'], fontsize=11)
    ax.set_xlabel(xl, color='#444', fontsize=11.5)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    ax.grid(axis='y', color='#E5E5E5', lw=.8)
axs[0].set_ylabel('steps saved by listening', color='#444')
axs[0].legend(frameon=False, fontsize=10.5, loc='lower left')
fig.subplots_adjust(left=.06, right=.99, top=.9, bottom=.17, wspace=.1)
fig.savefig(OUT / 'curve_vision_attacks.png', facecolor=BG)

"""Attack and defense curves for the final report and slides.

Reads results/audio-full-mixture/comparisons.csv; writes curve_attacks.png and curve_defenses.png next to this file.
Run from the repository root: python report/figures/make_curves.py
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts('/usr/share/fonts/opentype/inter'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Inter','font.size':14,'axes.edgecolor':'#BBBBBB'})
BG='#FBFBF9'; NAVY='#15213B'; GREY='#8A8A8A'; ORANGE='#E9984B'
c=pd.read_csv(ROOT/'results/audio-full-mixture/comparisons.csv')
c=c[(c.input_mode=='estimated')&c.wall_aware]
H=c[(c.attack=='honest')&(c.policy=='fixed')].iloc[0]
P=[.25,.5,.75,1.]
def get(att,s,pol):
    t=c[(c.attack==att)&(c.s==s)&(c.policy==pol)].sort_values('p'); return t.p.values,t.delta.values,t.delta_lo.values,t.delta_hi.values
def style(ax,title=None,cap=True):
    ax.set_facecolor(BG); ax.axhline(0,color='#C0392B',lw=1.4,zorder=1)
    ax.axhspan(-30,0,color='#E3484A',alpha=.06,zorder=0)
    ax.set_xlim(-.04,1.04); ax.set_ylim(-28,14)
    ax.set_xticks([0,.25,.5,.75,1]); ax.set_xticklabels(['0%\n(no attack)','25%','50%','75%','100%'])
    ax.set_xlabel('how often the sound is faked',color='#444')
    for sp in ('top','right'): ax.spines[sp].set_visible(False)
    ax.tick_params(colors='#555'); ax.grid(axis='y',color='#E5E5E5',lw=.8)
    if cap: ax.text(1.03,-26.5,'below the red line: listening is worse than not listening',ha='right',fontsize=11.5,color='#C0392B')
    if title: ax.set_title(title,fontsize=15,color='#111',pad=6)
# ---- Figure A: attack vs attack, full trust
fig,ax=plt.subplots(figsize=(14,5.16),dpi=150,facecolor=BG)
style(ax)
cols={45:'#8FB3E0',90:'#4A78B8',180:NAVY}
for att,ls,mk in (('random','-','o'),('coherent','--','s')):
    for s in (45,90,180):
        p,d,lo,hi=get(att,s,'fixed')
        x=np.r_[0,p]; y=np.r_[H.delta,d]
        ax.plot(x,y,ls=ls,marker=mk,color=cols[s],lw=2.6,ms=8,label=f"{'random' if att=='random' else 'fixed (coherent)'} decoy, {s}° off")
ax.plot([0],[H.delta],'o',color='#111',ms=10,zorder=5)
ax.set_ylabel('steps saved by listening',color='#444')
ax.legend(ncol=2,frameon=False,fontsize=12.5,loc='lower left')
fig.subplots_adjust(left=.075,right=.99,top=.97,bottom=.19)
fig.savefig(OUT/'curve_attacks.png',facecolor=BG)
# ---- Figure B: defenses, 180°
pols=[('fixed','trust everything',ORANGE,'-',3.2),('temporal','time check','#9AA7BD','-',2.4),('map','map check','#4A78B8','-',2.4),
      ('both','both checks',NAVY,'-',3.2),('tuned','tuned trust (knows the attack)','#6B6B6B','--',2.2),('perfect','perfect lie detector','#2E8B57',':',2.6)]
fig,axs=plt.subplots(1,2,figsize=(14,5.16),dpi=150,facecolor=BG,sharey=True)
for ax,att,tt in zip(axs,('random','coherent'),('Random decoy, 180° off','Fixed (coherent) decoy, 180° off')):
    style(ax,tt,cap=(att=='random'))
    for pol,lab,col,ls,lw in pols:
        p,d,lo,hi=get(att,180,pol)
        ax.fill_between(p,lo,hi,color=col,alpha=.08,lw=0)
        ax.plot(p,d,ls=ls,marker='o',color=col,lw=lw,ms=7,label=lab)
    ax.plot([0],[H.delta],'o',color='#111',ms=10,zorder=5)
    ax.annotate('no attack',(0,H.delta),xytext=(.03,H.delta+2.5),fontsize=12,color='#111')
axs[0].set_ylabel('steps saved by listening',color='#444')
axs[1].legend(frameon=False,fontsize=12,loc='lower left')
fig.subplots_adjust(left=.075,right=.99,top=.91,bottom=.19,wspace=.13)
fig.savefig(OUT/'curve_defenses.png',facecolor=BG)

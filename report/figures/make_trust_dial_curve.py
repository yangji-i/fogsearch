# Run from repo root: python3 report/figures/make_trust_dial_curve.py
# Steps-to-find vs trust weight λ, from results/audio-full-mixture/tuning.csv.
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=pd.read_csv('results/audio-full-mixture/tuning.csv')
d=d[d.input_mode=='estimated']
lams=['0.0','0.05','0.1','0.25','0.5','0.75','0.9','1.0']
cols=['mean_'+l for l in lams]; x=np.arange(len(lams))
honest=d[d.attack=='honest'][cols].iloc[0].values
off=honest[0]
ramp={0.25:'#84b9f3',0.5:'#338ced',0.75:'#1b64be',1.0:'#0e3d7e'}
BG='#f7f5f0'; T1='#191919'; T2='#666666'; GRID='#e4e1da'
plt.rcParams.update({'font.size':12,'axes.edgecolor':T2,'axes.labelcolor':T1,'xtick.color':T2,'ytick.color':T2})
fig,axs=plt.subplots(1,2,figsize=(12,5),sharey=True,facecolor=BG)
for ax,att,title in zip(axs,['random','coherent'],['Random decoy','Coherent decoy']):
    ax.set_facecolor(BG)
    ax.axvspan(0.5,6.5,color='#e9eef6',zorder=0)
    ax.axhline(off,color=T2,ls='--',lw=1.2,zorder=1)
    ax.text(3.5,off+0.5,'never listen (λ=0): 22.4 steps',ha='center',va='bottom',color=T2,fontsize=10)
    ax.plot(x,honest,color='#8a8a8a',lw=2,ls=':',marker='o',ms=5,zorder=2)
    ends=[]
    for p,c in ramp.items():
        y=d[(d.attack==att)&(d.p==p)][cols].mean().values
        ax.plot(x,y,color=c,lw=2,marker='o',ms=6,mec=BG,mew=1.5,zorder=3)
        ends.append([y[-1],f'{int(p*100)}% fake'])
    ends.sort()
    for i in range(1,len(ends)):
        ends[i][0]=max(ends[i][0],ends[i-1][0]+1.4)
    for yy,lab in ends: ax.text(7.15,yy,lab,va='center',color=T1,fontsize=10)
    ax.text(7.15,honest[-1]-1.2,'no attack',va='center',color=T2,fontsize=10)
    ax.set_xticks(x,lams); ax.set_xlim(-0.3,8.4)
    ax.set_title(title,color=T1,fontsize=14,loc='left',fontweight='bold')
    ax.set_xlabel('Trust dial λ  (0 = ignore sound, 1 = believe every sound)')
    ax.grid(axis='y',color=GRID,lw=0.8); ax.set_axisbelow(True)
    for s in ['top','right']: ax.spines[s].set_visible(False)
    ax.text(3.5,10.6,'any partial trust ≈ same',ha='center',color='#1b64be',fontsize=10.5,fontweight='bold')
axs[0].set_ylabel('Steps to find the person (lower is better)')
axs[0].set_ylim(10,36)
fig.suptitle('How much to trust sound?  Never 0, never 1, anything between works',x=0.01,ha='left',color=T1,fontsize=15,fontweight='bold')
fig.text(0.01,0.01,'Mean steps on tuning maps, averaged over decoy angles 45°/90°/180°. Lines = share of steps with a fake voice.',color=T2,fontsize=9.5)
fig.tight_layout(rect=(0,0.03,1,0.97))
fig.savefig('report/figures/trust_dial_curve.png',dpi=200,facecolor=BG)

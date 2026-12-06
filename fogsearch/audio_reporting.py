"""音频实验的统计、假设检验、四类控制、图和离线回放。"""
from pathlib import Path
import json
import numpy as np
from .benchmark import write_csv
from .audio_experiment import cluster_ci,cluster_p


def rates(rows):
    out={}
    for name,num,den in [('recall','flagged_fooled','fooled'),('precision','flagged_fooled','flagged'),
                         ('honest_fpr','honest_flagged','honest_heard'),('fooled_rate','fooled','attacked')]:
        n=sum(r[den] for r in rows)
        out[name]=sum(r[num] for r in rows)/n if n else None
    return out


def report(out,rows,steps,demos,manifest):
    out=Path(out)
    main=[r for r in rows if r['control']=='main']
    def select(**kw):return [r for r in main if all(r[k]==v for k,v in kw.items())]
    summary=[];comparisons=[]
    blind={r['seed']:r['rounds'] for r in select(policy='blind',attack='honest')}
    oracle={r['seed']:r['rounds'] for r in select(policy='oracle',attack='honest')}
    keys=['attack','s','p','policy','input_mode','wall_aware']
    groups={}
    for r in main:groups.setdefault(tuple(r[k] for k in keys),[]).append(r)
    for k,data in groups.items():
        config=dict(zip(keys,k));ids=[r['plan_id'] for r in data]
        mean,lo,hi=cluster_ci([r['rounds'] for r in data],ids)
        delta,dlo,dhi=cluster_ci([blind[r['seed']]-r['rounds'] for r in data],ids)
        summary.append(dict(**config,n=len(data),clusters=len(set(ids)),mean_rounds=mean,ci_lo=lo,ci_hi=hi,
                            success=float(np.mean([r['success'] for r in data])),
                            mean_missing=float(np.mean([r['missing'] for r in data])),**rates(data)))
        comparisons.append(dict(**config,delta=delta,delta_lo=dlo,delta_hi=dhi))
    write_csv(out/'summary.csv',summary);write_csv(out/'comparisons.csv',comparisons)
    # Preregistered four contrast definitions, fixed before the first test output.
    tests=[]
    def test(name,data,values,note):
        ids=[r['plan_id'] for r in data]
        ci=cluster_ci(values,ids) if len(values) else [None]*3
        p=cluster_p(values,ids) if len(set(ids))>=5 else None
        tests.append(dict(test=name,n=len(values),clusters=len(set(ids)),effect=ci[0],lo=ci[1],hi=ci[2],p=p,note=note))
    cf={r['seed']:r for r in select(attack='coherent',s=90,p=.75,policy='fixed',input_mode='estimated')}
    ra={r['seed']:r for r in select(attack='random',s=90,p=.75,policy='fixed',input_mode='estimated')}
    matched=[]
    for seed,r in cf.items():
        q=ra.get(seed)
        if q and r['mean_attacked_error'] is not None and q['mean_attacked_error'] is not None and abs(r['mean_attacked_error']-q['mean_attacked_error'])<=np.deg2rad(15):
            matched.append(dict(seed=seed,plan_id=r['plan_id'],coherent_rounds=r['rounds'],random_rounds=q['rounds'],
                                coherent_error_deg=float(np.rad2deg(r['mean_attacked_error'])),random_error_deg=float(np.rad2deg(q['mean_attacked_error']))))
    test('H1a',matched,[r['coherent_rounds']-r['random_rounds'] for r in matched],
         'Same seed,s90,p.75; episode mean attacked error within 15deg. Descriptive post-exposure matching, not causal identification.')
    write_csv(out/'matched_error_pairs.csv',matched)
    gains={}
    for c in manifest['conditions']:
        fixed={r['seed']:r for r in select(**c,policy='fixed',input_mode='estimated')}
        for r in select(**c,policy='tuned',input_mode='estimated'):
            gains.setdefault(r['seed'],dict(plan_id=r['plan_id'],values=[]))['values'].append(fixed[r['seed']]['rounds']-r['rounds'])
    gg=list(gains.values());test('H1b',gg,[np.mean(r['values']) for r in gg],'Grid-average paired fixed minus held-out tuned cost.')
    conflicts={}
    for r in steps:
        if r['policy']=='fixed' and r['input_mode']=='estimated' and r['attack']!='honest' and r['fooled'] and r['decoy_seen']:
            x=conflicts.setdefault(r['seed'],dict(plan_id=r['plan_id'],values=[]))
            x['values'].append(int(r['map_flag'])-int(r['temporal_flag']))
    cc=list(conflicts.values());test('H2i',cc,[np.mean(r['values']) for r in cc],
           'Map minus time recall on shared fixed-policy fooled steps with already-seen decoy; nominal tuning FAR 5%, actual FAR also reported.')
    honest={r['seed']:r for r in select(attack='honest',policy='fixed',input_mode='estimated',wall_aware=True)}
    shuf=select(attack='honest',policy='fixed',input_mode='shuffled')
    test('H4',shuf,[honest[r['seed']]['rounds']-r['rounds'] for r in shuf],
         'Actual honest audio minus calibration-group error resampling; preserves current-path energy missingness.')
    # Include non-estimable hypotheses as p=1 in the fixed family of four.
    order=sorted(range(4),key=lambda i:tests[i]['p'] if tests[i]['p'] is not None else 1.)
    running=0.
    for rank,i in enumerate(order):
        raw=tests[i]['p'] if tests[i]['p'] is not None else 1.
        running=max(running,min(1.,(4-rank)*raw))
        tests[i]['holm_p']=running if tests[i]['p'] is not None else None
    write_csv(out/'hypothesis_tests.csv',tests)
    # Same-stream detector FPR, not policy-shifted detector paths.
    far=[]
    for detector in ['temporal','map']:
        rs=[r for r in steps if r['attack']=='honest' and r['policy']=='fixed' and r['input_mode']=='estimated' and r.get('wall_aware',True) and not r['missing']]
        far.append(dict(detector=detector,n=len(rs),honest_fpr=float(np.mean([r[detector+'_flag'] for r in rs]))))
    write_csv(out/'detector_same_stream_fpr.csv',far)
    # H2(ii/iii): descriptive detection and right-censored flag delay summaries.
    delays=[]
    for attack in ['random','coherent']:
        for policy in ['temporal','map','both']:
            rr=select(attack=attack,policy=policy,input_mode='estimated')
            dd=[r['flag_delay'] for r in rr if r['flag_delay'] is not None]
            delays.append(dict(attack=attack,policy=policy,episodes=len(rr),**rates(rr),
                               detected_delay_count=len(dd),mean_observed_delay=float(np.mean(dd)) if dd else None,
                               censored=sum(r['delay_censored'] for r in rr),
                               caution='Mean detected delay excludes censored episodes; not an unbiased mean delay.'))
    write_csv(out/'detection_and_delay.csv',delays)
    # Decomposition, both substitution orders; each row must telescope exactly.
    decom=[]
    controls=[r for r in rows if r['control']=='decomposition']
    for attack in ['honest','coherent']:
        for seed in honest:
            rr=[r for r in controls if r['seed']==seed and r['attack']==attack]
            get=lambda mode,policy:next(r['rounds'] for r in rr if r['input_mode']==mode and r['policy']==policy)
            e,a,l=[get(m,'fixed') for m in ['estimated','arriving','straight']]
            et,at,lt=[get(m,'tuned') for m in ['estimated','arriving','straight']]
            o=oracle[seed]
            for order_name,parts in [('perception_first',dict(estimation=e-a,walls=a-l,trust=l-lt,remaining=lt-o)),
                                     ('trust_first',dict(trust=e-et,estimation=et-at,walls=at-lt,remaining=lt-o))]:
                assert sum(parts.values())==e-o
                decom.append(dict(seed=seed,plan_id=honest[seed]['plan_id'],attack=attack,order=order_name,total=e-o,**parts))
    write_csv(out/'decomposition.csv',decom)
    # Wall-count summaries combine actual audio errors, missingness and search behavior.
    wallrows=[]
    for walls in range(4):
        hs=[r for r in steps if r['walls']==walls and r['attack']=='honest' and r['policy']=='fixed' and r['input_mode']=='estimated' and r.get('wall_aware',True)]
        audible=[r for r in hs if not r['missing']]
        for policy in ['blind','fixed','temporal','map','both']:
            rr=select(walls=walls,attack='honest',policy=policy,input_mode='estimated',wall_aware=True)
            wallrows.append(dict(walls=walls,policy=policy,n=len(rr),mean_rounds=float(np.mean([r['rounds'] for r in rr])),
                                 median_error_deg=float(np.rad2deg(np.median([r['error'] for r in audible]))) if audible else None,
                                 missing_fraction=float(np.mean([r['missing'] for r in hs])),**rates(rr)))
    write_csv(out/'wall_summary.csv',wallrows)
    figures(out,summary,comparisons,wallrows,decom)
    findings=['# Audio 项目：本次实际实验结果','',
              f"本次使用 {manifest['n_test']} 个测试 episode 配置（每个主条件），pyroomacoustics {manifest['version']}，反射阶数 {manifest['order']}。",
              '每一步从真实语音波形、房间响应、六麦克风混合录音计算 SRP-PHAT 方向；不是人工设置角度误差。', '', '## 诚实音频', '']
    for r in summary:
        if r['attack']=='honest' and r['input_mode']=='estimated' and r['wall_aware']:
            findings.append(f"- {r['policy']}: 平均 {r['mean_rounds']:.2f} 步，成功率 {r['success']:.1%}。")
    honestdelta=next(r for r in comparisons if r['attack']=='honest' and r['policy']=='fixed' and r['input_mode']=='estimated' and r['wall_aware'])
    findings.append(f"- 音频收益 Δ={honestdelta['delta']:.2f} 步，按实际 floor-plan 分组 bootstrap 95% CI [{honestdelta['delta_lo']:.2f}, {honestdelta['delta_hi']:.2f}]。")
    findings+=['','## 攻击网格','']
    for attack in ['random','coherent']:
        cs=[r for r in comparisons if r['attack']==attack and r['policy']=='fixed']
        findings.append(f"- {attack}: {sum(r['delta']<0 for r in cs)}/{len(cs)} 个设置的平均 Δ 为负；{sum(r['delta_hi']<0 for r in cs)} 个设置的逐比较 CI 完全为负。")
    findings+=['','## 四项预先写明的对比（Holm 校正）','']
    for t in tests:
        findings.append(f"- {t['test']}: n={t['n']}, effect={t['effect']}, CI=[{t['lo']}, {t['hi']}], p={t['p']}, Holm p={t['holm_p']}。{t['note']}")
    findings+=['','## 不应省略的限制','',
              '- 真实语音子集仅四条录音，取不同片段，不是完整语音数据集或未知说话人泛化实验。',
              '- 是真实波形的房间仿真，不是实际房间录音或机器人硬件实验。',
              '- 内墙确实参与反射与遮挡；有限阶镜像法没有绕射/透射，可能给出无声路，必须记录 no estimate。',
              '- 无墙房间的几何无法在集合间互斥；其起点/目标独立。其余有墙几何互斥，CI 按实际几何聚类。',
              '- H1a 按 episode 平均误差近似匹配，只是条件描述，不能识别一致性的独立因果效应。',
              '- H2 使用 tuning 上的名义 5% FAR，测试实际 FAR 不会严格相同；见 detector_same_stream_fpr.csv。',
              '- arriving 定义为接收能量占优声源的最强可见镜像路径，非任意混响场的唯一真方向。',
              '- 网格星号为未多重校正的 CI；只有 hypothesis_tests.csv 中四项 p 值使用 Holm。',
              '- 分解是按替换顺序的行为对比，不是唯一因果归因。', '']
    (out/'FINDINGS.md').write_text('\n'.join(findings))
    audio_demo(out,demos)


def figures(out,summary,comparisons,wallrows,decom):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    rr=[next(r for r in summary if r['attack']=='honest' and r['policy']==p and r['input_mode']=='estimated' and r['wall_aware']) for p in ['oracle','blind','fixed','temporal','map','both']]
    fig,ax=plt.subplots(figsize=(9,4.5),layout='constrained');v=np.array([r['mean_rounds'] for r in rr])
    ax.bar([r['policy'] for r in rr],v,color=['#555','#b89365','#2b8176','#5b8ab1','#8d78a8','#367d49'])
    ax.errorbar(range(len(rr)),v,yerr=[np.maximum(0,v-[r['ci_lo'] for r in rr]),np.maximum(0,np.array([r['ci_hi'] for r in rr])-v)],fmt='none',capsize=4,color='#222')
    ax.set(title='Honest speech through non-convex rooms',ylabel='Capped search steps');fig.savefig(out/'01_audio_baselines.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(2,4,figsize=(14,7),layout='constrained')
    vals=[r['delta'] for r in comparisons if r['attack']!='honest'];vmax=max(1,max(abs(x) for x in vals))
    for i,attack in enumerate(['random','coherent']):
        for j,policy in enumerate(['fixed','tuned','map','both']):
            rr=[r for r in comparisons if r['attack']==attack and r['policy']==policy]
            ss=sorted(set(r['s'] for r in rr));ps=sorted(set(r['p'] for r in rr));ax=axes[i,j]
            matrix=np.array([[next(r['delta'] for r in rr if r['s']==s and r['p']==p) for p in ps] for s in ss])
            im=ax.imshow(matrix,cmap='RdBu',vmin=-vmax,vmax=vmax,aspect='auto')
            for a,s in enumerate(ss):
                for b,p in enumerate(ps):
                    r=next(r for r in rr if r['s']==s and r['p']==p);star='*' if r['delta_lo']>0 or r['delta_hi']<0 else ''
                    ax.text(b,a,f'{r["delta"]:+.1f}{star}',ha='center',va='center',fontsize=9)
            ax.set(xticks=range(len(ps)),xticklabels=ps,yticks=range(len(ss)),yticklabels=ss,title=f'{attack} / {policy}',xlabel='Attack probability',ylabel='Nominal angle (degrees)')
    fig.colorbar(im,ax=axes,label='Delta: no-audio steps minus agent steps',shrink=.65)
    fig.suptitle('Actual mixed-speech audio attack; * unadjusted cluster CI excludes zero')
    fig.savefig(out/'02_audio_trust_regions.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
    policies=['fixed','tuned','temporal','map','both','perfect']
    for attack in ['random','coherent']:
        y=[np.mean([r['delta'] for r in comparisons if r['attack']==attack and r['policy']==p]) for p in policies]
        axes[0].plot(policies,y,'o-',label=attack)
    axes[0].axhline(0,color='#888',ls='--');axes[0].legend();axes[0].tick_params(axis='x',rotation=25)
    axes[0].set(title='Grid-average audio advantage',ylabel='Delta (higher is better)')
    for policy in ['blind','fixed','both']:
        rr=sorted([r for r in wallrows if r['policy']==policy],key=lambda r:r['walls'])
        axes[1].plot([r['walls'] for r in rr],[r['mean_rounds'] for r in rr],'o-',label=policy)
    axes[1].legend();axes[1].set(title='Inner-wall sensitivity: actual room audio',xlabel='Partitions',ylabel='Search steps',xticks=range(4))
    fig.savefig(out/'03_audio_defense_walls.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for ax,attack in zip(axes,['honest','coherent']):
        for i,order in enumerate(['perception_first','trust_first']):
            rr=[r for r in decom if r['attack']==attack and r['order']==order]
            parts=['estimation','walls','trust','remaining']
            ax.bar(np.arange(4)+i*.35,[np.mean([r[p] for r in rr]) for p in parts],width=.35,label=order)
        ax.set(xticks=np.arange(4)+.175,xticklabels=parts,title=f'{attack}: order-dependent decomposition',ylabel='Steps');ax.axhline(0,color='#999');ax.legend(fontsize=8)
    fig.savefig(out/'04_audio_decomposition.png',dpi=170);plt.close(fig)


def audio_demo(out,demos):
    # Reuse the viewer only, not the old synthetic experiment/report generator.
    from .reporting import HTML
    html=HTML.replace('When should an agent stop trusting its sensor?','When should a search agent stop trusting audio?')
    html=html.replace('迷雾搜索中的辅助传感器信任：同一地图、同一目标，不同信任策略。此页面回放 Python 实际生成的轨迹。<b>全部新轨迹使用合成传感器，不是物理音频仿真。</b>',
                      '目标语音与攻击语音经过内墙房间传播，在六个麦克风处相加，再由 SRP-PHAT 估计方向。此页面回放实际音频驱动的搜索。')
    html=html.replace('<option value="bearing">Direction / 方向</option><option value="range">Range / 距离</option>','<option value="audio">Audio / 混合语音</option>')
    html=html.replace('<option value="random">Random decoy</option>','')
    html=html.replace('<option value="reset">Checks + reset belief</option>','')
    html=html.replace("current.sensor==='bearing'","current.sensor==='audio'")
    html=html.replace("if(!f.terminal&&current.policy!=='blind')","if(!f.terminal&&f.z!==null&&current.policy!=='blind')")
    html=html.replace("(f.z*180/Math.PI).toFixed(1)+'°'","(f.z===null?'NO ESTIMATE':(f.z*180/Math.PI).toFixed(1)+'°')")
    html=html.replace("step=0;$('slider').max=current.frames.length-1;draw()","step=0;if(!current){$('policy').value='fixed';current=D.find(d=>d.seed===+$('seed').value&&d.attack===$('attack').value&&d.policy==='fixed')}$('slider').max=current.frames.length-1;draw()")
    html=html.replace('全部新轨迹使用合成传感器，不是物理音频仿真。','真实语音的物理房间仿真，不是实际房间录音。')
    html=html.replace('<b>距离传感器：</b>圆圈表示本步读数；负距离读数按半径 0 显示，原值仍保留在状态栏。','读数来自混合音频；能量过低时没有方向估计。')
    html=html.replace('“跳过当前读数”仍保留旧信念；“reset”在触发检查时清除旧的传感器证据。','“跳过当前读数”仍保留旧信念。')
    html=html.replace('defense 无效','检查无效')
    html=html.replace('attack/foooled','attack/fooled')
    # Embed audible example using base64 so the viewer remains self-contained.
    import base64
    wav=Path('results/audio_validation/listen_mixture.wav')
    audio=''
    if wav.exists():
        payload=base64.b64encode(wav.read_bytes()).decode()
        audio=f'<p><b>听一个实际混合录音示例（验证场景，并非当前轨迹的每步录音）：</b></p><audio controls src="data:audio/wav;base64,{payload}"></audio>'
    html=html.replace('<aside><h2>',f'<aside>{audio}<h2>')
    html=html.replace('__DATA__',json.dumps(demos,separators=(',',':')).replace('</','<\\/'))
    (out/'demo.html').write_text(html)

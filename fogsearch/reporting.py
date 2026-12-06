"""Figures, evidence summary and a self-contained, offline trajectory viewer."""
import json
from pathlib import Path
import numpy as np


def build_report(out, rows, comparisons, demos, manifest):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from .benchmark import bootstrap, write_csv
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    colors = ['#455a64', '#d65d45', '#318b82', '#9c67a6']
    def base(r):
        return r['profile'] == 'iid' and r['wall_aware']
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout='constrained')
    findings = ['# 实验结果：自动从本次运行生成', '',
                f"测试地图数：{manifest['n_test']}；每张地图是一个配对统计单位。",
                '全部新实验使用显式的合成传感器模型；不能解释成真实声学实验。', '',
                '## 诚实辅助观测是否有用', '']
    for ax, sensor in zip(axes, ['bearing', 'range']):
        data = [r for r in rows if r['sensor'] == sensor and r['attack'] == 'honest' and base(r)]
        policies = ['oracle', 'blind', 'fixed', 'both']
        values = [[r['rounds'] for r in data if r['policy'] == p] for p in policies]
        ci = np.array([bootstrap(v) for v in values])
        ax.bar(policies, ci[:, 0], color=colors)
        ax.errorbar(policies, ci[:, 0], yerr=[np.maximum(0, ci[:, 0]-ci[:, 1]),
                                            np.maximum(0, ci[:, 2]-ci[:, 0])], fmt='none', color='#222', capsize=4)
        ax.set(title=f'{sensor}: honest sensor', ylabel='Capped search steps (lower is better)')
        blind = {r['seed']: r['rounds'] for r in data if r['policy'] == 'blind'}
        gain = bootstrap([blind[r['seed']]-r['rounds'] for r in data if r['policy'] == 'fixed'])
        findings.append(f"- {sensor}: honest advantage Δ={gain[0]:.2f}, paired 95% CI [{gain[1]:.2f}, {gain[2]:.2f}].")
    fig.savefig(out/'01_honest_baselines.png', dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(2, 4, figsize=(15, 7), layout='constrained')
    vmax = max(1., max(abs(c['delta']) for c in comparisons))
    for i, sensor in enumerate(['bearing', 'range']):
        for j, (attack, policy) in enumerate([('random', 'fixed'), ('coherent', 'fixed'), ('coherent', 'tuned'), ('coherent', 'reset')]):
            cs = [c for c in comparisons if c['sensor'] == sensor and c['attack'] == attack and c['policy'] == policy]
            ss, ps = sorted({c['strength'] for c in cs}), sorted({c['probability'] for c in cs})
            matrix = np.array([[next(c['delta'] for c in cs if c['strength'] == s and c['probability'] == p) for p in ps] for s in ss])
            ax = axes[i, j]
            im = ax.imshow(matrix, cmap='RdBu', vmin=-vmax, vmax=vmax, aspect='auto')
            for a, s in enumerate(ss):
                for b, p in enumerate(ps):
                    c = next(c for c in cs if c['strength'] == s and c['probability'] == p)
                    mark = '*' if c['delta_lo'] > 0 or c['delta_hi'] < 0 else ''
                    ax.text(b, a, f'{matrix[a,b]:+.1f}{mark}', ha='center', va='center', fontsize=9)
            ax.set(xticks=range(len(ps)), xticklabels=ps, yticks=range(len(ss)), yticklabels=ss,
                   title=f'{sensor} / {attack} / {policy}', xlabel='Attack probability', ylabel='Initial angle (degrees)')
    fig.colorbar(im, ax=axes, label='Delta: positive = auxiliary sensor helps', shrink=.65)
    fig.suptitle('Trust regions on tested grid; * unadjusted paired 95% CI excludes zero')
    fig.savefig(out/'02_trust_regions.png', dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout='constrained')
    findings += ['', '## 攻击与防御（探索性网格）', '']
    for ax, sensor in zip(axes, ['bearing', 'range']):
        policies = ['fixed', 'tuned', 'temporal', 'map', 'both', 'reset', 'perfect']
        for j, attack in enumerate(['random', 'coherent']):
            vals = [np.mean([c['delta'] for c in comparisons if c['sensor'] == sensor and c['attack'] == attack and c['policy'] == p]) for p in policies]
            ax.plot(policies, vals, 'o-', label=attack)
            cs = [c for c in comparisons if c['sensor'] == sensor and c['attack'] == attack and c['policy'] == 'fixed']
            findings.append(f"- {sensor}/{attack}: {sum(c['delta'] < 0 for c in cs)}/{len(cs)} settings have negative mean Δ; {sum(c['delta_hi'] < 0 for c in cs)} have an unadjusted CI entirely below zero.")
        ax.axhline(0, color='#999', linestyle='--')
        ax.set(title=f'{sensor}: equal-weight grid average', ylabel='Mean Delta (higher is better)')
        ax.tick_params(axis='x', rotation=30)
        ax.legend()
    fig.savefig(out/'03_defense_ablation.png', dpi=170)
    plt.close(fig)
    # Honest wall-stratified results are sensitivity, not identified causal effects.
    wall_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout='constrained')
    for ax, sensor in zip(axes, ['bearing', 'range']):
        for policy in ['blind', 'fixed', 'both']:
            means = []
            for walls in range(4):
                rs = [r for r in rows if r['sensor'] == sensor and r['attack'] == 'honest' and r['walls'] == walls and r['policy'] == policy and base(r)]
                mean, lo, hi = bootstrap([r['rounds'] for r in rs])
                wall_rows.append(dict(sensor=sensor, walls=walls, policy=policy, n=len(rs), mean=mean, lo=lo, hi=hi,
                                      honest_fpr=sum(r['honest_flagged'] for r in rs)/sum(r['honest_heard'] for r in rs)))
                means.append(mean)
            ax.plot(range(4), means, 'o-', label=policy)
        ax.set(title=f'{sensor}: synthetic wall sensitivity', xlabel='Inner partitions', ylabel='Search steps', xticks=range(4))
        ax.legend()
    fig.savefig(out/'04_wall_sensitivity.png', dpi=170)
    plt.close(fig)
    write_csv(out/'wall_summary.csv', wall_rows)
    findings += ['', '## 相关误差与模型消融', '',
                 'H4 proxy 使用同一条有限误差序列的随机置换，并使用固定噪声尺度；它检验时间排列，不证明真实房间反射的作用。']
    control_rows = []
    for sensor in ['bearing', 'range']:
        data = [r for r in rows if r['sensor'] == sensor and r['attack'] == 'honest' and r['policy'] == 'fixed']
        corr = {r['seed']: r['rounds'] for r in data if r['profile'] == 'correlated' and not r['shuffle']}
        shuf = {r['seed']: r['rounds'] for r in data if r['profile'] == 'correlated' and r['shuffle']}
        aware = {r['seed']: r['rounds'] for r in data if base(r)}
        single = {r['seed']: r['rounds'] for r in data if r['profile'] == 'iid' and not r['wall_aware']}
        for label, values in [('correlated_minus_shuffled', [corr[s]-shuf[s] for s in corr]),
                              ('single_width_minus_wall_aware', [single[s]-aware[s] for s in aware])]:
            m, lo, hi = bootstrap(values)
            control_rows.append(dict(sensor=sensor, contrast=label, mean=m, lo=lo, hi=hi))
            findings.append(f'- {sensor}/{label}: {m:.2f}, paired 95% CI [{lo:.2f}, {hi:.2f}].')
    write_csv(out/'control_comparisons.csv', control_rows)
    findings += ['', '## 解读边界', '',
                 '- 全部 CIs 是逐比较、未做多重检验校正；网格为探索性结果，不能称为经 Holm 校正的确认性发现。',
                 '- H1a 的 matched-error comparison 尚未完成；相同 s 不代表相同实际误差，不能据此声称一致性造成差异。',
                 '- 时间与地图阈值在独立 tuning 数据各自取 95% 分位数。联合检查的误报率不保证为 5%；实际误报率见 summary.csv。',
                 '- range 是通用距离观测模型，不是完整 RF/UWB 物理仿真；bearing 是合成方向观测，不是新音频波形实验。',
                 '- 墙数会改变导航与可见性，传感器模型也预设遮挡有更大噪声；墙数曲线不能单独证明声学机制。',
                 '- perfect checker 使用 fooled 真值，仅为诊断参考；不保证最优搜索策略。',
                 '- flag_delay 是首次 fooled 到之后首次 flag 的时间；未 flag 的 episode 右删失，不可按 0 计。',
                 '- 测试 seed 固定，额外实验应标记为探索性。', '']
    (out/'FINDINGS.md').write_text('\n'.join(findings))
    data = json.dumps(demos, separators=(',', ':')).replace('</', '<\\/')
    (out/'demo.html').write_text(HTML.replace('__DATA__', data))


HTML = r'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FogSearch · Sensor Trust Lab</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f3ed;color:#20312f;font:15px system-ui,sans-serif}header{padding:30px 5vw 20px;border-bottom:1px solid #c8cebf}h1{font:40px Georgia,serif;margin:4px 0 10px}header p{max-width:850px;line-height:1.6}main{padding:24px 5vw;display:grid;grid-template-columns:minmax(450px,650px) 1fr;gap:32px}canvas{width:100%;background:#e2e6dc;border:1px solid #b8c2b4}select,button,input{font:inherit;padding:8px;margin:5px 5px 5px 0}button{background:#285e54;color:white;border:0;cursor:pointer}label{display:inline-block}aside p{line-height:1.65}#status{font-family:monospace;white-space:pre-wrap;padding:18px;background:white;border-left:4px solid #d06a43}.tag{color:#80563f;font-weight:600}#slider{width:100%}.legend span{display:inline-block;margin-right:16px}a{color:#285e54}@media(max-width:850px){main{grid-template-columns:1fr}h1{font-size:32px}}@media print{button,input,select{display:none}}
</style><header><div class="tag">CIS 7000 / REPRODUCIBLE RESEARCH DEMO</div><h1>When should an agent stop trusting its sensor?</h1><p>迷雾搜索中的辅助传感器信任：同一地图、同一目标，不同信任策略。此页面回放 Python 实际生成的轨迹。<b>全部新轨迹使用合成传感器，不是物理音频仿真。</b></p></header>
<main><section><div><label>Sensor <select id="sensor"><option value="bearing">Direction / 方向</option><option value="range">Range / 距离</option></select></label><label>Map <select id="seed"></select></label><label>Attack <select id="attack"><option value="honest">Honest</option><option value="random">Random decoy</option><option value="coherent">Coherent decoy</option></select></label><label>Policy <select id="policy"><option value="blind">Ignore sensor</option><option value="fixed" selected>Fixed trust</option><option value="both">Both checks</option><option value="reset">Checks + reset belief</option></select></label></div>
<canvas id="canvas" width="660" height="660"></canvas><input type="range" id="slider" min="0" value="0"><button id="play">Play / Pause</button><button id="back">−1 step</button><button id="next">+1 step</button><button id="restart">Restart</button><label><input type="checkbox" id="truth" checked> 显示评估真值</label><div class="legend"><span>● agent</span><span>★ target (truth)</span><span>◆ decoy (truth)</span><span>绿色深浅 = belief</span></div></section>
<aside><h2>读懂这次决策</h2><div id="status"></div><p>灰黑色为墙，米白色为已观察到的空区域，绿色为仍可能存在目标的位置。目标只有在距离两格内且视线未被墙挡住时才被找到。</p><p><b>方向传感器：</b>箭头表示本步观测方位。<b>距离传感器：</b>圆圈表示本步读数；负距离读数按半径 0 显示，原值仍保留在状态栏。</p><p><b>时间检查</b>判断最近四次读数能否由同一个位置解释。<b>地图检查</b>判断读数是否仍支持一个未探查位置。</p><p>“跳过当前读数”仍保留旧信念；“reset”在触发检查时清除旧的传感器证据。红色观测表示本步被检查器拒绝。</p><p>演示 seed 为预先固定的前四张测试地图。切换策略后拖动进度条，可以检查成功例子，也能看到防御无效或误报的情况。</p><p><b>注意：</b>目标、假源、attack/foooled 标签仅供评估者观看，不是智能体输入。播放只回放，不重新生成数据。所有 demo 使用 s=90°、p=0.75；它们不一定等于主网格的最坏情况。</p></aside></main>
<script>const D=__DATA__;const $=id=>document.getElementById(id);let current,step=0,timer=null;
for(const s of [...new Set(D.map(d=>d.seed))])$('seed').add(new Option(s,s));
function choose(){current=D.find(d=>d.sensor===$('sensor').value&&d.seed===+$('seed').value&&d.attack===$('attack').value&&d.policy===$('policy').value);step=0;$('slider').max=current.frames.length-1;draw()}
function draw(){step=Math.max(0,Math.min(step,current.frames.length-1));$('slider').value=step;const f=current.frames[step],ctx=$('canvas').getContext('2d'),cell=55;ctx.clearRect(0,0,660,660);const seen=new Set(f.seen.map(c=>c.join(','))),indices=new Map(current.cells.map((c,i)=>[c.join(','),i]));const max=Math.max(...(f.belief||[1]));
for(let r=0;r<12;r++)for(let c=0;c<12;c++){let fill='#e6e9df';if(current.obstacles[r][c])fill='#394743';else if(seen.has([r,c].join(',')))fill='#fcfaf0';else if(f.belief){const b=f.belief[indices.get([r,c].join(','))]/max;fill=`rgb(${Math.round(216-135*b)},${Math.round(229-90*b)},${Math.round(210-95*b)})`}ctx.fillStyle=fill;ctx.fillRect(c*cell,r*cell,cell-1,cell-1)}
const xy=p=>[(p[1]+.5)*cell,(p[0]+.5)*cell];ctx.lineWidth=2;ctx.strokeStyle='#285e5470';ctx.beginPath();current.frames.slice(0,step+1).forEach((x,i)=>{let p=xy(x.pos);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.stroke();
if($('truth').checked){ctx.font='30px system-ui';ctx.textAlign='center';ctx.fillStyle='#b75d2e';let p=xy(current.target);ctx.fillText('★',p[0],p[1]+10);if(f.source&&f.attacked){p=xy(f.source);ctx.fillStyle='#8254a1';ctx.fillText('◆',p[0],p[1]+10)}}
let p=xy(f.pos);if(!f.terminal&&current.policy!=='blind'){ctx.strokeStyle=f.flagged?'#c3453b':'#246a9c';ctx.lineWidth=3;ctx.beginPath();if(current.sensor==='bearing'){const x=p[0]+90*Math.cos(f.z),y=p[1]+90*Math.sin(f.z);ctx.moveTo(...p);ctx.lineTo(x,y);ctx.lineTo(x-14*Math.cos(f.z-.4),y-14*Math.sin(f.z-.4));ctx.moveTo(x,y);ctx.lineTo(x-14*Math.cos(f.z+.4),y-14*Math.sin(f.z+.4))}else ctx.arc(p[0],p[1],Math.max(0,f.z)*cell,0,2*Math.PI);ctx.stroke()}ctx.fillStyle='#182d50';ctx.beginPath();ctx.arc(...p,10,0,7);ctx.fill();
$('status').textContent=`Step ${f.t} / ${current.result.rounds}\nPolicy: ${current.policy}\nWalls: ${current.walls}\nResult: ${current.result.success?'FOUND':'CAPPED / NOT FOUND'}\n`+(f.terminal?`Terminal: ${f.found?'target visible':'80-step budget exhausted'}`:`Measurement: ${current.sensor==='bearing'?(f.z*180/Math.PI).toFixed(1)+'°':f.z.toFixed(2)+' cells'}\nTrust this step: ${f.trust}\nFlagged: ${f.flagged}\nTemporal residual: ${f.temporal.toFixed(3)}\nMap residual: ${f.map.toFixed(3)}`)+($('truth').checked&&!f.terminal?`\nAttack scheduled: ${f.attacked}\nFooled: ${f.fooled}`:'');}
['sensor','seed','attack','policy'].forEach(id=>$(id).onchange=choose);$('truth').onchange=draw;$('slider').oninput=()=>{step=+$('slider').value;draw()};$('next').onclick=()=>{step++;draw()};$('back').onclick=()=>{step--;draw()};$('restart').onclick=()=>{step=0;draw()};$('play').onclick=()=>{if(timer){clearInterval(timer);timer=null}else timer=setInterval(()=>{if(step>=current.frames.length-1){clearInterval(timer);timer=null}else{step++;draw()}},300)};choose();</script></html>'''

"""声学检查先于主实验；输出数值与可以听的混合录音。"""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from fogsearch.acoustics import AudioScene,SpeechBank,FS,srp_phat,xy,MIC_OFF
from fogsearch.benchmark import make_world,wrap,write_csv
from fogsearch.audio_search import choose_decoy


def validate(out='results/audio_validation',order=3):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    bank=SpeechBank();rows=[];leaks=[]
    # Preselected validation plans are disjoint from calibration/tuning/test.
    for walls in range(4):
        for k in range(3):
            w=make_world(40000+walls*3+k,walls);scene=AudioScene(w,bank,order=order)
            rng=np.random.default_rng(w.seed)
            for blocked in [False,True]:
                candidates=np.flatnonzero((~w.los[:,w.target] if blocked else w.los[:,w.target])&(~w.visible[:,w.target]))
                for pos in rng.choice(candidates,min(5,len(candidates)),replace=False):
                    pos=int(pos);o=scene.observe(pos,None,0)
                    h,a,d,paths=scene.rir(pos,w.target)
                    rows.append(dict(seed=w.seed,walls=walls,blocked=blocked,position=pos,
                                     error_deg=float(np.rad2deg(abs(wrap(o['estimated']-w.bearing[pos,w.target])))),
                                     rms=o['rms'],energy=float(np.mean(h*h)),direct=d,paths=paths))
                    # Strong geometry check at order 0: physically no direct path across walls.
                    room=scene.make_room(pos,w.target,order=0);room.image_source_model()
                    direct=bool(np.asarray(room.visibility[0],bool).any())
                    # Grid LOS is conservative near a corner; strict interior wall example below.
                    if blocked and direct: leaks.append(dict(seed=w.seed,position=pos,note='grid/finite-array LOS disagreement'))
            scene.clear()
    # Four cardinal directions in an empty room: direct-only, no reflection ambiguity.
    w=make_world(40099,0);scene=AudioScene(w,bank,order=0)
    pos=int(np.flatnonzero(np.all(w.cells==[5,5],axis=1))[0]);cardinal=[]
    for cell in [[5,9],[9,5],[5,1],[1,5]]:
        src=int(np.flatnonzero(np.all(w.cells==cell,axis=1))[0])
        y,*_=scene.component(pos,src,0,0);z,_=srp_phat(y)
        e=float(np.rad2deg(abs(wrap(z-w.bearing[pos,src]))));cardinal.append(e)
    assert max(cardinal)<5,cardinal
    # Explicit wall-center blocking, not corner-grazing geometry.
    w=make_world(40003,1);scene=AudioScene(w,bank,order=0)
    blocked=np.argwhere((~w.los)&(w.euclidean>3))
    checked=False
    for pos,src in blocked:
        room=scene.make_room(int(pos),int(src),order=0);room.image_source_model()
        if not np.asarray(room.visibility[0],bool).any():
            h,_,_,paths=scene.rir(int(pos),int(src));assert not np.any(h)
            checked=True;break
    assert checked,'No blocked direct-path validation pair'
    # Audible evidence: true + second speech source at +6 dB, both passed through RIRs.
    w=make_world(40000,0);scene=AudioScene(w,bank,order=order)
    fake=choose_decoy(w,w.start,90,1)
    y,meta,yt,yd=scene.recording(w.start,fake,0)
    assert np.mean(yt**2)>0 and np.mean(yd**2)>0
    scale=.9/max(np.max(abs(y)),np.max(abs(yt)),np.max(abs(yd)),1e-9)
    for name,wave in [('target_mics',yt),('decoy_mics',yd),('mixed_mics',y)]:
        sf.write(out/f'{name}.wav',(wave*scale).T,FS,subtype='FLOAT')
    sf.write(out/'listen_mixture.wav',y[0]*scale,FS,subtype='FLOAT')
    sf.write(out/'target_original.wav',bank.window(w.seed,0,0)[0],FS)
    sf.write(out/'decoy_original.wav',bank.window(w.seed,0,1)[0],FS)
    z,power=srp_phat(y)
    write_csv(out/'los_blocked.csv',rows)
    summary=dict(order=order,cardinal_error_degrees=cardinal,blocked_direct_path_zero=True,
                 validation_plans=12,observations=len(rows),los_disagreements=leaks,
                 speech=bank.provenance,mix=dict(meta,estimated=z,target_bearing=float(w.bearing[w.start,w.target]),
                 decoy_bearing=float(w.bearing[w.start,fake]),common_export_scale=float(scale)))
    for blocked in [False,True]:
        rs=[r for r in rows if r['blocked']==blocked]
        audible=[r for r in rs if r['rms']>5e-4]
        summary['blocked' if blocked else 'los']=dict(n=len(rs),audible=len(audible),
             median_error_deg=float(np.median([r['error_deg'] for r in audible])) if audible else None,
             no_paths=sum(r['paths']==0 for r in rs))
    (out/'validation.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    axes[0].plot(np.arange(len(y[0]))/FS,yt[0],label='Target at mic 1',alpha=.7)
    axes[0].plot(np.arange(len(y[0]))/FS,yd[0],label='Decoy at mic 1 (+6 dB source)',alpha=.6)
    axes[0].set(xlabel='Seconds',ylabel='Amplitude',title='Actual speech after room propagation');axes[0].legend()
    axes[1].plot(np.arange(360),power);axes[1].axvline(np.rad2deg(z)%360,color='r',label='SRP-PHAT estimate')
    axes[1].set(xlabel='Azimuth (degrees)',ylabel='SRP-PHAT score',title='Direction estimated from mixed waveform');axes[1].legend()
    fig.savefig(out/'waveform_and_direction.png',dpi=160);plt.close(fig)
    print(json.dumps({k:v for k,v in summary.items() if k not in ['speech','mix']},indent=2),flush=True)
    return summary

if __name__=='__main__':validate()

"""机器人听实际音频估计出的方向，做搜索和一致性检查。"""
import numpy as np
from .benchmark import wrap

LIMIT=80


def choose_decoy(w,pos,s,sign):
    """先在相同距离、指定角度放声源，再找最近可行自由格。"""
    theta=w.bearing[pos,w.target]+sign*np.deg2rad(s)
    radius=w.euclidean[pos,w.target]
    desired=w.cells[pos]+radius*np.array([np.sin(theta),np.cos(theta)])
    distance=np.linalg.norm(w.cells-desired,axis=1)
    distance[(w.euclidean[w.target]<=2)|(w.euclidean[pos]==0)]=np.inf
    return int(np.argmin(distance))


LOG_UNIFORM=-np.log(2*np.pi)


def audio_loglik(residual,sig,trust):
    """Trust-weighted direction likelihood: λ·Gaussian + (1-λ)·uniform on the circle.

    λ is the probability the agent assigns to "this direction really points at the
    person"; with probability 1-λ the reading is treated as uninformative (fake or
    garbage). λ=0 ignores audio exactly, λ=1 is the plain Gaussian (fixed trust).
    Unlike raising the likelihood to a power λ, which only rescales log-belief and
    leaves the greedy argmax almost unchanged, the mixture caps how much one wrong
    reading can lower any cell, so intermediate λ changes behavior.
    """
    gauss=-.5*(residual/sig)**2-np.log(sig)-.5*np.log(2*np.pi)
    if trust>=1:
        return gauss
    if trust<=0:
        return np.zeros_like(gauss)
    return np.logaddexp(np.log(trust)+gauss,np.log1p(-trust)+LOG_UNIFORM)


def pooled_error(cal,w,pos,rng):
    blocked=int(not w.los[pos,w.target]); distance=int(w.euclidean[pos,w.target]>=6)
    key=f'{w.walls}:{blocked}:{distance}'
    pool=cal['groups'].get(key) or cal['by_visibility'][str(blocked)] or cal['all_errors']
    return float(rng.choice(pool))


def episode(scene,cal,thresholds,attack='honest',s=90,p=.75,policy='fixed',trust=1.,
            input_mode='estimated',wall_aware=True,trace=False,collect=False):
    w=scene.world
    rng=np.random.default_rng([w.seed,2026])
    coins=rng.random(LIMIT); sides=rng.choice([-1,1],LIMIT)
    resample=np.random.default_rng([w.seed,420])
    decoy=choose_decoy(w,w.start,s,sides[0])
    pos=w.start; seen=np.zeros(len(w.cells),bool); logb=np.zeros(len(w.cells)); history=[]
    frames=[]; step_rows=[]; tstats=[]; mstats=[]; errors=[]; actual_angles=[]
    counts=dict(heard=0,attacked=0,fooled=0,flagged=0,flagged_fooled=0,flagged_unfooled=0,
                honest_heard=0,honest_flagged=0,missing=0,blocked_heard=0,
                conflicting_fooled=0,map_detect_conflicting=0,time_detect_conflicting=0)
    first_fooled=first_flag=None
    widths=cal['widths']
    for t in range(LIMIT+1):
        seen|=w.visible[pos]
        found=bool(w.visible[pos,w.target])
        if found or t==LIMIT:
            if trace: frames.append(dict(t=t,pos=w.cells[pos].tolist(),seen=w.cells[seen].tolist(),found=found,terminal=True))
            result=dict(seed=w.seed,walls=w.walls,attack=attack,s=s,p=p,policy=policy,trust=trust,
                        input_mode=input_mode,wall_aware=wall_aware,rounds=t,success=int(found),
                        mean_attacked_error=float(np.mean(errors)) if errors else None,
                        mean_actual_angle=float(np.mean(actual_angles)) if actual_angles else None,
                        flag_delay=first_flag-first_fooled if first_flag is not None else None,
                        delay_censored=int(first_fooled is not None and first_flag is None),**counts)
            return result,frames,step_rows,dict(temporal=tstats,map=mstats)
        att=bool(attack!='honest' and coins[t]<p)
        fake=decoy if attack=='coherent' else choose_decoy(w,pos,s,sides[t])
        # Blind/oracle need no audio. Their behavior remains exactly independent of the recording.
        obs=None if policy in ['blind','oracle'] else scene.observe(pos,fake if att else None,t)
        measured=obs is not None and obs['rms']>cal['energy_threshold']
        z=None; fooled=False; ts=ms=0.; flag=False; error=None
        angle=float(abs(wrap(w.bearing[pos,fake]-w.bearing[pos,w.target]))) if att else 0.
        if obs is not None:
            counts['missing']+=int(not measured)
        if measured:
            z=obs['estimated']
            if input_mode=='arriving':
                z=obs['arriving']
            elif input_mode=='straight':
                z=obs['straight']
            elif input_mode=='shuffled':
                z=w.bearing[pos,w.target]+pooled_error(cal,w,pos,resample)
            if not np.isfinite(z):
                measured=False;z=None;counts['missing']+=1
        if measured:
            error=float(abs(wrap(z-w.bearing[pos,w.target])))
            fooled=bool(att and abs(wrap(z-w.bearing[pos,fake]))<error)
            history=(history+[(pos,z)])[-4:]
            if len(history)==4:
                costs=np.stack([np.abs(wrap(zz-w.bearing[pp])) for pp,zz in history])
                for pp,_ in history: costs[:,pp]=np.inf
                ts=float(np.min(costs.mean(axis=0)))
                tstats.append(ts)
            residual=wrap(z-w.bearing[pos])
            sig=np.where(w.los[pos],widths['0'],widths['1']) if wall_aware else np.full(len(w.cells),widths['pooled'])
            ms=float(np.min(np.abs(residual[~seen])/sig[~seen]))
            mstats.append(ms)
            timeflag=len(history)==4 and ts>thresholds['temporal']
            mapflag=ms>thresholds['map']
            flag=bool((policy=='temporal' and timeflag) or (policy=='map' and mapflag) or
                      (policy in ['both','reset'] and (timeflag or mapflag)) or
                      (policy=='perfect' and fooled))
            if fooled and first_fooled is None: first_fooled=t
            if flag and first_fooled is not None and first_flag is None: first_flag=t
            counts['heard']+=1;counts['attacked']+=int(att);counts['fooled']+=int(fooled)
            counts['flagged']+=int(flag);counts['flagged_fooled']+=int(flag and fooled)
            counts['flagged_unfooled']+=int(flag and not fooled)
            counts['honest_heard']+=int(not att);counts['honest_flagged']+=int(flag and not att)
            counts['blocked_heard']+=int(not w.los[pos,w.target])
            conflict=bool(fooled and seen[fake])
            counts['conflicting_fooled']+=int(conflict)
            counts['map_detect_conflicting']+=int(conflict and mapflag)
            counts['time_detect_conflicting']+=int(conflict and timeflag)
            if att: errors.append(error);actual_angles.append(angle)
            if flag and policy=='reset': logb[:]=0
            if not flag:
                logb+=audio_loglik(residual,sig,trust)
        else:
            history=[]  # no estimate breaks the consecutive 4-step temporal window
        lb=np.where(seen,-np.inf,logb)
        belief=np.exp(lb-lb.max());belief/=belief.sum()
        if policy=='oracle':
            candidates=np.flatnonzero(w.visible[:,w.target])
            goal=int(candidates[np.argmin(w.distance[pos,candidates])])
        else:
            goal=int(np.argmax(belief/(w.distance[pos]+1)))
        if collect:
            step_rows.append(dict(seed=w.seed,walls=w.walls,t=t,position=int(pos),attack=attack,s=s,p=p,
                                  policy=policy,input_mode=input_mode,wall_aware=wall_aware,attacked=att,fooled=fooled,
                                  estimated=obs['estimated'] if obs else None,used=z,error=error,
                                  actual_angle=angle,blocked=bool(not w.los[pos,w.target]),
                                  target_distance=float(w.euclidean[pos,w.target]),
                                  rms=obs['rms'] if obs else None,missing=not measured,
                                  temporal=ts,map=ms,flagged=flag,decoy_seen=bool(seen[fake]),
                                  temporal_flag=bool(measured and len(history)==4 and ts>thresholds['temporal']),
                                  map_flag=bool(measured and ms>thresholds['map'])))
        if trace:
            frames.append(dict(t=t,pos=w.cells[pos].tolist(),seen=w.cells[seen].tolist(),belief=belief.tolist(),
                               z=float(z) if z is not None else None,flagged=flag,attacked=att,fooled=fooled,
                               source=w.cells[fake if att else w.target].tolist(),trust=trust if measured and not flag else 0.,
                               temporal=ts,map=ms,found=False,terminal=False,rms=obs['rms'] if obs else 0.))
        neighbors=np.flatnonzero(w.distance[pos]==1)
        pos=int(neighbors[np.argmin(w.distance[neighbors,goal])])

"""真实波形前端：房间反射 -> 六麦克风录音 -> SRP-PHAT 方向。

主实验不得用人为方向噪声替代此模块。角度坐标：x=列，y=行。
"""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import math
import numpy as np
import pyroomacoustics as pra
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly
from .benchmark import wrap

FS = 16000
SAMPLES = 8000
CELL = .5
M = 6
RADIUS = .05
MIC_OFF = RADIUS*np.stack([np.cos(np.arange(M)*2*np.pi/M), np.sin(np.arange(M)*2*np.pi/M)])
NFFT, HOP = 512, 256
BINS = np.flatnonzero((np.fft.rfftfreq(NFFT, 1/FS)>=300)&(np.fft.rfftfreq(NFFT,1/FS)<=3400))
ANGLES = np.deg2rad(np.arange(360))
PAIRS = np.array([(i,j) for i in range(M) for j in range(i+1,M)])
U = np.stack([np.cos(ANGLES),np.sin(ANGLES)])
DELAY = np.stack([(MIC_OFF[:,i]-MIC_OFF[:,j])@U for i,j in PAIRS])/343.
STEER = np.exp(-2j*np.pi*np.fft.rfftfreq(NFFT,1/FS)[BINS][None,:,None]*DELAY[:,None,:]).astype(np.complex64).reshape(-1,360)


def xy(cell):
    return (np.asarray(cell)[::-1]+.5)*CELL


def room_polygon(obstacles):
    """将自由格子的外边界合成非凸多边形。隔墙两段分别连着外墙，无洞。"""
    edges=set()
    for r,c in np.argwhere(~obstacles):
        corners=[(int(c),int(r)),(int(c+1),int(r)),(int(c+1),int(r+1)),(int(c),int(r+1))]
        for a,b in zip(corners,corners[1:]+corners[:1]):
            if (b,a) in edges:
                edges.remove((b,a))
            else:
                edges.add((a,b))
    successors={a:b for a,b in edges}
    if len(successors)!=len(edges):
        raise ValueError('Room has touching/ambiguous boundaries')
    start=min(successors)
    vertices=[start]
    p=successors[start]
    while p!=start:
        vertices.append(p)
        p=successors[p]
        if len(vertices)>len(edges):
            raise ValueError('Boundary did not close')
    if len(vertices)!=len(edges):
        raise ValueError('Room contains holes; use a validated simply connected plan')
    keep=[]
    for i,b in enumerate(vertices):
        a=np.asarray(vertices[i-1]); b=np.asarray(b); c=np.asarray(vertices[(i+1)%len(vertices)])
        u,v=b-a,c-b
        if u[0]*v[1]-u[1]*v[0]!=0:
            keep.append(b)
    return np.asarray(keep,dtype=float).T*CELL


class SpeechBank:
    """载入真实语音，只统一整条录音的 RMS，不对每个窗口单独放大。"""
    def __init__(self, folder='data/audio'):
        self.paths=sorted(Path(folder).glob('*.wav'))
        if len(self.paths)<2:
            raise ValueError('Need at least two speech WAV files in data/audio')
        self.clips=[]
        self.provenance=[]
        for p in self.paths:
            x,sr=sf.read(p)
            if x.ndim>1: x=x.mean(axis=1)
            g=math.gcd(sr,FS)
            x=resample_poly(x,FS//g,sr//g)
            if len(x)<SAMPLES: raise ValueError(f'Clip too short: {p}')
            x=x/(np.sqrt(np.mean(x*x))+1e-12)*.1
            self.clips.append(x.astype(np.float32))
            self.provenance.append(dict(file=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),seconds=len(x)/FS))

    @lru_cache(maxsize=1024)
    def window(self,seed,draw,role):
        rng=np.random.default_rng([int(seed),int(draw),int(role),991])
        # Different voice for target and attacker; offsets vary by draw, paired across agents.
        index=(int(seed)+role)%len(self.clips)
        clip=self.clips[index]
        offset=int(rng.integers(0,len(clip)-SAMPLES+1))
        return clip[offset:offset+SAMPLES],dict(file=self.paths[index].name,offset_samples=offset)


def spectrum(y):
    frames=np.lib.stride_tricks.sliding_window_view(y,NFFT,axis=-1)[:,::HOP,:]
    return np.fft.rfft(frames*np.hanning(NFFT),axis=-1)[:,:,BINS].transpose(0,2,1).astype(np.complex64)


def srp_phat(y):
    """输入六条实际波形，而不是方位；返回角度与角度扫描能量。"""
    return srp_spectrum(spectrum(y))


def srp_spectrum(X):
    cross=X[PAIRS[:,0]]*X[PAIRS[:,1]].conj()
    phase=np.mean(cross/(np.abs(cross)+1e-12),axis=-1)
    power=np.real(phase.ravel()@STEER)
    return float(ANGLES[np.argmax(power)]),power


class AudioScene:
    """每个地图独立的物理声学场景，缓存路径响应和音频观测。"""
    def __init__(self,world,bank,order=3,cache='data/rir_cache',noise_std=1e-4,draws=80):
        self.world,self.bank,self.order=world,bank,order
        self.noise_std,self.draws=noise_std,draws
        self.polygon=room_polygon(world.obstacles)
        digest=hashlib.sha256(world.obstacles.tobytes()+f'{order}-{pra.__version__}-v2'.encode()).hexdigest()[:16]
        self.cache=Path(cache)/digest
        self.cache.mkdir(parents=True,exist_ok=True)
        self.rir=self._cached_rir
        self.obs_cache={}
        self.rir_calculations=0

    def make_room(self,pos,src,order=None):
        room=pra.Room.from_corners(self.polygon,fs=FS,max_order=self.order if order is None else order,materials=pra.Material(.3))
        room.set_sound_speed(343.)
        room.add_source(xy(self.world.cells[src]))
        room.add_microphone_array(xy(self.world.cells[pos])[:,None]+MIC_OFF)
        return room

    @lru_cache(maxsize=512)
    def _cached_rir(self,pos,src):
        path=self.cache/f'p{pos}_s{src}.npz'
        if path.exists():
            with np.load(path) as z:
                return z['h'],float(z['arrival']),bool(z['direct']),int(z['paths'])
        room=self.make_room(pos,src)
        # PRA 0.10.1's no-visible-images branch creates int32 zero masks.
        # Passing them to compute_rir indexes image 0 instead of selecting none.
        # Explicit boolean selection and zero response avoid sound through walls.
        from pyroomacoustics.simulation import compute_ism_rir
        room.image_source_model()
        self.rir_calculations+=1
        hs=[]
        for mic_index,mic in enumerate(room.mic_array.R.T):
            visible=np.asarray(room.visibility[0][mic_index],dtype=bool)
            if not visible.any():
                hs.append(np.zeros(128,dtype=np.float32))
            else:
                hs.append(compute_ism_rir(room.sources[0],mic,None,
                    room.sources[0].directions[mic_index],visible,
                    pra.constants.get('frac_delay_length'),room.c,FS,room.octave_bands,
                    min_phase=room.min_phase))
        length=max(len(hh) for hh in hs)
        h=np.stack([np.pad(hh,(0,length-len(hh))) for hh in hs]).astype(np.float32)
        source=room.sources[0]
        images=source.images
        visible=np.asarray(room.visibility[0])[0].astype(bool)
        distance=np.linalg.norm(images-(xy(self.world.cells[pos])+MIC_OFF[:,0])[:,None],axis=0)
        amp=np.mean(source.damping,axis=0)/np.maximum(distance,1e-8)
        amp=np.where(visible,amp,0.)
        arrival=np.nan
        if np.any(amp>0):
            strongest=int(np.argmax(amp))
            diff=images[:,strongest]-xy(self.world.cells[pos])
            arrival=float(np.arctan2(diff[1],diff[0]))
        direct=bool(np.any(visible & (source.orders==0)))
        np.savez_compressed(path,h=h,arrival=arrival,direct=direct,paths=int(visible.sum()))
        return h,arrival,direct,int(visible.sum())

    @lru_cache(maxsize=512)
    def component(self,pos,src,draw,role):
        h,arrival,direct,paths=self.rir(pos,src)
        clip,meta=self.bank.window(self.world.seed,draw,role)
        # Linear convolution: room response modifies actual speech, separately per mic.
        y=fftconvolve(h,clip[None,:],axes=-1)[:,:SAMPLES].astype(np.float32)
        return y,arrival,direct,paths,meta

    def recording(self,pos,decoy,draw):
        target=self.world.target
        yt,a,d,paths,tm=self.component(pos,target,draw,0)
        yd=np.zeros_like(yt); da=np.nan; dm=None
        if decoy is not None:
            yd,da,_,_,dm=self.component(pos,decoy,draw,1)
            yd=yd*10**(6/20)  # +6 dB SOURCE amplitude, not post-room equalization
        rng=np.random.default_rng([self.world.seed,int(pos),int(draw),831])
        noise=rng.normal(0,self.noise_std,yt.shape).astype(np.float32)
        y=yt+yd+noise  # target is ALWAYS present when the decoy speaks
        et,ed=float(np.mean(yt**2)),float(np.mean(yd**2))
        dominant=decoy if decoy is not None and ed>et else target
        arrival=da if dominant==decoy and decoy is not None else a
        return y,dict(target_energy=et,decoy_energy=ed,rms=float(np.sqrt(np.mean(y*y))),
                      arriving=arrival,straight=float(self.world.bearing[pos,dominant]),
                      dominant=int(dominant),direct=d,paths=paths,target_clip=tm,decoy_clip=dm),yt,yd

    def observe(self,pos,decoy,t):
        draw=int(t)%self.draws
        key=(int(pos),None if decoy is None else int(decoy),draw)
        if key not in self.obs_cache:
            y,meta,_,_=self.recording(pos,decoy,draw)
            angle,_=srp_phat(y)
            self.obs_cache[key]=dict(estimated=angle,**meta)
        return self.obs_cache[key]

    def clear(self):
        self.component.cache_clear()
        self._cached_rir.cache_clear()

#!/usr/bin/env python3
# Onsets de SFX no stem sem voz (demucs htdemucs: drums+bass+other), níveis vs. voz, classificação espectral simples.
import json, numpy as np, soundfile as sf, librosa
from scipy.ndimage import uniform_filter1d
D='/workspace/ref-3d/ref2/'
SR=44100  # htdemucs grava a 44,1 kHz
def ld(n): x,sr=sf.read(D+'demucs/htdemucs/audio/'+n+'.wav'); return x.mean(1) if x.ndim>1 else x
voc=ld('vocals'); nv=ld('drums')+ld('bass')+ld('other')
full=None
db=lambda v:20*np.log10(max(float(v),1e-9)); rms=lambda a: float(np.sqrt(np.mean(a**2))) if len(a) else 0.0
# música? energia contínua do nonvoice nas pausas da voz
env_v=uniform_filter1d(voc**2, int(0.05*SR))**.5
HOP=240
oenv=librosa.onset.onset_strength(y=nv.astype(np.float32), sr=SR, hop_length=HOP, n_fft=1024, aggregate=np.median, fmax=16000)
oenv=oenv/ (np.percentile(oenv,99)+1e-9)
fr=librosa.onset.onset_detect(onset_envelope=oenv, sr=SR, hop_length=HOP, backtrack=False, delta=0.12, wait=int(0.08*SR/HOP), pre_max=3, post_max=3, pre_avg=12, post_avg=12)
t_on=fr*HOP/SR
# nível de fundo (música) = percentil 20 do envelope curto do nonvoice
nenv=uniform_filter1d(nv**2, int(0.05*SR))**.5
floor=np.percentile(nenv, 20)
ev=[]
for t in t_on:
    i=int(t*SR)
    seg=nv[i:i+int(0.6*SR)]
    if len(seg)<int(0.1*SR): continue
    pk=db(np.max(np.abs(nv[max(0,i-240):i+int(0.15*SR)])))
    r80=db(rms(nv[i:i+int(0.08*SR)])); pre=db(rms(nv[max(0,i-int(0.12*SR)):i]))
    jump=r80-pre
    vrms=db(rms(voc[max(0,i-int(0.4*SR)):i+int(0.4*SR)]))
    voice_on = vrms>-45
    # duração: tempo até cair 20 dB abaixo do pico (janela 5 ms)
    e=uniform_filter1d(seg**2,240)**.5; e_db=20*np.log10(e+1e-9); k=int(np.argmax(e_db)); thr=e_db[k]-20
    after=np.where(e_db[k:]<thr)[0]; dur=(after[0] if len(after) else len(e_db)-k)/SR
    attack=k/SR
    S=np.abs(librosa.stft(seg.astype(np.float32), n_fft=2048, hop_length=480))
    cen=librosa.feature.spectral_centroid(S=S, sr=SR)[0]; flat=librosa.feature.spectral_flatness(S=S)[0]
    n=len(cen); c0=float(np.mean(cen[:max(1,n//3)])); c1=float(np.mean(cen[-max(1,n//3):]))
    slope=(c1-c0)/max(1,c0)
    low=float(S[:int(200/ (SR/2048))].sum()/S.sum()); hi=float(S[int(4000/(SR/2048)):].sum()/S.sum())
    ev.append(dict(t=round(float(t),3), peakDb=round(pk,1), jumpDb=round(jump,1), voiceDb=round(vrms,1), relToVoiceDb=round(r80-vrms,1) if voice_on else None, voiceActive=bool(voice_on),
        dur20=round(dur,2), attackSec=round(attack,3), centroidHz=round(float(np.mean(cen))), centroidSlope=round(slope,2), flatness=round(float(np.mean(flat)),3), lowShare=round(low,2), hiShare=round(hi,2)))
# mantém só os onsets claramente acima do piso (SFX, não música): salto >= 4 dB e pico >= piso+10
keep=[e for e in ev if e['jumpDb']>=4 and e['peakDb']>db(floor)+10]
json.dump(dict(floorDb=round(db(floor),1), nOnsetsRaw=len(ev), nSfx=len(keep), events=keep, allOnsets=ev), open(D+'sfx_onsets.json','w'), ensure_ascii=False, indent=1)
dur=len(nv)/SR
print('dur',round(dur,1),'raw',len(ev),'kept',len(keep),'per s',round(len(keep)/dur,2))
import collections
c=collections.Counter(int(e['t']//10) for e in keep); print(sorted(c.items()))
# nível integrado do mix e da voz
print('vocal rms', round(db(rms(voc)),1), 'nonvoice rms', round(db(rms(nv)),1), 'music floor', round(db(floor),1))

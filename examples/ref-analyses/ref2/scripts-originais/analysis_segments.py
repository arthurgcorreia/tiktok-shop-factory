#!/usr/bin/env python3
# Segmenta os SFX no stem sem voz (envelope), classifica pelo espectro/forma e mede nível vs. voz.
import json, numpy as np, soundfile as sf, librosa
from scipy.ndimage import uniform_filter1d
D='/workspace/ref-3d/ref2/'; SR=44100
ld=lambda n: sf.read(D+'demucs/htdemucs/audio/'+n+'.wav')[0].mean(1)
voc=ld('vocals'); nv=ld('drums')+ld('bass')+ld('other')
db=lambda v:20*np.log10(max(float(v),1e-9)); rms=lambda a: float(np.sqrt(np.mean(a**2))) if len(a) else 0.0
HOP=int(0.005*SR)
env=np.sqrt(uniform_filter1d(nv**2,int(0.012*SR)))[::HOP]; edb=20*np.log10(env+1e-9)
floor=np.percentile(edb,20); THR=floor+9
act=edb>THR
# fecha buracos < 60 ms, descarta < 40 ms
segs=[]; i=0; n=len(act)
while i<n:
    if act[i]:
        j=i
        while j<n and act[j]: j+=1
        segs.append([i,j]); i=j
    else: i+=1
mg=[]
for s in segs:
    if mg and (s[0]-mg[-1][1])*0.005<0.06: mg[-1][1]=s[1]
    else: mg.append(s)
segs=[s for s in mg if (s[1]-s[0])*0.005>=0.04]
flux=librosa.onset.onset_strength(y=nv.astype(np.float32),sr=SR,hop_length=HOP,n_fft=1024,fmax=16000); flux=flux/(np.percentile(flux,99)+1e-9)
out=[]
for a,b in segs:
    t0,t1=a*0.005,b*0.005; i0,i1=int(t0*SR),int(t1*SR); x=nv[i0:i1]
    seg_db=edb[a:b]; k=int(np.argmax(seg_db)); tp=(a+k)*0.005; pk=float(seg_db[k])
    dur=t1-t0; att=tp-t0
    S=np.abs(librosa.stft(x.astype(np.float32),n_fft=2048,hop_length=512)) if len(x)>2048 else np.abs(librosa.stft(np.pad(x,(0,2048)).astype(np.float32),n_fft=2048,hop_length=512))
    freqs=librosa.fft_frequencies(sr=SR,n_fft=2048); P=S.sum(1)
    cen=float((P*freqs).sum()/(P.sum()+1e-9)); flat=float(np.mean(librosa.feature.spectral_flatness(S=S)))
    low=float(P[freqs<250].sum()/(P.sum()+1e-9)); hi=float(P[freqs>5000].sum()/(P.sum()+1e-9))
    pkcrest=float(P.max()/(np.median(P)+1e-9))
    cs=librosa.feature.spectral_centroid(S=S,sr=SR)[0]; slope=float((np.mean(cs[-max(1,len(cs)//3):])-np.mean(cs[:max(1,len(cs)//3)]))/(np.mean(cs[:max(1,len(cs)//3)])+1e-9))
    # sub-onsets: picos de flux dentro do segmento
    fl=flux[a:b]; pk_idx=[q for q in range(1,len(fl)-1) if fl[q]>fl[q-1] and fl[q]>=fl[q+1] and fl[q]>0.35]
    sub=[]; last=-1
    for q in pk_idx:
        if last<0 or (q-last)*0.005>=0.07: sub.append(round((a+q)*0.005,3)); last=q
    vi=slice(max(0,int((t0-0.3)*SR)),int((t1+0.3)*SR)); vdb=db(rms(voc[vi])); vact=vdb>-40
    # nível relativo à voz: pico (RMS 50ms) do SFX vs RMS da voz nos 0,8 s em torno (se houver fala), senão vs. voz mediana do vídeo
    out.append(dict(start=round(t0,3),peakT=round(tp,3),end=round(t1,3),dur=round(dur,3),attack=round(att,3),peakDb=round(pk,1),
        voiceDb=round(vdb,1),voiceActive=bool(vact),relVoiceDb=round(pk-vdb,1) if vact else None,centroid=round(cen),flat=round(flat,4),low=round(low,2),hi=round(hi,2),
        crest=round(pkcrest,1),slope=round(slope,2),subOnsets=sub))
vm=np.median([e['voiceDb'] for e in out if e['voiceActive']])
json.dump(dict(floorDb=round(float(floor),1),thrDb=round(float(THR),1),n=len(out),segments=out),open(D+'sfx_segments.json','w'),ensure_ascii=False,indent=1)
print('floor',round(floor,1),'n',len(out),'voice median',round(vm,1))
for e in out: print(e['start'],e['dur'],e['attack'],e['peakDb'],e['relVoiceDb'],e['centroid'],e['flat'],e['crest'],e['low'],e['hi'],e['slope'],len(e['subOnsets']))

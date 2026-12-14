#!/usr/bin/env python3
import json, numpy as np, soundfile as sf, pyloudnorm as pyln, librosa
D='/workspace/ref-3d/ref2/'; SR=44100
seg=[s for s in json.load(open(D+'sfx_segments.json'))['segments'] if s['peakDb']>=-36]
vis=json.load(open(D+'visual_events.json')); m=json.load(open(D+'motion.json'))['rows']
t=np.array([r['t'] for r in m]); div=np.array([r['div'] for r in m]); diff=np.array([r['diff'] for r in m])
dur=67.08
st=[s['start'] for s in seg]
onsets=sorted(set(round(x,2) for s in seg for x in (s['subOnsets'] or [s['start']])))
# dedupe <70 ms
o2=[]; 
for x in onsets:
    if not o2 or x-o2[-1]>=0.07: o2.append(x)
def per10(xs): 
    import collections; c=collections.Counter(int(x//10) for x in xs); return [c.get(i,0) for i in range(7)]
gaps=np.diff(st)
print('segments',len(seg),'per s',round(len(seg)/dur,2),'per10',per10(st),'max in any 10s window',max(sum(1 for y in st if x<=y<x+10) for x in st))
print('onsets',len(o2),'per s',round(len(o2)/dur,2),'per10',per10(o2),'max 10s',max(sum(1 for y in o2 if x<=y<x+10) for x in o2))
print('segment start gaps: min %.2f p10 %.2f median %.2f'%(gaps.min(),np.percentile(gaps,10),np.median(gaps)), 'gaps<0.25:',int((gaps<0.25).sum()),'gaps<0.5:',int((gaps<0.5).sum()))
og=np.diff(o2); print('onset gaps min %.2f p10 %.2f median %.2f; <0.25: %d'%(og.min(),np.percentile(og,10),np.median(og),int((og<0.25).sum())))
# cobertura de eventos visuais
cuts=vis['cuts']; strongZ=[z for z in vis['zoomIn']+vis['zoomOut'] if z[3]>0.4]
def near(x,ss,w=0.3): 
    d=[(s-x) for s in ss]; i=int(np.argmin(np.abs(d))); return d[i] if abs(d[i])<=w else None
print('cuts',len(cuts)); 
cl=[near(c,st,0.4) for c in cuts]; print(' cuts with SFX +-0.4s:',sum(x is not None for x in cl),'/',len(cuts),'lags(sfx-cut):',[None if x is None else round(x,2) for x in cl])
zl=[near(z[0],st,0.4) for z in strongZ]; print(' strong zooms (|div|max>0.4)',len(strongZ),'with SFX +-0.4:',sum(x is not None for x in zl),'lags(sfx-zoomstart)',[None if x is None else round(x,2) for x in zl])
print(' lags median cuts',np.median([x for x in cl if x is not None]) if any(x is not None for x in cl) else None,' zooms',np.median([x for x in zl if x is not None]) if any(x is not None for x in zl) else None)
# níveis
rel=[s['relVoiceDb'] for s in seg if s['relVoiceDb'] is not None]; pk=[s['peakDb'] for s in seg]
print('relVoice(peak12ms - voice rms) mean %.1f median %.1f min %.1f max %.1f'%(np.mean(rel),np.median(rel),min(rel),max(rel)))
big=[s['relVoiceDb'] for s in seg if s['relVoiceDb'] is not None and s['dur']>=0.3]; sm=[s['relVoiceDb'] for s in seg if s['relVoiceDb'] is not None and s['dur']<0.3]
print(' long(>=0.3s) n=%d median %.1f ; short n=%d median %.1f'%(len(big),np.median(big),len(sm),np.median(sm)))
# LUFS
mt=pyln.Meter(SR)
voc=sf.read(D+'demucs/htdemucs/audio/vocals.wav')[0]; nv=sum(sf.read(D+'demucs/htdemucs/audio/%s.wav'%n)[0] for n in ['drums','bass','other'])
lv=mt.integrated_loudness(voc); ln=mt.integrated_loudness(nv); print('LUFS voz %.1f  sem-voz %.1f  diferença %.1f dB'%(lv,ln,ln-lv))
# SFX durante fala vs pausa
sp=[s for s in seg if s['voiceActive']]; print('SFX com voz ativa:',len(sp),'/',len(seg))
# duração total coberta por SFX
cov=sum(s['dur'] for s in seg); print('tempo total com SFX %.1fs = %.0f%% do vídeo'%(cov,100*cov/dur))
json.dump(dict(per10Seg=per10(st),per10On=per10(o2),onsets=o2),open(D+'sfx_stats.json','w'))

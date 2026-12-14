#!/usr/bin/env python3
# Junta SFX (segmentos reais: pico >= -36 dB) com eventos visuais (corte, zoom, mudança) e legenda falada.
import json, numpy as np
D='/workspace/ref-3d/ref2/'
seg=[s for s in json.load(open(D+'sfx_segments.json'))['segments'] if s['peakDb']>=-36]
m=json.load(open(D+'motion.json'))['rows']; t=np.array([r['t'] for r in m]); div=np.array([r['div'] for r in m]); diff=np.array([r['diff'] for r in m]); hd=np.array([r['hd'] for r in m]); mag=np.array([r['mag'] for r in m])
w=json.load(open(D+'tx/transcript.json')); w=w.get('words',w) if isinstance(w,dict) else w
cuts=[float(t[i]) for i in range(1,len(t)-1) if hd[i]>0.2 and hd[i]>=hd[i-1] and hd[i]>=hd[i+1]]
# zoom: divergência suavizada fora dos cortes
dv=np.copy(div)
for c in cuts: dv[(t>c-0.12)&(t<c+0.12)]=0
from scipy.ndimage import uniform_filter1d
ds=uniform_filter1d(dv,5)
def runs(mask,minlen=6):
    r=[];i=0
    while i<len(mask):
        if mask[i]:
            j=i
            while j<len(mask) and mask[j]: j+=1
            if j-i>=minlen: r.append((float(t[i]),float(t[j-1]),float(ds[i:j].mean()),float(np.abs(ds[i:j]).max())))
            i=j
        else: i+=1
    return r
zin=runs(ds>0.12); zout=runs(ds<-0.12)
json.dump(dict(cuts=cuts,zoomIn=zin,zoomOut=zout),open(D+'visual_events.json','w'),indent=1)
print('cuts',len(cuts),[round(c,2) for c in cuts]); print('zoomIn',len(zin),[(round(a,2),round(b,2),round(c,2)) for a,b,c,_ in zin]); print('zoomOut',len(zout),[(round(a,2),round(b,2),round(c,2)) for a,b,c,_ in zout])
rows=[]
for s in seg:
    a=s['start']; words=' '.join(x['text'] for x in w if a-0.4<=x['start']<=a+0.5)
    nc=min(cuts,key=lambda c:abs(c-a)) if cuts else None
    zi=[z for z in zin if z[0]-0.4<=a<=z[1]+0.4]; zo=[z for z in zout if z[0]-0.4<=a<=z[1]+0.4]
    rows.append(dict(sfx=s,words=words,nearestCut=None if nc is None else round(a-nc,3),zoomIn=zi[:1],zoomOut=zo[:1]))
json.dump(rows,open(D+'event_map_raw.json','w'),ensure_ascii=False,indent=1)
for r in rows:
    s=r['sfx']; print(s['start'],s['peakT'],s['dur'],s['peakDb'],s['relVoiceDb'],'cut%+.2f'%r['nearestCut'] if abs(r['nearestCut'])<0.5 else '-', 'ZI' if r['zoomIn'] else '', 'ZO' if r['zoomOut'] else '', '|',r['words'])

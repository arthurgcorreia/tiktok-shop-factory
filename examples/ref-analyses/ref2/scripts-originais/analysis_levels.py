import json, numpy as np, soundfile as sf
D='/workspace/ref-3d/ref2/'; SR=44100
seg=[s for s in json.load(open(D+'sfx_segments.json'))['segments'] if s['peakDb']>=-36]
nv=sum(sf.read(D+'demucs/htdemucs/audio/%s.wav'%n)[0].mean(1) for n in ['drums','bass','other']); v=sf.read(D+'demucs/htdemucs/audio/vocals.wav')[0].mean(1)
n=int(.02*SR); fr=lambda x:np.sqrt(np.convolve(x**2,np.ones(n)/n,'same'))
ev,vv=fr(nv),fr(v); thr=np.percentile(vv,40); vrms=20*np.log10(np.sqrt(np.mean(vv[vv>thr]**2)))
print('voz rms (fala ativa) %.1f dBFS'%vrms)
rows=[]
for s in seg:
    a,b=int(s['start']*SR),int((s['start']+s['dur'])*SR); e=ev[a:b]
    if len(e)<10: continue
    act=e>e.max()*10**(-10/20); r=20*np.log10(np.sqrt(np.mean(e[act]**2))); pk=20*np.log10(e.max())
    rows.append((s['dur'],r-vrms,pk-vrms,s['start']))
rows=np.array(rows)
for lab,m in (('curtos <0,3 s',rows[:,0]<0.3),('médios 0,3–1 s',(rows[:,0]>=0.3)&(rows[:,0]<1.0)),('longos >=1 s',rows[:,0]>=1.0)):
    r=rows[m]; print(lab,'n=%d'%len(r),'RMS ativo vs voz: mediana %.1f dB (min %.1f max %.1f)'%(np.median(r[:,1]),r[:,1].min(),r[:,1].max()),' pico vs voz rms: mediana %.1f'%np.median(r[:,2]))
print('todos RMS ativo vs voz mediana %.1f'%np.median(rows[:,1]))

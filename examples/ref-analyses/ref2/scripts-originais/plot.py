import json, numpy as np, soundfile as sf, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d
D='/workspace/ref-3d/ref2/'
nv=sum(sf.read(D+'demucs/htdemucs/audio/%s.wav'%n)[0].mean(1) for n in ['drums','bass','other']); voc=sf.read(D+'demucs/htdemucs/audio/vocals.wav')[0].mean(1); SR=44100
m=json.load(open(D+'motion.json'))['rows']; t=np.array([r['t'] for r in m]); div=np.array([r['div'] for r in m]); diff=np.array([r['diff'] for r in m]); hd=np.array([r['hd'] for r in m])
on=json.load(open(D+'sfx_onsets.json'))
for k,(a,b) in enumerate([(0,34),(33,67.2)]):
    fig,ax=plt.subplots(5,1,figsize=(22,13),sharex=True,gridspec_kw=dict(height_ratios=[1.6,1,1,1,1]))
    sl=slice(int(a*SR),int(b*SR)); x=nv[sl]
    ax[0].specgram(x,NFFT=1024,Fs=SR,noverlap=768,cmap='magma',vmin=-130); ax[0].set_ylim(0,12000); ax[0].set_ylabel('sem voz (demucs)')
    ax[0].set_xlim(0,b-a)
    ev=uniform_filter1d(nv**2,int(0.02*SR))**.5; tt=np.arange(len(ev))/SR
    ax[1].plot(tt-a,20*np.log10(ev+1e-9),lw=.6,color='k'); ax[1].plot(tt-a,20*np.log10(uniform_filter1d(voc**2,int(.05*SR))**.5+1e-9),lw=.6,color='tab:blue',alpha=.6); ax[1].set_ylim(-70,0); ax[1].set_ylabel('dB: sem voz(k) voz(azul)')
    ax[2].plot(t-a,div,lw=.7,color='tab:green'); ax[2].axhline(0,color='k',lw=.4); ax[2].set_ylabel('divergência (zoom)'); ax[2].set_ylim(-1.5,1.5)
    ax[3].plot(t-a,diff,lw=.7,color='tab:red'); ax[3].set_ylabel('diff quadro'); 
    ax[4].plot(t-a,hd,lw=.7,color='tab:purple'); ax[4].set_ylabel('hist (corte)')
    for e in on['events']:
        for q in ax: q.axvline(e['t']-a,color='cyan',lw=.8,alpha=.7)
    for q in ax: q.set_xticks(np.arange(0,b-a+.1,1)); q.grid(alpha=.2)
    ax[4].set_xticklabels([str(int(a+i)) for i in np.arange(0,b-a+.1,1)],fontsize=7)
    plt.tight_layout(); plt.savefig('/tmp/sfxwork/plot%d.png'%k,dpi=55); plt.close()
print('ok')

#!/usr/bin/env python3
# Movimento por frame: divergência do fluxo óptico (zoom in +, zoom out -), translação, magnitude, diferença de quadro, corte.
import cv2, json, numpy as np
D='/workspace/ref-3d/ref2/'
cap=cv2.VideoCapture(D+'ref.mp4'); fps=cap.get(cv2.CAP_PROP_FPS) or 30
W,H=144,256
yy,xx=np.mgrid[0:H,0:W]; rx=(xx-W/2)/(W/2); ry=(yy-H/2)/(H/2); rr=np.sqrt(rx**2+ry**2)+1e-6
prev=None; ph=None; rows=[]
i=0
while True:
    ok,f=cap.read()
    if not ok: break
    g=cv2.cvtColor(cv2.resize(f,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
    hist=cv2.calcHist([cv2.resize(f,(W,H))],[0,1,2],None,[8,8,8],[0,256]*3); hist=cv2.normalize(hist,hist).flatten()
    if prev is not None:
        fl=cv2.calcOpticalFlowFarneback(prev,g,None,0.5,3,15,3,5,1.2,0)
        u,v=fl[...,0],fl[...,1]
        div=float(np.mean((u*rx+v*ry)/rr))     # >0: conteúdo se afasta do centro (zoom in / algo cresce)
        mag=float(np.mean(np.hypot(u,v)))
        tx=float(np.mean(u)); ty=float(np.mean(v))
        diff=float(np.mean(np.abs(g.astype(float)-prev.astype(float))))
        hd=float(cv2.compareHist(ph,hist,cv2.HISTCMP_BHATTACHARYYA))
        rows.append(dict(f=i,t=round(i/fps,3),div=round(div,4),mag=round(mag,4),tx=round(tx,3),ty=round(ty,3),diff=round(diff,3),hd=round(hd,3)))
    prev=g; ph=hist; i+=1
json.dump(dict(fps=fps,frames=i,rows=rows),open(D+'motion.json','w'))
print('frames',i,'fps',fps)

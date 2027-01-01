"""prop_silhueta_contorno_v1 — comparação didática de contornos em volta de uma figura genérica.
Não representa nenhuma peça de roupa ou produto.
Variantes: contorno_amplo, contorno_proximo."""
import math
import bpy
import clay3d as C
from foto_aniversario_v1 import empty, box, ball, text, build_photo_room

VARIANTS={"contorno_amplo":dict(color=(.95,.39,.25)),"contorno_proximo":dict(color=(.10,.57,.53))}

def smooth(x):
 x=max(0.,min(1.,x))
 return x*x*x*(x*(x*6-15)+10)

def key(o,path,f,v):
 setattr(o,path,v);o.keyframe_insert(path,frame=f)

def build_silhouette_contour(variant="contorno_amplo",frames=150,first=(5,70),second=None):
 v=VARIANTS[variant]
 build_photo_room("festa_azul",simple=True)
 cream=C.clay("silhueta_painel",(.99,.94,.83),rough=.9)
 blue=C.clay("silhueta_figura",(.20,.43,.76),rough=.85)
 blue2=C.clay("silhueta_figura_clara",(.31,.55,.86),rough=.85)
 col=C.clay("silhueta_contorno",v["color"],rough=.8)
 ink=C.clay("silhueta_tinta",(.19,.16,.29),rough=.85)
 gold=C.clay("silhueta_linha",(.98,.68,.18),rough=.85)

 box("painel_explicativo",(0,1.1,2.35),(1.65,.12,2.42),cream,.15)
 box("base_explicativa",(0,1.0,.12),(1.30,.55,.12),blue,.06)

 # Figura humana abstrata e simétrica; não é uma peça de roupa.
 root=empty("explainer_Contorno",(0,.35,.25))
 root.scale=(1,1,.94)
 head=ball("silhueta_cabeca",(0,0,3.48),(.38,.20,.43),blue2,32);head.parent=root
 neck=C.cylinder((0,0,2.99),r=.15,depth=.25,mat=blue,sub=0,verts=24);neck.parent=root
 profile=[(-.27,.45),(.27,.45),(.43,1.55),(.60,2.55),(.55,2.85),(.25,2.98),(-.25,2.98),(-.55,2.85),(-.60,2.55),(-.43,1.55)]
 # Corpo arredondado por elipsoides.
 torso=ball("silhueta_tronco",(0,0,2.22),(.57,.22,.83),blue,32);torso.parent=root
 waist=ball("silhueta_quadril",(0,0,1.52),(.43,.21,.48),blue,32);waist.parent=root
 for s in (-1,1):
  leg=C.fiber_tube([(s*.22,0,1.40),(s*.24,0,.75),(s*.25,0,.12)],radius=.16,mat=blue,name="silhueta_perna");leg.parent=root
  arm=C.fiber_tube([(s*.30,0,2.68),(s*.60,0,2.12),(s*.73,0,1.55)],radius=.13,mat=blue2,name="silhueta_braco");arm.parent=root

 wide=[(-1.16,1.12),(1.16,1.12),(1.16,3.02),(-1.16,3.02)]
 # Curva fechada com interpolação por pontos.
 def rounded_rect(hw,hh,z,r,n=12):
  pts=[]
  for cx,cz,a0 in [(hw-r,z+hh-r,0),(-hw+r,z+hh-r,90),(-hw+r,z-hh+r,180),(hw-r,z-hh+r,270)]:
   for j in range(n):
    a=math.radians(a0+90*j/(n-1))
    pts.append((cx+r*math.cos(a),cz+r*math.sin(a)))
  return pts

 def close_shape(n=48):
  pts=[]
  for i in range(n):
   a=2*math.pi*i/n
   # começa à direita; alinha aproximadamente com os cantos.
   ca,sa=math.cos(a),math.sin(a)
   x=.68*math.copysign(abs(ca)**.75,ca)
   z=1.98+.90*math.copysign(abs(sa)**.65,sa)
   if sa<0:
    x*=1-.20*(-sa)
   pts.append((x,z))
  return pts

 def wide_shape(n=48):
  pts=[]
  for i in range(n):
   a=2*math.pi*i/n
   ca,sa=math.cos(a),math.sin(a)
   x=1.22*math.copysign(abs(ca)**.25,ca)
   z=1.98+.90*math.copysign(abs(sa)**.25,sa)
   pts.append((x,z))
  return pts

 A=wide_shape();B=close_shape()
 cu=bpy.data.curves.new("contorno_explicativo","CURVE");cu.dimensions="3D"
 cu.bevel_depth=.055;cu.bevel_resolution=3;cu.use_fill_caps=True
 sp=cu.splines.new("POLY");sp.points.add(len(A)-1);sp.use_cyclic_u=True
 o=bpy.data.objects.new("contorno_explicativo",cu);bpy.context.collection.objects.link(o)
 o.parent=root;o.location=(0,-.32,0);cu.materials.append(col)

 arrows=[]
 for s in (-1,1):
  ar=empty("seta_lateral_"+str(s),(s*.94,-.40,2.42),root)
  direction=s if variant=="contorno_amplo" else -s
  pts=[(-direction*.12,0,.14),(direction*.05,0,0),(-direction*.12,0,-.14)]
  tube=C.fiber_tube(pts,radius=.045,mat=ink,name="seta");tube.parent=ar
  arrows.append((s,ar))

 label_wide=text("CONTORNO AMPLO",(0,.91,4.48),.25,ink,"rotulo_amplo")
 label_close=text("CONTORNO PRÓXIMO",(0,.91,4.48),.25,ink,"rotulo_proximo")

 lines=[]
 if variant=="contorno_proximo":
  for i,x in enumerate([-1.43,-1.25,1.25,1.43]):
   p=empty("linha_vertical",(x,-.05,1.48))
   C.fiber_tube([(0,0,0),(0,0,1.95)],radius=.038,mat=gold,name="traco_vertical").parent=p
   lines.append(p)

 a,b=first
 for f in range(1,frames+1,3):
  u=smooth((f-a)/max(1,b-a))
  if variant=="contorno_amplo":
   blend=.35+.65*u
   pts=[(B[i][0]+(A[i][0]-B[i][0])*blend,B[i][1]+(A[i][1]-B[i][1])*blend) for i in range(len(A))]
   width=.68+(1.22-.68)*blend
  else:
   pts=[(A[i][0]+(B[i][0]-A[i][0])*u,A[i][1]+(B[i][1]-A[i][1])*u) for i in range(len(A))]
   width=1.22+(.68-1.22)*u
  for p,(x,z) in zip(sp.points,pts):
   p.co=(x,0,z,1);p.keyframe_insert("co",frame=f)
  for s,ar in arrows:
   key(ar,"location",f,(s*(width+.13),-.40,2.42) if variant=="contorno_amplo" else (s*(width+.15),-.40,2.42))
   hide=variant=="contorno_proximo" and second is not None and f>=second[0]
   vis=.001 if hide else .001+.999*smooth(f/12)
   key(ar,"scale",f,(vis,vis,vis))
  if variant=="contorno_amplo":
   show_close=False
  else:
   show_close=u>=.5
  for lab,show in [(label_wide,not show_close),(label_close,show_close)]:
   lab.hide_render=not show;lab.keyframe_insert("hide_render",frame=f)
  if second:
   for i,l in enumerate(lines):
    q=smooth((f-second[0]-i*3)/max(1,(second[1]-second[0])*.65))
    key(l,"scale",f,(1,1,max(.001,q)))
 return dict(root=root,contour=o)

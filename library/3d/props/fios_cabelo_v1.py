"""prop_fios_cabelo_v1 — diorama anatômico de fios de cabelo em massinha.
Variantes: fios_ressecados, fios_alinhados. Não representa produto."""
import math
import bpy
from mathutils import Vector
import clay3d as C
from feira_verao_v1 import empty, ball, star

VARIANTS={
 "fios_ressecados":dict(background=(.88,.49,.39),hair=(.30,.15,.08)),
 "fios_alinhados":dict(background=(.25,.61,.60),hair=(.32,.16,.08)),
}

def _sm(x):
 x=max(0.,min(1.,x))
 return x*x*x*(x*(x*6-15)+10)

def build_hair_diorama(variant="fios_ressecados",frames=90,transition=(15,60)):
 v=VARIANTS[variant]
 dry=variant=="fios_ressecados"
 bg=C.clay("capa_fundo_fios",v["background"],rough=.9)
 back=C.clay("fios_disco",tuple(min(1,c+.13) for c in v["background"]),rough=.9)
 skin=C.clay("fios_pele",(.82,.52,.35),rough=.8)
 skin2=C.clay("fios_pele_camada",(.65,.34,.25),rough=.85)
 hair=[C.clay("fios_castanho_"+str(i),tuple(c*(1+.16*i) for c in v["hair"]),rough=.82 if dry else .48) for i in range(3)]
 water=C.clay("fios_agua",(.22,.65,.95),rough=.35)
 cream=C.clay("fios_creme",(.99,.91,.73),rough=.8)
 gold=C.clay("fios_brilho", (1,.82,.29),rough=.6)
 root=empty("explainer_Fios",(0,0,0))

 def attach(o,parent=root):
  o.parent=parent;return o

 wall=attach(C.cube(loc=(0,2.6,3.5),scale=(12,.1,10),mat=bg,bevel=.01,sub=0,name="fios_fundo"))
 C.floor(color=tuple(c*.75 for c in v["background"]))
 attach(C.cylinder((0,2.35,2.9),r=2.35,depth=.12,mat=back,rot=(math.pi/2,0,0),bevel=.04,sub=0,verts=80,name="fios_disco"))
 attach(C.cube(loc=(0,.25,.55),scale=(1.55,.95,.48),mat=skin2,bevel=.20,sub=0,name="fios_base"))
 attach(C.cube(loc=(0,.25,1.00),scale=(1.60,1.0,.22),mat=skin,bevel=.18,sub=0,name="fios_superficie"))

 strands=[]
 drops=[]
 n=9
 for i in range(n):
  x0=(i-(n-1)/2)*.27
  y= -.15+.25*(i%3)
  h=3.15+.35*math.cos(i*1.7)
  cu=bpy.data.curves.new("fio_%02d"%i,"CURVE")
  cu.dimensions="3D";cu.resolution_u=12;cu.bevel_depth=.105 if i%2 else .12
  cu.bevel_resolution=4;cu.use_fill_caps=True
  sp=cu.splines.new("POLY");count=24;sp.points.add(count-1)
  o=bpy.data.objects.new("fio_%02d"%i,cu);bpy.context.collection.objects.link(o)
  o.parent=root;cu.materials.append(hair[i%3])
  strands.append((o,sp,x0,y,h,i))

 # Gotas apoiadas nos fios; no diorama alinhado, pequenas marcas de brilho.
 for i in range(7):
  if dry:
   d=attach(ball("fios_gota",(0,-.3,2),(.13,.10,.18),water,20))
   drops.append(d)
  else:
   d=attach(star("fios_brilho",(0,-.48,2),.12 if i%2 else .17,gold))
   drops.append(d)

 f0,f1=transition
 def point(i,x0,y,h,u,spread,wet=0):
  side=(i-(n-1)/2)/((n-1)/2)
  curl=math.sin(u*math.pi*2.2+i*1.31)+.35*math.sin(u*math.pi*4+i)
  x=x0*(1+.20*u)+spread*(side*.40*u**1.4+.20*curl*math.sin(math.pi*u*.9))
  x+=(1-spread)*(.07*math.sin(u*math.pi)+.10*u)
  z=1.05+h*u
  return (x,y-.05*math.sin(math.pi*u),z)

 frameset=sorted(set(range(f0,f1+1,4))|{1,f0,f1,frames})
 for f in frameset:
  e=_sm((f-f0)/max(1,f1-f0))
  spread=(.18+.82*e) if dry else (.48*(1-e))
  for o,sp,x0,y,h,i in strands:
   for j,p in enumerate(sp.points):
    u=j/(len(sp.points)-1)
    q=point(i,x0,y,h,u,spread)
    p.co=(*q,1)
    p.radius=1-.68*u**2
    p.keyframe_insert("co",frame=f)
  for j,d in enumerate(drops):
   i=(j+1)%n
   o,sp,x0,y,h,_=strands[i]
   u=.25+.09*j
   q=Vector(point(i,x0,y,h,u,spread))
   if dry:
    d.location=(q.x+.07*math.sin(j*2),q.y-.15,q.z)
    k=max(.001,1-e)
    d.scale=(.13*k,.10*k,.18*k)
   else:
    d.location=(q.x+(.24 if j%2 else -.24),-.55,q.z)
    k=max(.001,e)
    d.scale=(k,k,k)
   d.keyframe_insert("location",frame=f)
   d.keyframe_insert("scale",frame=f)
 return dict(root=root,strands=[s[0] for s in strands])

build=build_hair_diorama

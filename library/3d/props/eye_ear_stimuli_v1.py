
"""prop_eye_ear_stimuli_v1 — diorama didático de luz na pálpebra e som no ouvido.
Variantes: manha_clara (estímulos ativos), noite_calma (estímulos reduzidos).
Representa apenas a anatomia genérica; não representa nenhum produto."""
import math
import bpy
import clay3d as C
from ano_novo_quarto_v1 import empty, box, ball, text, key, star

def build_eye_ear_stimuli(variant="manha_clara", frames=199, light_range=None, sound_range=None):
 before=set(bpy.data.objects)
 night=variant=="noite_calma"
 M=lambda n,c,**kw:C.clay("sentidos_"+n,c,rough=.78,**kw)
 bg=M("fundo",(.24,.23,.46) if night else (.22,.38,.62))
 cream=M("creme",(.99,.92,.77));skin=M("pele",(.91,.57,.40))
 skin2=M("pele_clara",(.99,.73,.54));dark=M("escuro",(.20,.12,.24))
 gold=M("luz", (1,.77,.16),emission=.65 if not night else .25)
 blue=M("som",(.29,.83,.88),emission=.3)
 iris=M("iris",(.16,.40,.68));coral=M("coral",(.93,.36,.34))
 panel=M("painel",(.32,.31,.56) if night else (.31,.49,.72))
 root=empty("explainer_Sentidos")
 box("fundo_sentidos",(0,1.2,2.5),(10,.1,10),bg,.01)
 C.floor(color=(.24,.23,.46) if night else (.22,.38,.62))

 for z in (1.05,3.55):
  box("painel_explicativo",(0,.55,z),(1.82,.18,1.12),panel,.18)
  box("suporte_painel",(0,.72,z-1.08),(1.45,.15,.08),cream,.04)

 def front_cyl(name,x,y,z,r,mat,depth=.08):
  return C.cylinder((x,y,z),r=r,depth=depth,mat=mat,rot=(math.pi/2,0,0),bevel=.015,sub=0,verts=48,name=name)

 def curve(name,pts,r,mat,parent=None):
  o=C.fiber_tube(pts,radius=r,mat=mat,name=name)
  if parent:o.parent=parent
  return o

 # Sol à esquerda.
 sun=empty("sol",(-1.13,-.05,3.70))
 if night:
  # Lua estilizada.
  crescent=[]
  for i in range(25):
   a=math.radians(55+i*250/24)
   crescent.append((.31*math.cos(a),0,.31*math.sin(a)))
  curve("lua",crescent,.12,gold,sun)
 else:
  ball("sol_centro",(0,0,0),(.31,.18,.31),gold,32).parent=sun
  for i in range(10):
   a=2*math.pi*i/10
   curve("raio_sol",[(.40*math.cos(a),0,.40*math.sin(a)),(.52*math.cos(a),0,.52*math.sin(a))],.045,gold,sun)
  for dx in (-.10,.10):
   ball("sol_olho",(dx,-.17,.06),(.033,.025,.045),dark,12).parent=sun
  curve("sol_sorriso",[(-.10,-.18,-.07),(0,-.19,-.13),(.10,-.18,-.07)],.022,dark,sun)

 # Corte do olho: camadas concêntricas em uma face voltada à câmera.
 ex,ez=.67,3.62
 ball("olho_camada_externa",(ex,.05,ez),(.73,.30,.70),coral,40)
 ball("olho_esclera",(ex,-.10,ez),(.65,.27,.62),skin2,40)
 ball("olho_interior",(ex+.02,-.23,ez),(.55,.23,.52),cream,40)
 lens=ball("olho_cristalino",(ex-.28,-.43,ez),(.12,.12,.30),blue,32)
 curve("retina",[(ex+.43,-.34,ez+.32),(ex+.52,-.35,ez),(ex+.43,-.34,ez-.32)],.045,coral)
 curve("nervo",[(ex+.70,.02,ez),(ex+.94,.02,ez-.03),(ex+1.03,.02,ez-.10)],.10,skin)

 # Pálpebra fecha sobre a frente do olho.
 lid=empty("palpebra",(.02,-.48,4.22))
 lidpts=[(-.02,0,0),(-.13,0,-.18),(-.17,0,-.40),(-.17,0,-.65),(-.12,0,-.88),(-.01,0,-1.13)]
 curve("palpebra_curva",lidpts,.095,skin,lid)
 for j in range(3):
  z=-.30-j*.24
  curve("cilio",[(-.20,-.02,z),(-.31,-.02,z+.03)],.025,dark,lid)
 key(lid,"scale",1,(1,1,.45))
 l0,l1=light_range or (1,int(frames*.52))
 s0,s1=sound_range or (int(frames*.54),frames)
 key(lid,"scale",l0+18,(1,1,1))

 text("LUZ",(-1.10,-.30,2.78),.23,cream,"rotulo_luz")
 text("PÁLPEBRA",(-.15,-.32,2.76),.18,cream,"rotulo_palpebra")
 text("OLHO",(.98,-.32,2.76),.21,cream,"rotulo_olho")

 # Rádio genérico do quarto, na parte inferior.
 box("radio_explicativo",(-1.10,-.02,1.13),(.43,.25,.34),coral,.10)
 front_cyl("radio_alto_falante",-1.17,-.29,1.10,.22,cream)
 front_cyl("radio_centro",-1.17,-.35,1.10,.11,dark)
 front_cil=front_cyl("radio_botao",-.80,-.30,1.30,.055,gold)
 curve("radio_antena",[(-.90,.0,1.46),(-.70,.0,1.88)],.035,cream)

 # Orelha estilizada, reconhecível pelo contorno externo.
 ear=empty("orelha",(.73,-.05,1.16))
 outer=[(-.05,0,-.65),(-.19,0,-.40),(-.40,0,-.05),(-.43,0,.30),(-.20,0,.62),(.16,0,.70),(.46,0,.43),(.48,0,.10),(.25,0,-.20),(.15,0,-.51),(-.05,0,-.65)]
 ball("orelha_base",(0,.04,0),(.46,.22,.69),skin,40).parent=ear
 curve("orelha_helice",[(x,-.19,z) for x,y,z in outer],.105,skin2,ear)
 curve("orelha_interna",[(-.20,-.23,-.12),(-.23,-.23,.25),(.02,-.23,.43),(.26,-.23,.23),(.20,-.23,-.02),(-.03,-.23,-.16),(0,-.23,-.38)],.065,coral,ear)
 ball("canal_auditivo",(-.04,-.25,-.06),(.11,.05,.16),dark,24).parent=ear
 text("SOM",(-1.10,-.32,.34),.23,cream,"rotulo_som")
 text("OUVIDO",(.73,-.32,.34),.23,cream,"rotulo_ouvido")

 def travel(o,start,end,p0,p1):
  key(o,"location",1,p0)
  key(o,"location",start,p0)
  key(o,"location",end,p1)
  is_light=o.name.startswith("particula_luz")
  phase_end=l1 if is_light else frames+1
  for child in [o]+list(o.children):
   states=[(1,start>1),(start,False),(end,False),(phase_end,True)]
   if start==1:states=[x for x in states if x[0]!=1]+[(1,False)]
   for f,hidden in states:
    child.hide_render=hidden
    child.keyframe_insert("hide_render",frame=f)
   act=child.animation_data.action
   try:fcs=act.fcurves
   except AttributeError:
    fcs=[fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
   for fc in fcs:
    if fc.data_path=="hide_render":
     for kp in fc.keyframe_points:kp.interpolation="CONSTANT"

 # Dois estímulos de luz percorrem o caminho de forma contínua e suave.
 launches=2
 for i in range(launches):
  st=l0+8+i*22
  en=min(l1,st+55)
  off=(i%2)*.20-.10
  p0=(-.62,-.60,3.62+off);p1=(.95,-.60,3.55-off)
  o=ball("particula_luz",p0,(1,1,1),gold,16)
  for v in o.data.vertices:
   v.co.x*=.13;v.co.y*=.065;v.co.z*=.065
  o.scale=(1,1,1)
  travel(o,st,en,p0,p1)

 # Deixa um pequeno caminho permanente para leitura após a passagem.
 for j in range(4):
  o=ball("trilha_luz",(-.48+j*.17,-.64,3.08),(.035,.025,.035),gold,12)

 # Duas ondas sonoras avançam continuamente em direção ao ouvido.
 for i in range(2):
  st=s0+i*20
  en=min(s1,st+max(30,(s1-s0)-25))
  w=empty("onda_sonora",(-.55,-.55,1.15+(.18 if i else -.12)))
  pts=[]
  for j in range(9):
   a=math.radians(-52+j*104/8)
   rr=.34
   pts.append((rr*math.cos(a)-.25,0,rr*math.sin(a)))
  curve("arco_som",pts,.038,blue,w)
  travel(w,st,en,tuple(w.location),(.43,-.55,.0+1.15+(.18 if i else -.12)))

 # Arcos decorativos estáveis sustentam a leitura nos intervalos.
 for k in range(2):
  pts=[]
  for j in range(9):
   a=math.radians(-45+j*90/8);rr=.22+.18*k
   pts.append((-.55+rr*math.cos(a),-.30,.73+rr*.55*math.sin(a)))
  curve("eco_suave",pts,.022,blue)

 for x,z,r in [(-1.65,4.8,.10),(1.62,2.30,.11),(-1.62,-.20,.09),(1.60,-.12,.08)]:
  star("detalhe_estrela",(x,.65,z),r,gold if not night else blue,parent=root)
 for o in list(bpy.data.objects):
  if o not in before and o != root and o.parent is None and o.name not in ("floor","fundo_sentidos"):
   o.parent=root
 return dict(root=root,eyelid=lid,ear=ear)

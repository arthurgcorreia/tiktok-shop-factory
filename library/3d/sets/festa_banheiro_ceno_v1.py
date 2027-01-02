
"""set_festa_banheiro_ceno_v1 — festa doméstica e banheiro colorido."""
import math
import bpy
import clay3d as C
from boca_chiclete_v1 import empty, ball, box, tube, text

VARIANTS={
 "festa_lilas":dict(wall=(.62,.48,.82),panel=(.43,.31,.65),accent=(1,.73,.28),second=(.98,.43,.52)),
 "banheiro_menta":dict(wall=(.48,.81,.73),panel=(.24,.61,.59),accent=(1,.82,.43),second=(.96,.57,.43)),
}

def bucha(variant="festa_lilas"):
 root=empty("Bucha")
 box("bucha_amarela",(0,0,0),(.17,.09,.12),C.clay("bucha_amarela",(1,.78,.16),rough=.95),root,.045)
 box("bucha_verde",(0,-.085,.065),(.17,.025,.035),C.clay("bucha_verde",(.16,.48,.29),rough=.95),root,.015)
 for x in [-.09,0,.09]:
  ball("bucha_poro",(x,-.092,-.025),(.022,.008,.022),C.clay("bucha_poro",(.78,.52,.10),rough=.95),root,12)
 return root

def copo(variant="banheiro_menta"):
 root=empty("Copo_agua")
 outer=C.clay("copo_coral",(.96,.48,.35),rough=.6)
 inner=C.clay("copo_interior",(.25,.48,.65),rough=.4)
 o=C.cylinder((0,0,0),r=.13,r2=.17,depth=.34,mat=outer,bevel=.025,sub=0,verts=32,name="copo_corpo");o.parent=root
 o=C.cylinder((0,0,.174),r=.135,depth=.012,mat=C.clay("agua_copo",(.30,.70,.95),rough=.25),bevel=.004,sub=0,verts=32,name="copo_agua");o.parent=root
 return root

def star(name,loc,r,mat,parent=None):
 root=empty(name,loc,parent)
 verts=[(0,-.015,0)]
 for i in range(10):
  a=math.pi/2+i*math.pi/5
  rr=r if i%2==0 else r*.45
  verts.append((rr*math.cos(a),0,rr*math.sin(a)))
 faces=[(0,1+i,1+(i+1)%10) for i in range(10)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 ob=bpy.data.objects.new(name+"_malha",me);bpy.context.collection.objects.link(ob);ob.parent=root
 me.materials.append(mat)
 return root

def build(variant="festa_lilas"):
 v=VARIANTS[variant];cache={}
 def m(n,c,em=0):
  if n not in cache:cache[n]=C.clay("festa_"+n,c,rough=.78,emission=em)
  return cache[n]
 wall=m("parede",v["wall"]);panel=m("painel",v["panel"]);accent=m("acento",v["accent"]);second=m("segundo",v["second"])
 cream=m("creme",(.99,.94,.81));ink=m("tinta",(.19,.14,.25));wood=m("madeira",(.65,.39,.25));blue=m("azul",(.30,.65,.88));leaf=m("folha",(.20,.55,.35))
 box("fundo_parede",(0,2.3,5),(14,.15,7),wall)
 box("rodape",(0,2.08,.16),(14,.12,.16),panel,None,.02)
 if variant=="festa_lilas":
  C.floor(color=(.83,.65,.45),z=0,mat=C.wood_mat("festa_piso",(.80,.57,.40),(.69,.46,.32)))
  for row,z in enumerate([4.75,4.05] if False else [4.9]):
   pts=[(x,1.95,z-.32*math.cos(x*.48)) for x in [j*.5-5 for j in range(21)]]
   tube("cordao_festa",pts,.018,cream)
  for j in range(15):
   x=-3.5+j*.5;z=4.9-.32*math.cos(x*.48)
   me=bpy.data.meshes.new("bandeira")
   me.from_pydata([(x-.21,1.92,z),(x,1.92,z-.40),(x+.21,1.92,z)],[],[(0,1,2)]);me.update()
   ob=bpy.data.objects.new("bandeirinha",me);bpy.context.collection.objects.link(ob)
   sol=ob.modifiers.new("espessura","SOLIDIFY");sol.thickness=.025
   me.materials.append([accent,second,blue,cream][j%4])
  # Globo de festa central.
  tube("globo_fio",(0,1.80,6.8),.0+0.02,cream) if False else tube("globo_fio",[(0,1.8,4.15),(0,1.8,7)],.009,ink)
  ball("globo_festa",(0,1.80,3.85),(.43,.20,.43),m("prata",(.80,.86,.96),.12),None,32)
  for a in range(-2,3):
   for b in range(-2,3):
    if a*a+b*b<7:
     x=a*.145;z=b*.145
     y=1.80-.20*math.sqrt(max(.05,1-(x/.43)**2-(z/.43)**2))-.008
     box("globo_espelho",(x,y,3.85+z),(.057,.012,.057),[cream,blue,accent,second][(a+b)%4],None,.008)
  # Porta do banheiro à direita.
  box("porta_moldura",(2.05,2.06,1.85),(.83,.12,1.85),cream,None,.08)
  box("porta_banheiro",(2.05,1.91,1.80),(.70,.08,1.78),panel,None,.06)
  box("porta_painel",(2.05,1.81,1.65),(.50,.035,1.25),m("porta",(.50,.38,.72)),None,.04)
  ball("porta_macaneta",(1.55,1.72,1.75),(.075,.07,.075),accent)
  box("porta_placa",(2.05,1.76,2.85),(.60,.035,.18),cream,None,.03)
  text("BANHEIRO",(2.05,1.715,2.85),.16,ink,"porta_texto")
  # Mesa com bolo à esquerda.
  C.cylinder((-2.05,1.25,1.05),r=.85,depth=.12,mat=cream,bevel=.03,sub=0,verts=40,name="mesa_tampo")
  C.cylinder((-2.05,1.25,.52),r=.18,depth=1.0,mat=wood,bevel=.02,sub=0,verts=24,name="mesa_pe")
  C.cylinder((-2.05,1.25,.06),r=.50,depth=.12,mat=wood,bevel=.02,sub=0,verts=32,name="mesa_base")
  C.cylinder((-2.05,1.25,1.27),r=.40,depth=.32,mat=second,bevel=.06,sub=0,verts=40,name="bolo")
  C.cylinder((-2.05,1.25,1.45),r=.41,depth=.10,mat=cream,bevel=.04,sub=0,verts=40,name="bolo_cobertura")
  for dx in [-.20,0,.20]:
   C.cylinder((-2.05+dx,1.25,1.61),r=.025,depth=.24,mat=blue,bevel=.005,sub=0,verts=12,name="vela")
   ball("vela_chama",(-2.05+dx,1.25,1.78),(.04,.04,.07),m("chama",(1,.75,.2),1),None,12)
  for x,z,c in [(-2.65,3.45,second),(-2.05,3.85,accent),(-1.48,3.35,blue),(1.65,4.0,second),(2.6,3.7,accent)]:
   ball("balao",(x,1.65,z),(.30,.25,.38),c,None,28)
   tube("balao_fio",[(x,1.65,z-.37),(x+.06,1.65,z-.9),(x-.03,1.65,z-1.45)],.012,cream)
  poster=empty("Poster_meme",(-.95,2.08,2.75));poster.rotation_euler.y=math.radians(-6)
  box("poster_borda",(0,0,0),(.43,.045,.53),cream,poster,.04)
  box("poster_fundo",(0,-.05,0),(.37,.02,.46),accent,poster,.03)
  text("DANÇA",(0,-.08,.22),.14,ink,"poster_danca",poster)
  text("67",(0,-.08,-.10),.40,ink,"poster_numero",poster)
  box("quadro",(1.0,2.08,2.55),(.48,.06,.62),wood,None,.04)
  box("quadro_arte",(1.0,2.0,2.55),(.40,.03,.53),blue,None,.03)
  star("quadro_estrela",(1.0,1.95,2.55),.30,accent)
 else:
  C.floor(color=(.75,.88,.84),z=0,mat=C.tile_mat("banheiro_piso",(.80,.91,.86),(.57,.75,.70),scale=5))
  for row in range(10):
   z=.35+row*.55
   box("azulejo_linha_h",(0,2.13,z),(14,.012,.012),m("rejunte",(.66,.89,.81)),None,.004)
  for col in range(-12,13):
   box("azulejo_linha_v",(col*.65,2.13,2.9),(.012,.012,2.9),m("rejunte",(.66,.89,.81)),None,.004)
  # Pia e espelho à esquerda.
  ball("espelho_borda",(-1.65,2.02,2.85),(.83,.10,1.10),wood,None,48)
  ball("espelho",(-1.65,1.91,2.85),(.72,.06,.98),m("vidro",(.68,.86,.94),.1),None,48)
  tube("espelho_reflexo",[(-1.98,1.84,2.85),(-1.55,1.84,3.35)],.035,cream)
  tube("espelho_reflexo2",[(-1.80,1.84,2.55),(-1.30,1.84,3.10)],.022,cream)
  box("gabinete",(-1.65,1.55,.65),(.85,.43,.65),second,None,.08)
  box("gabinete_porta",(-1.65,1.10,.65),(.69,.035,.47),m("gabinete",(.98,.65,.49)),None,.04)
  ball("gabinete_puxador",(-1.65,1.04,.75),(.06,.04,.06),cream)
  ball("pia",(-1.65,1.45,1.35),(.98,.53,.18),cream,None,40)
  ball("pia_interno",(-1.65,1.40,1.49),(.70,.35,.055),blue,None,40)
  tube("torneira",[(-1.65,1.85,1.40),(-1.65,1.85,1.95),(-1.65,1.52,1.98),(-1.65,1.43,1.85)],.065,cream)
  # Toalheiro à direita.
  tube("toalheiro",[(1.15,2.05,2.65),(1.15,1.80,2.65),(2.65,1.80,2.65),(2.65,2.05,2.65)],.055,wood)
  box("toalha",(1.90,1.77,2.02),(.55,.07,.65),second,None,.08)
  for z in [1.52,1.70]:
   box("toalha_listra",(1.90,1.69,z),(.55,.015,.035),cream,None,.01)
  box("prateleira",(1.75,1.95,3.65),(1.0,.30,.07),wood,None,.025)
  for j in range(3):
   box("toalha_dobrada",(1.35,1.90,3.80+j*.16),(.38,.23,.075),[cream,blue,accent][j],None,.05)
  C.cylinder((2.30,1.90,3.91),r=.17,r2=.21,depth=.36,mat=second,bevel=.03,sub=0,verts=24,name="vasinho")
  for j in range(5):
   o=ball("planta_folha",(2.30+(j-2)*.09,1.90,4.25),(.08,.06,.26),leaf,None,16);o.rotation_euler.y=(j-2)*.3
  # Cesto e tapete.
  C.cylinder((1.9,1.35,.43),r=.40,r2=.48,depth=.86,mat=wood,bevel=.05,sub=0,verts=32,name="cesto")
  C.cylinder((1.9,1.35,.88),r=.50,depth=.09,mat=cream,bevel=.03,sub=0,verts=32,name="cesto_tampa")
 rug=C.cylinder((0,-.05,.015),r=1,depth=.03,mat=panel if variant=="festa_lilas" else second,bevel=.005,sub=0,verts=64,name="tapete")
 rug.scale=(2.8,1.6,1)
 rug2=C.cylinder((0,-.05,.033),r=1,depth=.012,mat=accent if variant=="festa_lilas" else cream,bevel=.003,sub=0,verts=64,name="tapete_centro")
 rug2.scale=(2.45,1.30,1)
 return {}

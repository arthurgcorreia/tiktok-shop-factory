"""set_foto_casal_mural_v1 — sala clara com mural decorativo para fotos de casal."""
import math
import bpy
import clay3d as C
from boca_chiclete_v1 import empty, ball, box, tube, text
from foto_aniversario_v1 import heart, star

VARIANTS = {
 "mural_pessego": dict(wall=(.96,.67,.52), panel=(.89,.43,.36), arch=(.30,.65,.62), accent=(.98,.82,.35), second=(.94,.39,.43)),
 "mural_lavanda": dict(wall=(.70,.62,.88), panel=(.52,.43,.73), arch=(.96,.78,.48), accent=(.35,.70,.68), second=(.94,.48,.57)),
}

def build(variant="mural_pessego"):
 v=VARIANTS[variant]
 cache={}
 def m(n,c,em=0):
  if n not in cache: cache[n]=C.clay("mural_"+n,c,rough=.82,emission=em)
  return cache[n]
 wall=m("parede",v["wall"]); panel=m("painel",v["panel"]); arch=m("arco",v["arch"])
 accent=m("destaque",v["accent"]); second=m("segundo",v["second"])
 cream=m("creme",(.99,.94,.82)); wood=m("madeira",(.66,.43,.28)); leaf=m("folha",(.25,.59,.36))
 floor=C.wood_mat("mural_piso",(.80,.59,.40),(.70,.48,.31)) if hasattr(C,"wood_mat") else wood
 C.floor(color=(.76,.54,.36),z=0,mat=floor)
 box("mural_parede",(0,2.25,4),(14,.15,4.2),wall)
 box("mural_lambril",(0,2.12,.62),(14,.10,.62),panel)
 box("mural_rodape",(0,2.0,.12),(14,.13,.12),cream)
 box("mural_friso",(0,2.02,1.25),(14,.10,.055),cream)
 # Painel em arco central.
 box("mural_arco_base",(0,2.06,1.65),(1.65,.08,1.65),arch,None,.03)
 a=ball("mural_arco_topo",(0,2.06,3.25),(1.65,.08,1.65),arch,None,48)
 for x in [-2.65,2.65]:
  ball("mural_disco",(x,2.08,2.9),(.67,.055,.67),cream,None,40)
  heart("mural_coracao",(x,1.99,2.9),.32,second if x<0 else arch)
 # Varal de luzes.
 pts=[]
 for i in range(17):
  x=-4+i*.5; z=4.65-.38*(1-(x/4)**2)
  pts.append((x,1.85,z))
 tube("mural_fio",pts,.018,wood)
 for i,(x,y,z) in enumerate(pts):
  if i%2==0:
   ball("mural_lampada",(x,y-.03,z-.12),(.09,.09,.13),m("luz",(1,.89,.57),.65),None,16)
  else:
   star("mural_estrela",(x,y,z-.22),.13,[accent,cream,second][i%3])
 rug=C.cylinder((0,-.05,.014),r=1,depth=.028,mat=m("tapete",v["accent"]),bevel=.01,sub=0,verts=64,name="mural_tapete")
 rug.scale=(2.8,1.55,1)
 rug2=C.cylinder((0,-.05,.031),r=1,depth=.012,mat=cream,bevel=.004,sub=0,verts=64,name="mural_tapete_interno")
 rug2.scale=(2.45,1.28,1)
 for x in [-2.25,2.35]:
  C.cylinder((x,1.35,.28),r=.25,r2=.34,depth=.56,mat=second,bevel=.04,sub=0,verts=32,name="mural_vaso")
  for j in range(7):
   ang=j*2.4
   h=.65+.12*(j%3)
   o=ball("mural_folha",(x+math.cos(ang)*.22,1.35+math.sin(ang)*.15,.55+h*.55),(.13,.07,h*.58),leaf,None,20)
   o.rotation_euler=(math.sin(ang)*.5,math.cos(ang)*.65,0)
 # Mesinha lateral e caneca com meme discreto.
 x=1.65;y=1.30
 C.cylinder((x,y,1.02),r=.43,depth=.09,mat=cream,bevel=.03,sub=0,verts=32,name="mural_mesa")
 C.cylinder((x,y,.51),r=.09,depth=1.0,mat=wood,bevel=.02,sub=0,verts=24,name="mural_mesa_pe")
 C.cylinder((x,y,.035),r=.28,depth=.07,mat=wood,bevel=.02,sub=0,verts=32,name="mural_mesa_base")
 C.cylinder((x,y-.08,1.23),r=.17,depth=.32,mat=accent,bevel=.04,sub=0,verts=32,name="mural_caneca")
 text("FARMANDO" + chr(10) + "AURA",(x,y-.255,1.23),.065,m("tinta",(.24,.16,.18)),"mural_meme")
 return cache

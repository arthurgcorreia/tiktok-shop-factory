"""set_encontro_cafe_v1 — café colorido para encontros e banheiro claro.
Variantes: cafe_lilas, cafe_menta, banheiro_menta."""
import math
import bpy
import clay3d as C
from foto_aniversario_v1 import empty, box, ball, text, heart

VARIANTS={
 "cafe_lilas":dict(wall=(.72,.60,.88),panel=(.55,.40,.73),floor=(.91,.72,.53),accent=(.98,.76,.30),second=(.25,.65,.61)),
 "cafe_menta":dict(wall=(.55,.82,.73),panel=(.30,.64,.59),floor=(.88,.68,.48),accent=(.98,.57,.40),second=(.94,.43,.53)),
 "banheiro_menta":dict(wall=(.55,.85,.82),panel=(.34,.69,.70),floor=(.94,.85,.69),accent=(.98,.77,.36),second=(.96,.49,.43)),
}

def plant(x,y,s,M):
 C.cylinder((x,y,.30*s),r=.30*s,r2=.40*s,depth=.60*s,mat=M["second"],bevel=.04,sub=0,verts=24,name="encontro_vaso")
 for i in range(5):
  a=i*2*math.pi/5
  o=ball("encontro_folha",(x+math.cos(a)*.23*s,y+math.sin(a)*.12*s,(.85+.10*(i%2))*s),(.16*s,.12*s,.48*s),M["leaf"],20)
  o.rotation_euler=(math.sin(a)*.45,math.cos(a)*.55,0)

def build_date_cafe(variant="cafe_lilas"):
 v=VARIANTS[variant]
 M={k:C.clay("encontro_"+k,c,rough=.82) for k,c in v.items()}
 M.update(
  cream=C.clay("encontro_creme",(.99,.94,.81),rough=.8),
  wood=C.clay("encontro_madeira",(.65,.40,.25),rough=.8),
  leaf=C.clay("encontro_folha",(.27,.65,.35),rough=.8),
  sky=C.clay("encontro_janela",(.55,.81,.97),rough=.5,emission=.12),
  pink=C.clay("encontro_rosa",(.96,.42,.51),rough=.8),
 )
 C.floor(color=v["floor"],z=0)
 box("encontro_parede",(0,2.3,3.5),(10,.15,4.5),M["wall"])
 box("encontro_lambri",(0,2.10,.65),(10,.10,.65),M["panel"])
 box("encontro_roda",(0,2.02,1.32),(10,.12,.07),M["cream"])
 for i in range(-8,9):
  box("encontro_piso_linha",(i*.85,.0,.003),(.012,2.2,.003),M["wood"],.001)

 if variant=="banheiro_menta":
  for row in range(5):
   for col in range(-5,6):
    box("encontro_azulejo",(col*.8+(row%2)*.4,2.11,1.72+row*.65),(.375,.035,.30),M["wall"] if (row+col)%2 else M["cream"],.035)
  # Espelho decorativo lateral, sem cobrir a área central.
  for x in (-2.65,2.65):
   ball("encontro_espelho_moldura",(x,1.95,3.35),(.85,.10,1.20),M["accent"],40)
   ball("encontro_espelho",(x,1.84,3.35),(.72,.06,1.06),M["sky"],40)
  box("encontro_prateleira",(0,1.85,4.65),(1.6,.28,.07),M["wood"])
  for x,c in ((-.85,M["pink"]),(.0,M["second"]),(.85,M["accent"])):
   C.cylinder((x,1.82,4.98),r=.18,depth=.55,mat=c,bevel=.06,sub=0,verts=24,name="encontro_pote_decorativo")
 else:
  for x in (-2.15,2.15):
   box("encontro_janela_moldura",(x,2.08,3.35),(1.05,.10,1.45),M["cream"],.12)
   box("encontro_janela",(x,1.96,3.35),(.88,.05,1.27),M["sky"],.08)
   box("encontro_janela_vertical",(x,1.88,3.35),(.045,.04,1.27),M["cream"],.01)
   box("encontro_janela_horizontal",(x,1.87,3.35),(.88,.04,.045),M["cream"],.01)
   ball("encontro_nuvem",(x-.3,1.89,3.85),(.32,.025,.12),M["cream"],20)
  # Balcão ao fundo.
  box("encontro_balcao",(0,1.65,.85),(1.15,.43,.85),M["accent"],.10)
  box("encontro_balcao_tampo",(0,1.60,1.73),(1.30,.52,.09),M["cream"],.05)
  box("encontro_quadro",(0,2.06,3.55),(.88,.08,.65),M["wood"],.08)
  box("encontro_quadro_miolo",(0,1.96,3.55),(.77,.04,.54),M["cream"],.05)
  heart("encontro_coracao",(0,1.88,3.55),.34,M["pink"])
  for x in (-.65,.65):
   C.cylinder((x,1.55,1.96),r=.13,r2=.16,depth=.28,mat=M["pink"] if x<0 else M["second"],bevel=.03,sub=0,verts=24,name="encontro_xicara")
  box("encontro_placa",(-.25,1.20,1.05),(.70,.035,.22),M["cream"],.04)
  text("FARMANDO AURA",(-.25,1.15,1.05),.135,M["wood"],"encontro_placa_texto")
  # Varal de bandeirinhas.
  pts=[]
  for i in range(13):
   x=-3.6+i*.6
   z=5.05-.22*(1-(x/3.6)**2)
   pts.append((x,1.65,z))
   if i%1==0:
    me=bpy.data.meshes.new("encontro_bandeira")
    me.from_pydata([(x-.22,1.64,z),(x,1.64,z-.38),(x+.22,1.64,z)],[],[(0,1,2)])
    o=bpy.data.objects.new("encontro_bandeira",me);bpy.context.collection.objects.link(o)
    me.materials.append([M["accent"],M["pink"],M["second"]][i%3])
 plant(-3.0,1.25,1.35,M);plant(3.0,1.25,1.35,M)
 rug=C.cylinder((0,.0,.012),r=1,depth=.024,mat=M["cream"],bevel=.01,sub=0,verts=64,name="encontro_tapete")
 rug.scale=(2.5,1.35,1)
 return M

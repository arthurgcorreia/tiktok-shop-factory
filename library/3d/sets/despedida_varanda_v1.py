"""set_despedida_varanda_v1 — sala clara junto à varanda, com luminária e calendário."""
import math
import bpy
import clay3d as C
from boca_chiclete_v1 import empty, ball, box, tube, text
from foto_aniversario_v1 import heart, star

VARIANTS={
 "varanda_azul":dict(wall=(.38,.70,.86),panel=(.22,.48,.70),accent=(.99,.73,.30),second=(.95,.43,.43),trim=(.98,.94,.82)),
 "varanda_salvia":dict(wall=(.62,.81,.59),panel=(.35,.60,.46),accent=(.98,.62,.43),second=(.55,.43,.76),trim=(.99,.95,.84)),
}

def napkin(variant="varanda_azul"):
 v=VARIANTS[variant]
 root=empty("Guardanapo")
 paper=C.clay("guardanapo_papel",(.99,.97,.91),rough=.9)
 edge=C.clay("guardanapo_borda",v["second"],rough=.85)
 box("guardanapo_folha",(0,0,.10),(.15,.018,.15),paper,root,.025)
 for z in [-.025,.225]:
  box("guardanapo_listra",(0,-.022,z),(.135,.006,.012),edge,root,.005)
 return root

def build(variant="varanda_azul",day="SEG",lamp_x=.95):
 v=VARIANTS[variant];cache={}
 def m(n,c,em=0):
  if n not in cache:cache[n]=C.clay("varanda_"+n,c,rough=.8,emission=em)
  return cache[n]
 wall=m("parede",v["wall"]);panel=m("painel",v["panel"]);accent=m("acento",v["accent"])
 second=m("segundo",v["second"]);trim=m("friso",v["trim"])
 wood=m("madeira",(.70,.45,.29));leaf=m("folha",(.20,.55,.34));ink=m("tinta",(.20,.16,.25))
 C.floor(color=(.83,.65,.45),z=0,mat=C.wood_mat("varanda_piso",(.85,.66,.45),(.76,.55,.36)))
 box("varanda_parede",(0,2.3,5),(14,.15,7),wall)
 # Janela arqueada central com céu noturno claro, lua e cortinas.
 wx=-.75
 box("varanda_janela_moldura",(wx,2.10,2.35),(1.10,.10,1.55),trim,None,.08)
 ball("varanda_janela_arco",(wx,2.10,3.85),(1.10,.10,1.10),trim,None,48)
 sky=m("ceu",(.17,.28,.52),.15)
 box("varanda_janela_ceu",(wx,1.98,2.38),(.96,.04,1.43),sky,None,.03)
 ball("varanda_janela_ceu_arco",(wx,1.98,3.82),(.96,.04,.96),sky,None,48)
 moon=m("lua",(1,.91,.57),.8)
 ball("varanda_lua",(wx+.43,1.91,4.05),(.25,.035,.25),moon,None,32)
 ball("varanda_lua_recorte",(wx+.54,1.875,4.13),(.22,.03,.22),sky,None,32)
 for dx,z,s in [(-.55,3.75,.09),(-.25,4.35,.06),(-.05,3.45,.07),(.65,3.20,.08),(-.60,2.80,.06)]:
  star("varanda_estrela",(wx+dx,1.91,z),s,moon)
 for j in range(7):
  x=wx-.80+j*.27;h=.35+.18*((j*3)%4)
  box("varanda_predio",(x,1.91,1.0+h/2),(.13,.035,h/2),m("predio",(.27,.43,.65)),None,.02)
 box("varanda_cruz_vertical",(wx,1.84,2.85),(.045,.05,1.98),trim,None,.015)
 box("varanda_cruz_horizontal",(wx,1.84,2.55),(.97,.05,.045),trim,None,.015)
 box("varanda_peitoril",(wx,1.91,.83),(1.25,.22,.09),trim,None,.04)
 for sx in [-1,1]:
  for j in range(3):
   ball("varanda_cortina",(wx+sx*(1.12+j*.13),1.96,2.75),(.16,.14,2.15),second if sx<0 else accent,None,24)
 # Rodapé e tapete oval.
 box("varanda_rodape",(0,2.08,.18),(14,.12,.18),panel,None,.02)
 rug=C.cylinder((0,-.05,.018),r=1,depth=.036,mat=m("tapete_borda",v["panel"]),bevel=.01,sub=0,verts=64,name="varanda_tapete")
 rug.scale=(2.65,1.55,1)
 rug=C.cylinder((0,-.05,.040),r=1,depth=.015,mat=trim,bevel=.005,sub=0,verts=64,name="varanda_tapete_interno")
 rug.scale=(2.35,1.30,1)
 rug=C.cylinder((0,-.05,.050),r=1,depth=.012,mat=accent,bevel=.005,sub=0,verts=64,name="varanda_tapete_centro")
 rug.scale=(1.65,.85,1)

 # Luminária de parede.
 lamp=empty("Luminaria",(lamp_x,2.08,3.05))
 glass=C.clay("varanda_lampada",(1,.88,.48),rough=.6,emission=1.0)
 box("luminaria_base",(0,0,-.10),(.18,.08,.38),wood,lamp,.05)
 tube("luminaria_braco",[(0,-.05,-.20),(0,-.36,-.20),(0,-.40,.02)],.045,wood,lamp)
 ball("luminaria_globo",(0,-.40,.12),(.27,.27,.30),glass,lamp,32)
 cap=C.cylinder((0,0,0),r=.15,r2=.38,depth=.28,mat=second,bevel=.04,sub=0,verts=40,name="luminaria_cupula")
 cap.parent=lamp;cap.location=(0,-.40,.40)

 # Calendário e pôster discreto.
 cal=empty("Calendario",(0.0,1.90,3.95))
 if lamp_x>=1.2:
  cal.location=(0.0,1.90,3.95)
 box("calendario_fundo",(0,0,0),(.39,.06,.43),trim,cal,.045)
 box("calendario_topo",(0,-.065,.29),(.39,.025,.13),second,cal,.035)
 text("DIA",(0,-.10,.29),.13,trim,"calendario_dia",cal)
 text(day,(0,-.075,-.09),.28,ink,"calendario_valor",cal)
 for sx in [-1,1]:
  ball("calendario_pino",(sx*.20,-.09,.43),(.035,.04,.075),ink,cal,12)
 poster=empty("Poster_meme",(-1.05,1.80,3.95))
 poster.scale=(.78,.78,.78)
 if lamp_x>=1.2:
  poster.location=(-1.05,1.80,3.95)
 box("poster_moldura",(0,0,0),(.40,.05,.48),trim,poster,.035)
 box("poster_arte",(0,-.055,0),(.34,.02,.41),accent,poster,.025)
 text("NOTA DO" + chr(10) + "BEIJINHO",(0,-.085,.17),.105,ink,"poster_texto",poster)
 text("67",(0,-.085,-.12),.36,ink,"poster_67",poster)
 # Quadro com desenho à esquerda.
 box("quadro_moldura",(-2.55,2.08,2.65),(.55,.07,.70),wood,None,.04)
 box("quadro_arte",(-2.55,1.99,2.65),(.46,.03,.60),accent,None,.02)
 heart("quadro_coracao",(-2.55,1.93,2.65),.30,panel)

 for x in [-2.35,2.65]:
  C.cylinder((x,1.40,.36),r=.30,r2=.40,depth=.72,mat=second,bevel=.04,sub=0,verts=32,name="varanda_vaso")
  for j in range(8):
   a=j*2.4
   o=ball("varanda_folha",(x+math.cos(a)*.25,1.40+math.sin(a)*.10,.95+(j%3)*.16),(.15,.08,.55),leaf,None,20)
   o.rotation_euler=(.1*math.sin(a),math.cos(a)*.65,0)
 return dict(lamp=lamp,lampGlass=glass,calendar=cal)

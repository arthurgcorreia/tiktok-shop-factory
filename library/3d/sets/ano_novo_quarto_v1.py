
"""set_ano_novo_quarto_v1 — quarto de casal de massinha decorado para o Ano Novo.
Variantes: manha_verde_agua, noite_lilas. O produto anunciado nunca é modelado."""
import math
import bpy
import clay3d as C
import scene_kit3d as K
from bed_and_pillows import build_couple_bed

VARIANTS = {
 "manha_verde_agua": dict(wall=(.30,.67,.64), panel=(.20,.53,.52), curtain=(.96,.48,.34), sky=(.64,.87,1.0), rug=(.98,.78,.36)),
 "noite_lilas": dict(wall=(.43,.36,.66), panel=(.32,.26,.53), curtain=(.40,.67,.76), sky=(.16,.20,.43), rug=(.86,.57,.53)),
}

def empty(name, loc=(0,0,0), parent=None):
 o=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(o)
 o.location=loc; o.parent=parent
 return o

def box(name,loc,size,mat,bevel=.04):
 return C.cube(loc=loc,scale=size,mat=mat,bevel=bevel,sub=0,name=name)

def ball(name,loc,scale,mat,seg=24):
 o=C.sphere(loc,1,mat,seg=seg,name=name);o.scale=scale;return o

def text(body,loc,size,mat,name="texto"):
 cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size
 cu.align_x="CENTER";cu.align_y="CENTER";cu.extrude=.008;cu.bevel_depth=.003
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(math.pi/2,0,0);cu.materials.append(mat)
 return o

def key(o,path,f,v):
 setattr(o,path,v);o.keyframe_insert(path,frame=f)

def star(name,loc,r,mat,parent=None):
 verts=[]
 for y in (-.035,.035):
  for i in range(10):
   a=math.pi/2+i*math.pi/5
   rr=r if i%2==0 else r*.46
   verts.append((math.cos(a)*rr,y,math.sin(a)*rr))
 faces=[tuple(range(9,-1,-1)),tuple(range(10,20))]
 faces += [(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent;me.materials.append(mat)
 be=o.modifiers.new("rounded","BEVEL");be.width=.025;be.segments=2
 return o

def build_new_year_bedroom(variant="manha_verde_agua", open_curtains=False):
 v=VARIANTS[variant]; night=variant=="noite_lilas"
 M=lambda n,c,**kw:C.clay("ano_novo_"+n,c,rough=.85,**kw)
 wall=M("parede",v["wall"]);panel=M("painel",v["panel"])
 cream=M("creme",(.98,.93,.80));wood=M("madeira",(.72,.44,.25))
 wood2=M("madeira_clara",(.81,.54,.32));cur=M("cortina",v["curtain"])
 ink=M("tinta",(.20,.16,.29));gold=M("dourado",(.99,.76,.20))
 pink=M("rosa",(.94,.43,.52));sky=M("ceu",v["sky"],emission=.35 if not night else .12)

 C.floor(color=(.78,.54,.34),z=0)
 for i in range(-8,9):
  box("junta_piso",(i*.7,0,.001),(.008,8,.001),wood,bevel=0)
 box("parede",(0,3.25,5.0),(9,.12,6.0),wall,.01)
 box("lambri",(0,3.09,.65),(9,.07,.65),panel,.02)
 box("friso",(0,3.0,1.32),(9,.08,.045),cream,.02)
 box("rodape",(0,2.99,.09),(9,.08,.09),cream,.02)
 for i in range(-8,9):
  box("lamina_lambri",(i*.65,3.005,.68),(.018,.018,.57),wall,.008)

 # Tapete: personagens ficam à frente dele; o topo não interfere nos pés.
 rug=C.cylinder((0,1.45,-.006),r=1,depth=.016,mat=M("tapete",v["rug"]),bevel=.003,sub=0,verts=64,name="tapete")
 rug.scale=(2.65,.90,1)

 bed=build_couple_bed(loc=(-1.05,2.13,0),variant="cama_arrumada_neutra",name="CamaCasal")
 bed.scale=(1.45,1.20,1.45)
 # Colcha coral sobre a frente da cama.
 box("colcha_coral",(-1.05,1.30,.63),(1.43,.10,.32),cur,.09)
 # travesseiro extra apoiado na cama
 pillow=ball("travesseiro_coral",(-.55,2.45,1.18),(.48,.20,.30),pink)
 pillow.rotation_euler.y=-.15

 # Janela central superior.
 wx=0.0; wz=3.85
 box("janela_moldura",(wx,3.05,wz),(1.12,.10,1.02),cream,.09)
 box("janela_ceu",(wx,2.935,wz),(.96,.025,.86),sky,.04)
 if night:
  C.cylinder((.37,2.88,4.23),r=.22,depth=.035,mat=gold,bevel=.01,sub=0,verts=40,rot=(math.pi/2,0,0))
  for x,z in [(-.55,4.32),(-.20,3.93),(.55,3.46),(-.48,3.39)]:
   star("estrela_janela",(x,2.87,z),.08,cream)
 else:
  C.cylinder((.40,2.88,4.18),r=.27,depth=.035,mat=gold,bevel=.01,sub=0,verts=40,rot=(math.pi/2,0,0))
  for x,z in [(-.43,3.55),(.35,3.77)]:
   for dx,dz,rr in [(-.17,0,.14),(0,.07,.20),(.19,0,.14)]:
    ball("nuvem",(x+dx,2.865,z+dz),(rr,.035,rr*.65),cream,16)
 box("janela_vertical",(wx,2.81,wz),(.035,.035,.87),cream,.01)
 box("janela_horizontal",(wx,2.80,wz),(.97,.035,.035),cream,.01)
 box("peitoril",(wx,2.85,2.82),(1.29,.25,.065),cream,.04)
 C.fiber_tube([(-1.55,2.80,4.98),(1.55,2.80,4.98)],radius=.045,mat=wood,name="vara_cortina")
 for side in (-1,1):
  hinge=empty("cortina_"+str(side),(side*1.38,2.77,3.88))
  for j in range(4):
   o=ball("prega_cortina",(-side*(.07+j*.115),-.015*(j%2),0),(.105,.10,1.08-.018*j),cur)
   o.parent=hinge
  if open_curtains:
   key(hinge,"scale",1,(2.25,1,1))
   key(hinge,"scale",33,(1,1,1))
  C.fiber_tube([(side*1.40,2.64,3.45),(side*1.12,2.62,3.40),(side*.94,2.66,3.45)],radius=.035,mat=cream,name="laco_cortina")

 # Calendário e placa de memes.
 box("calendario_fundo",(-1.95,3.04,3.48),(.39,.06,.48),cream,.06)
 box("calendario_topo",(-1.95,2.965,3.83),(.39,.025,.13),cur,.03)
 text("67",(-1.95,2.955,3.43),.52,ink,"calendario_67")
 for dx in (-.20,.20):
  C.cylinder(( -1.95+dx,2.94,3.95),r=.035,depth=.16,mat=wood,bevel=.01,sub=0,verts=12)

 box("placa_aura_moldura",(1.93,3.04,3.45),(.61,.07,.65),cream,.10)
 box("placa_aura",(1.93,2.955,3.45),(.53,.025,.57),ink,.08)
 star("estrela_placa",(1.93,2.915,3.69),.20,gold)
 text("FARMAR\nAURA",(1.93,2.91,3.23),.19,cream,"placa_farmar_aura")

 # Guirlanda de Ano Novo.
 pts=[]
 for i in range(17):
  x=-3+i*6/16; z=5.22-.18*math.cos(x/3*math.pi/2)
  pts.append((x,2.85,z))
 C.fiber_tube(pts,radius=.018,mat=ink,name="fio_guirlanda")
 cols=[cur,gold,cream,pink]
 for i in range(11):
  x=-2.5+i*.5; z=5.22-.18*math.cos(x/3*math.pi/2)
  me=bpy.data.meshes.new("bandeirola")
  me.from_pydata([(-.18,0,0),(.18,0,0),(0,0,-.34)],[],[(0,1,2)]);me.update()
  o=bpy.data.objects.new("bandeirola",me);bpy.context.collection.objects.link(o)
  o.location=(x,2.84,z);me.materials.append(cols[i%4])
  sol=o.modifiers.new("espessura","SOLIDIFY");sol.thickness=.025

 # Criado-mudo, café e rádio.
 box("criado_mudo",(1.65,1.65,.62),(.48,.39,.56),wood,.07)
 for z in (.40,.84):
  box("gaveta",(1.65,1.245,z),(.41,.025,.17),wood2,.04)
  ball("puxador",(1.65,1.20,z),(.055,.035,.055),cream,16)
 K.prop_mug(C,loc=(1.43,1.48,1.18),color=(.96,.94,.90),liquid_color=(.30,.17,.10),s=1.25)
 box("radio",(1.94,1.76,1.43),(.27,.15,.25),pink,.07)
 C.cylinder((1.94,1.595,1.43),r=.15,depth=.035,mat=cream,rot=(math.pi/2,0,0),bevel=.01,sub=0,verts=32)
 C.cylinder((1.94,1.57,1.43),r=.075,depth=.025,mat=ink,rot=(math.pi/2,0,0),bevel=.005,sub=0,verts=24)
 C.fiber_tube([(2.08,1.78,1.65),(2.20,1.78,1.94)],radius=.018,mat=ink,name="antena")

 K.prop_plant(C,loc=(-2.43,1.35,0),s=1.55,pot_color=(.94,.94,.92),leaf_color=(.18,.56,.28))
 K.prop_plant(C,loc=(2.65,1.8,0),s=1.35,pot_color=(.84,.56,.40),leaf_color=(.24,.66,.34))
 # Balões presos ao móvel.
 for i,(x,z,mat) in enumerate([(-2.55,2.65,pink),(2.65,2.55,gold),(-2.88,2.20,cur)]):
  ball("balao_ano_novo",(x,2.5,z),(.27,.25,.34),mat,32)
  C.fiber_tube([(x,2.5,z-.33),(x+.06,2.5,z-.85),(x-.02,2.5,1.15)],radius=.012,mat=cream,name="fio_balao")
 return dict(bed=bed)

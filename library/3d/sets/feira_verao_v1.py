"""set_feira_verao_v1 — feira de verão ao ar livre em massinha.
Variantes: feira_tarde (toldo azul e creme), feira_frutas (toldo coral e tarde dourada)."""
import math
import bpy
import clay3d as C
import scene_kit3d as K

VARIANTS={
 "feira_tarde":dict(sky=(.25,.65,.76),a=(.10,.43,.65),b=(.98,.91,.73),ground=(.77,.61,.40),sign="FEIRA DE VERÃO"),
 "feira_frutas":dict(sky=(.91,.57,.43),a=(.83,.29,.28),b=(1,.86,.61),ground=(.68,.49,.33),sign="FEIRA DE VERÃO"),
}

def empty(name,loc=(0,0,0),parent=None):
 o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent
 return o

def box(name,loc,size,mat,bevel=.04):
 return C.cube(loc=loc,scale=size,mat=mat,bevel=min(bevel,min(size)*.8),sub=0,name=name)

def ball(name,loc,scale,mat,seg=24):
 o=C.sphere(loc,1,mat,seg=seg,name=name);o.scale=scale;return o

def text(body,loc,size,mat,name="texto"):
 cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size
 cu.align_x="CENTER";cu.align_y="CENTER";cu.extrude=.008;cu.bevel_depth=.003
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(math.pi/2,0,0);cu.materials.append(mat)
 return o

def heart(name,loc,r,mat,parent=None):
 pts=[]
 for i in range(40):
  a=2*math.pi*i/40
  pts.append((16*math.sin(a)**3*r/17,(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))*r/17))
 verts=[(x,y,z) for y in (-.035,.035) for x,z in pts]
 faces=[tuple(range(39,-1,-1)),tuple(range(40,80))]+[(i,(i+1)%40,(i+1)%40+40,i+40) for i in range(40)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent;me.materials.append(mat)
 be=o.modifiers.new("arredondado","BEVEL");be.width=.02;be.segments=2
 return o

def star(name,loc,r,mat,parent=None):
 verts=[]
 for y in (-.035,.035):
  for i in range(10):
   a=math.pi/2+i*math.pi/5
   rr=r if i%2==0 else r*.46
   verts.append((math.cos(a)*rr,y,math.sin(a)*rr))
 faces=[tuple(range(9,-1,-1)),tuple(range(10,20))]+[(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent;me.materials.append(mat)
 return o

def tree(x,y,s,leaf,leaf2,wood):
 C.cylinder((x,y,.9*s),r=.13*s,depth=1.8*s,mat=wood,bevel=.03,sub=0,verts=20,name="feira_tronco")
 for dx,dz,r in [(0,2.15,.65),(-.43,1.85,.48),(.43,1.88,.50),(.05,2.6,.45)]:
  ball("feira_copa",(x+dx*s,y,dz*s),(r*s,r*.7*s,r*s),leaf if dx<=0 else leaf2,20)

def build_summer_fair(variant="feira_tarde",simple=False):
 v=VARIANTS[variant]
 M=lambda n,c:C.clay("foto_"+n,c,rough=.85)
 sky=M("parede",v["sky"])
 m=lambda n,c:C.clay("feira_"+n,c,rough=.85)
 cream=m("creme",(.99,.93,.78));a=m("toldo_a",v["a"]);b=m("toldo_b",v["b"])
 coral=m("coral",(.91,.35,.29));gold=m("amarelo",(.98,.73,.20))
 wood=m("madeira",(.52,.29,.16));wood2=m("madeira_clara",(.70,.43,.23))
 leaf=m("folha",(.20,.53,.29));leaf2=m("folha_clara",(.35,.66,.30))
 ink=m("tinta",(.17,.15,.28));cloud=m("nuvem",(.96,.94,.85))
 stone=m("pedra",tuple(x*.88 for x in v["ground"]))
 C.floor(color=v["ground"],z=0)
 box("feira_ceu",(0,4.0,4),(14,.12,9),sky,.01)

 # Colinas e árvores ao fundo.
 for x,w,h in [(-3.8,3.2,1.5),(-.5,3.8,1.15),(3.7,3.4,1.7)]:
  ball("feira_colina",(x,3.65,-.1),(w,.30,h),leaf if x<1 else leaf2,32)
 ball("feira_sol",(.0,3.78,4.35),(.48,.06,.48),gold,32)
 for x,z,s in [(-2.5,4.55,1),(2.45,4.35,.85),(-5,3.7,1.2),(5,4.8,1.1)]:
  for dx,dz,r in [(-.35,0,.25),(0,.12,.36),(.38,0,.26)]:
   ball("feira_nuvem",(x+dx*s,3.72,z+dz*s),(r*1.3*s,.08,r*.72*s),cloud,16)
 tree(-3.8,3.1,1.35,leaf,leaf2,wood)
 tree(3.9,3.15,1.45,leaf,leaf2,wood)

 # Piso de pedras arredondadas, rebaixado para não interferir nos pés.
 for row in range(5):
  for col in range(-4,5):
   x=col*.85+(row%2)*.40;y=-1.5+row*.85
   o=C.cylinder((x,y,-.025),r=1,depth=.025,mat=stone if (row+col)%3==0 else cream,bevel=.003,sub=0,verts=12,name="feira_pedra")
   o.scale=(.34,.30,1)

 # Barraca central.
 cy=2.25
 for x in (-1.85,1.85):
  C.cylinder((x,cy,1.75),r=.075,depth=3.5,mat=wood,bevel=.02,sub=0,verts=20,name="feira_poste")
 box("feira_balcao",(0,cy,.55),(1.85,.43,.55),wood2,.06)
 box("feira_tampo",(0,cy,1.13),(2.0,.52,.07),cream,.04)
 for i in range(7):
  x=-1.56+i*.52
  box("feira_ripa",(x,cy-.435,.55),(.20,.018,.43),wood,.025)
 box("feira_frente_placa",(0,cy-.47,.61),(.78,.035,.23),ink,.06)
 text("FARMANDO AURA",(0,cy-.515,.61),.15,cream,"feira_aura")

 n=10
 for i in range(n):
  x=-2.05+(i+.5)*4.1/n
  mat=a if i%2==0 else b
  o=box("feira_toldo",(x,cy+.05,3.55),(.205,.85,.065),mat,.035)
  o.rotation_euler.x=math.radians(12)
  box("feira_babado",(x,cy-.77,3.28),(.205,.045,.14),mat,.035)
  ball("feira_babado_ponta",(x,cy-.77,3.15),(.205,.05,.13),mat,16)
 # Placa 67 presa ao poste, visível no enquadramento vertical.
 box("feira_67_poste_moldura",(0,cy-.13,2.72),(.32,.05,.34),wood,.05)
 box("feira_67_poste",(0,cy-.19,2.72),(.27,.02,.29),coral,.04)
 text("67",(0,cy-.22,2.72),.32,cream,"feira_67_poste_texto")
 # Placa acima do toldo.
 box("feira_letreiro",(0,cy+.1,4.02),(1.38,.08,.27),wood,.07)
 box("feira_letreiro_miolo",(0,cy+.005,4.02),(1.28,.025,.20),cream,.04)
 text(v["sign"],(0,cy-.03,4.02),.24,ink,"feira_nome")

 if simple:return dict(wall=sky)

 # Caixotes de frutas sobre o balcão.
 fruits=[coral,gold,m("laranja",(.96,.47,.10))]
 for j,x in enumerate((-1.15,.05,1.18)):
  box("feira_caixote",(x,cy,1.30),(.43,.30,.11),wood,.035)
  for k in range(5):
   dx=-.27+(k%3)*.27;dz=.0 if k<3 else .19
   if k>=3:dx=-.13+(k-3)*.27
   fx=x+dx
   ball("feira_fruta",(fx,cy-.03,1.51+dz),(.135,.13,.13),fruits[j],16)
   o=ball("feira_frutafolha",(fx+.035,cy-.03,1.65+dz),(.055,.025,.022),leaf,10)
  box("feira_caixote_frente",(x,cy-.30,1.34),(.44,.035,.12),wood2,.025)

 # Barraca lateral menor e placas.
 lx=-2.45
 box("feira_cavalete_placa",(lx,1.55,1.30),(.50,.07,.55),wood,.06)
 box("feira_67",(lx,1.465,1.30),(.42,.025,.47),coral,.04)
 text("67",(lx,1.425,1.31),.52,cream,"feira_numero67")
 for dx in (-.32,.32):
  C.fiber_tube([(lx+dx,1.58,1.1),(lx+dx*1.2,1.50,0)],radius=.035,mat=wood,name="feira_cavalete")

 rx=3.0
 C.cylinder((rx,1.65,.04),r=.40,depth=.08,mat=wood,bevel=.02,sub=0,verts=32)
 C.cylinder((rx,1.65,.52),r=.065,depth=.95,mat=wood,bevel=.02,sub=0,verts=20)
 C.cylinder((rx,1.65,1.02),r=.58,depth=.08,mat=gold,bevel=.025,sub=0,verts=40)
 K.prop_mug(C,loc=(rx-.15,1.60,1.06),color=(.96,.94,.90),liquid_color=(.30,.17,.10),s=1.1)
 K.prop_plant(C,loc=(-2.15,.95,0),s=.85,pot_color=(.84,.40,.25),leaf_color=(.18,.56,.28))
 K.prop_plant(C,loc=(2.35,1.05,0),s=.85,pot_color=(.84,.40,.25),leaf_color=(.18,.56,.28))

 # Varal de bandeirinhas no alto.
 pts=[]
 for i in range(33):
  x=-4+8*i/32
  pts.append((x,1.65,4.95-.32*(1-(x/4)**2)))
 C.fiber_tube(pts,radius=.014,mat=ink,name="feira_varal")
 flags=[coral,gold,cream,a,leaf2]
 for i in range(15):
  x=-3.5+i*.5
  z=4.95-.32*(1-(x/4)**2)
  verts=[(x-.19,1.64,z),(x+.19,1.64,z),(x,1.64,z-.32)]
  me=bpy.data.meshes.new("feira_bandeira");me.from_pydata(verts,[],[(0,2,1),(0,1,2)]);me.update()
  o=bpy.data.objects.new("feira_bandeira",me);bpy.context.collection.objects.link(o)
  me.materials.append(flags[i%len(flags)])
  so=o.modifiers.new("espessura","SOLIDIFY");so.thickness=.015
 return dict(wall=sky)

build=build_summer_fair

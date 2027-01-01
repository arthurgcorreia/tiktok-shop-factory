"""set_foto_aniversario_v1 — sala de massinha decorada para fotos comemorativas.
Variantes: namoro_coral, festa_azul."""
import math
import bpy
import clay3d as C
import scene_kit3d as K

VARIANTS={
 "namoro_coral":dict(wall=(.96,.62,.49),panel=(.88,.43,.38),arch=(.99,.84,.62),accent=(.20,.57,.57),balloon=(.91,.31,.39),label="3 ANOS"),
 "festa_azul":dict(wall=(.43,.65,.88),panel=(.28,.46,.72),arch=(.77,.89,.96),accent=(.96,.66,.25),balloon=(.95,.48,.35),label="FESTA"),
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
 for i in range(48):
  a=2*math.pi*i/48
  x=16*math.sin(a)**3
  z=13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
  pts.append((x*r/17,z*r/17))
 verts=[(x,y,z) for y in (-.035,.035) for x,z in pts]
 faces=[tuple(range(47,-1,-1)),tuple(range(48,96))]
 faces += [(i,(i+1)%48,(i+1)%48+48,i+48) for i in range(48)]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent;me.materials.append(mat)
 be=o.modifiers.new("arredondado","BEVEL");be.width=.025;be.segments=3
 return o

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
 be=o.modifiers.new("arredondado","BEVEL");be.width=.025;be.segments=2
 return o

def build_photo_room(variant="namoro_coral",simple=False):
 v=VARIANTS[variant]
 M=lambda n,c,**kw:C.clay("foto_"+n,c,rough=.85,**kw)
 wall=M("parede",v["wall"]);panel=M("painel",v["panel"])
 cream=M("creme",(.99,.93,.79));arch=M("arco",v["arch"])
 accent=M("destaque",v["accent"]);red=M("vermelho",v["balloon"])
 wood=M("madeira",(.57,.32,.20));ink=M("tinta",(.19,.16,.29))
 gold=M("dourado",(.99,.77,.25));leaf=M("folha",(.23,.59,.36))
 C.floor(color=(.72,.48,.32),z=0)
 box("parede",(0,3.25,4),(12,.12,8),wall,.01)
 box("painel",(0,3.18,.55),(12,.08,.55),panel,.02)
 box("rodape",(0,3.08,.10),(12,.08,.10),cream,.02)

 # Arco decorativo central em uma única malha.
 outline=[(1.85,0.0),(-1.85,0.0)]
 outline=[]
 outline.append((-1.85,0.0))
 outline.append((1.85,0.0))
 for i in range(65):
  ang=math.pi*i/64
  outline.append((1.85*math.cos(ang),2.75+1.85*math.sin(ang)))
 n=len(outline)
 verts=[(x,y,z) for y in (2.99,3.11) for x,z in outline]
 faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
 faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 me=bpy.data.meshes.new("arco_central");me.from_pydata(verts,[],faces);me.update()
 ao=bpy.data.objects.new("arco_central",me);bpy.context.collection.objects.link(ao);me.materials.append(arch)
 ring=[]
 for i in range(33):
  a=math.pi*i/32
  ring.append((1.91*math.cos(a),2.96,2.75+1.91*math.sin(a)))
 C.fiber_tube([(1.91,2.96,0)]+ring+[(-1.91,2.96,0)],radius=.055,mat=cream,name="moldura_arco")

 rug=C.cylinder((0,.65,-.012),r=1,depth=.02,mat=accent,bevel=.004,sub=0,verts=64,name="tapete")
 rug.scale=(2.75,1.65,1)
 inner=C.cylinder((0,.65,-.008),r=1,depth=.02,mat=cream,bevel=.003,sub=0,verts=64,name="tapete_centro")
 inner.scale=(2.30,1.25,1)

 if simple:
  return dict(wall=wall)

 # Letreiro e corações fixos no arco.
 text(v["label"],(0,2.94,4.02),.43,red,"letreiro_aniversario")
 heart("coracao_grande",(0,2.94,3.35),.40,red)
 for side in (-1,1):
  heart("coracao_pequeno",(side*.85,2.94,3.52),.17,accent)
  for j in range(7):
   a=math.radians(15+j*10)
   x=side*1.91*math.cos(a);z=2.75+1.91*math.sin(a)
   o=ball("folha_arco",(x,2.88,z),(.11,.06,.21),leaf,16)
   o.rotation_euler.y=side*(.9-j*.15)
  for j in range(5):
   z=.65+j*.43
   o=ball("flor_arco",(side*1.91,2.87,z),(.14,.08,.14),gold if j%2 else red,16)
   ball("miolo_flor",(side*1.91,2.78,z),(.05,.03,.05),cream,12)

 # Quadros laterais com arte.
 box("quadro_67_moldura",(-2.65,3.08,3.15),(.53,.07,.62),cream,.07)
 box("quadro_67",(-2.65,2.99,3.15),(.45,.025,.54),accent,.05)
 text("67",(-2.65,2.94,3.17),.57,cream,"numero_67")
 box("quadro_aura_moldura",(2.65,3.08,3.25),(.57,.07,.65),cream,.07)
 box("quadro_aura",(2.65,2.99,3.25),(.49,.025,.57),ink,.05)
 star("estrela_aura",(2.65,2.94,3.48),.19,gold)
 text("FARMAR"+chr(10)+"AURA",(2.65,2.94,3.03),.17,cream,"farmar_aura")

 # Aparador com bolo, caneca e flores.
 box("aparador",(-2.65,1.85,.62),(.72,.38,.58),accent,.07)
 box("tampo_aparador",(-2.65,1.85,1.23),(.80,.44,.06),wood,.04)
 for x in (-3.0,-2.3):
  box("porta_aparador",(x,1.45,.63),(.31,.025,.43),cream,.04)
  ball("puxador",(x+(.20 if x< -2.65 else -.20),1.40,.65),(.045,.035,.045),gold,12)
 C.cylinder((-2.85,1.80,1.32),r=.32,depth=.05,mat=cream,bevel=.02,sub=0,verts=40)
 C.cylinder((-2.85,1.80,1.49),r=.25,depth=.30,mat=red,bevel=.04,sub=0,verts=40)
 C.cylinder((-2.85,1.80,1.66),r=.255,depth=.07,mat=cream,bevel=.025,sub=0,verts=40)
 for dx in (-.10,.10):
  C.cylinder((-2.85+dx,1.80,1.78),r=.022,depth=.18,mat=gold,bevel=.005,sub=0,verts=12)
  ball("chama",(-2.85+dx,1.80,1.91),(.033,.033,.055),gold,12)
 K.prop_mug(C,loc=(-2.18,1.67,1.29),color=(.96,.94,.90),liquid_color=(.30,.17,.10),s=1.1)

 # Câmera fotográfica em tripé, à direita.
 cx,cy=2.30,1.55
 for dx,dy in [(-.42,-.20),(.42,-.20),(0,.40)]:
  C.fiber_tube([(cx,cy,1.40),(cx+dx,cy+dy,.03)],radius=.035,mat=wood,name="perna_tripe")
 C.fiber_tube([(cx,cy,1.20),(cx,cy,1.65)],radius=.045,mat=ink,name="haste_tripe")
 box("camera_corpo",(cx,cy,1.82),(.34,.16,.22),ink,.07)
 box("camera_topo",(cx-.10,cy,2.07),(.12,.11,.06),gold,.025)
 C.cylinder((cx,cy-.20,1.82),r=.16,depth=.15,mat=cream,rot=(math.pi/2,0,0),bevel=.02,sub=0,verts=40)
 C.cylinder((cx,cy-.29,1.82),r=.105,depth=.05,mat=accent,rot=(math.pi/2,0,0),bevel=.01,sub=0,verts=40)
 box("flash",(cx+.22,cy-.17,1.94),(.065,.02,.045),gold,.015)

 # Balões presos a um peso.
 C.cylinder((-1.65,2.30,.10),r=.18,depth=.20,mat=wood,bevel=.04,sub=0,verts=24)
 for i,(x,z,mat) in enumerate([(-1.48,3.05,red),(-1.80,2.55,gold),(-1.32,2.48,accent)]):
  ball("balao",(x,2.35,z),(.23,.21,.29),mat,32)
  C.fiber_tube([(x,2.35,z-.28),(x+.03,2.33,(z+.2)/2),(-1.65,2.30,.20)],radius=.009,mat=cream,name="fio_balao")

 K.prop_plant(C,loc=(3.45,1.65,0),s=1.45,pot_color=(.84,.40,.25),leaf_color=(.18,.56,.28))
 # Caixa de presente genérica sobre o chão.
 box("presente",(1.72,2.35,.27),(.29,.25,.27),accent,.045)
 box("presente_tampa",(1.72,2.35,.55),(.32,.28,.055),cream,.025)
 box("fita_presente",(1.72,2.085,.28),(.055,.015,.28),gold,.01)
 for s in (-1,1):
  o=ball("laco_presente",(1.72+s*.10,2.35,.66),(.12,.06,.07),gold,16)
  o.rotation_euler.y=s*.4
 return dict(wall=wall)


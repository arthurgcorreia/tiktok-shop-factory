"""set_piscina_verao_v1 — beira de piscina de massinha e balcão de trabalho.
Variantes: piscina_turquesa, piscina_coral."""
import math
import bpy
import clay3d as C

VARIANTS={
 "piscina_turquesa":dict(wall=(.96,.53,.30),water=(.03,.57,.73),floor=(.87,.66,.43),accent=(.93,.28,.30),second=(.12,.53,.51)),
 "piscina_coral":dict(wall=(.60,.45,.85),water=(.06,.49,.80),floor=(.80,.58,.53),accent=(.98,.66,.15),second=(.86,.32,.46)),
}

def empty(name,loc=(0,0,0),parent=None):
 o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
 o.location=loc;o.parent=parent
 return o

def box(name,loc,size,mat,parent=None,bevel=.04):
 o=C.cube(loc=loc,scale=size,mat=mat,bevel=min(bevel,min(size)*.8),sub=0,name=name)
 o.parent=parent
 return o

def ball(name,loc,scale,mat,parent=None,seg=24):
 o=C.sphere(loc,1,mat,seg=seg,name=name);o.scale=scale;o.parent=parent
 return o

def cyl(name,loc,r,depth,mat,parent=None,r2=None,rot=(0,0,0),verts=32):
 o=C.cylinder(loc=loc,r=r,r2=r2,depth=depth,mat=mat,bevel=min(.025,depth*.2,r*.2),sub=0,verts=verts,rot=rot,name=name)
 o.parent=parent
 return o

def torus(name,loc,R,r,mat,parent=None,rot=(0,0,0),scale=(1,1,1)):
 bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=48,minor_segments=12,location=loc,rotation=rot)
 o=bpy.context.object;o.name=name;o.scale=scale;o.parent=parent
 C.assign(o,mat)
 for p in o.data.polygons:p.use_smooth=True
 return o

def text(body,loc,size,mat,name="texto",parent=None):
 cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size
 cu.align_x="CENTER";cu.align_y="CENTER";cu.extrude=.006
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(math.pi/2,0,0);o.parent=parent;cu.materials.append(mat)
 return o

def tube(name,pts,r,mat,parent=None):
 o=C.fiber_tube(pts,radius=r,mat=mat,name=name);o.parent=parent
 return o

def M(name,c,**kw):
 return C.clay(name,c,rough=kw.pop("rough",.8),**kw)

def flipflop(name,loc,mat,strap,rot=0,parent=None):
 r=empty(name,loc,parent);r.rotation_euler.z=rot
 ball(name+"_sola",(0,0,.045),(.19,.36,.045),mat,r)
 tube(name+"_tira",[(-.16,-.02,.06),(0,-.19,.19),(.16,-.02,.06)],.035,strap,r)
 tube(name+"_tira2",[(0,-.19,.19),(0,-.25,.07)],.03,strap,r)
 return r

def palm(x,y,s,Mts):
 r=empty("piscina_palmeira",(x,y,0))
 tube("piscina_tronco",[(x,y,0),(x+.12*s,y,1.5*s),(x+.05*s,y,3.3*s)],.16*s,Mts["wood"])
 for i in range(7):
  a=i*2*math.pi/7
  o=ball("piscina_folha",(x+.05*s+math.cos(a)*.62*s,y+math.sin(a)*.62*s,3.35*s),(.85*s,.25*s,.09*s),Mts["leaf" if i%2 else "leaf2"])
  o.rotation_euler=(0,.18,a)

def build_pool(variant="piscina_turquesa",work=False,slippers=True):
 v=VARIANTS[variant]
 m={k:M("piscina_"+k,c) for k,c in v.items()}
 m.update(cream=M("piscina_creme",(.99,.96,.86)),wood=M("piscina_madeira",(.67,.43,.25)),
  leaf=M("piscina_verde",(.22,.62,.32)),leaf2=M("piscina_verde2",(.36,.75,.36)),
  yellow=M("piscina_amarelo",(1,.79,.22)),pink=M("piscina_rosa",(.96,.43,.57)),
  white=M("piscina_branco",(.98,.98,.96)),dark=M("piscina_escuro",(.24,.25,.38)),
  sky=M("piscina_ceu",(.22,.57,.91)),ripple=M("piscina_onda",(.52,.91,.94)))
 if work:
  C.floor(color=(.86,.65,.48),z=0)
  box("trabalho_parede",(0,2.3,3.5),(10,.15,4.5),M("trabalho_parede",(.30,.62,.59)))
  for z in (1.5,2.8,4.1):
   box("trabalho_prateleira",(0,2.0,z),(3.8,.25,.07),m["wood"])
   for i in range(-4,5):
    col=[m["pink"],m["yellow"],m["accent"],m["cream"],m["second"]][(i+int(z*2))%5]
    h=.30+.08*((i+2)%3)
    box("trabalho_caixa",(i*.77,1.98,z+.07+h/2),(.25,.18,h/2),col,bevel=.05)
  # Balcão atrás da personagem não esconde seus pés.
  box("trabalho_balcao",(2.0,1.25,.65),(1.0,.45,.65),m["accent"],bevel=.08)
  box("trabalho_tampo",(2.0,1.25,1.34),(1.1,.52,.07),m["cream"])
  box("trabalho_placa",(-1.15,1.0,0.01),(.1,.1,.01),m["cream"]) if False else None
  cyl("trabalho_relogio",(0,2.12,5.25),.48,.10,m["cream"],rot=(math.pi/2,0,0))
  tube("trabalho_ponteiro",[(0,2.04,5.25),(0,2.04,5.57)],.025,m["dark"])
  tube("trabalho_ponteiro2",[(0,2.04,5.25),(.25,2.04,5.13)],.025,m["dark"])
  return dict(materials=m)

 C.floor(color=v["floor"],z=0)
 for i in range(-7,8):
  box("piscina_piso_junta",(i*.85,-.5,.002),(.012,2.0,.002),m["cream"],bevel=.001)
 sky=bpy.data.materials.new("piscina_ceu_sem_sombras");sky.use_nodes=True
 nt=sky.node_tree;nt.nodes.clear()
 em=nt.nodes.new("ShaderNodeEmission")
 em.inputs["Color"].default_value=C.srgb((.36,.65,.96));em.inputs["Strength"].default_value=1
 out=nt.nodes.new("ShaderNodeOutputMaterial");nt.links.new(em.outputs[0],out.inputs["Surface"])
 box("piscina_ceu",(0,5.0,12),(40,.1,20),sky)
 box("piscina_muro",(0,3.6,1.15),(10,.18,1.15),m["wall"],bevel=.06)
 box("piscina_muro_topo",(0,3.6,2.34),(10,.25,.09),m["cream"])
 # Piscina logo atrás da faixa onde os personagens ficam.
 box("piscina_borda",(0,1.75,.035),(10,1.12,.035),m["cream"],bevel=.025)
 box("piscina_agua",(0,1.78,.068),(10,.94,.018),m["water"],bevel=.015)
 for i in range(-6,7):
  for j in range(2):
   x=i*.78+(j%2)*.32;y=1.25+j*.72+(.12 if i%2 else 0)
   if y<2.65:
    tube("piscina_ondulacao",[(x-.22,y,.092),(x,y+.035,.092),(x+.22,y,.092)],.014,m["ripple"])
 # Escada da piscina.
 for x in (-2.25,-1.65):
  tube("piscina_escada",[(x,.72,0),(x,.72,.65),(x,.85,.86),(x,1.2,.86),(x,1.35,.55),(x,1.35,.08)],.045,m["white"])
 for z in (.25,.48):
  tube("piscina_degrau",[(-2.25,1.35,z),(-1.65,1.35,z)],.035,m["white"])
 # Boia flutuando.
 ring=empty("piscina_boia",(.95,1.75,.18))
 for i in range(8):
  a=i*2*math.pi/8
  o=ball("piscina_boia_parte",(math.cos(a)*.48,math.sin(a)*.48,0),(.28,.20,.16),m["pink"] if i%2 else m["white"],ring)
  o.rotation_euler.z=a+math.pi/2
 palm(-3.0,3.15,1.15,m);palm(3.1,3.1,1.25,m)
 # Guarda-sol no fundo direito.
 ux,uy=2.45,3.0
 cyl("piscina_guarda_haste",(ux,uy,2.0),.055,4.0,m["cream"])
 bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=1.55,radius2=.06,depth=.65,location=(ux,uy,4.15))
 o=bpy.context.object;o.name="piscina_guarda_sol";o.data.materials.append(m["accent"]);o.data.materials.append(m["cream"])
 for i,p in enumerate(o.data.polygons):p.material_index=i%2
 ball("piscina_guarda_ponta",(ux,uy,4.52),(.09,.09,.12),m["accent"])
 # Sol e nuvens.
 cyl("piscina_sol",(-2.30,4.75,4.90),.62,.06,m["yellow"],rot=(math.pi/2,0,0))
 for cx,cz in ((1.65,5.65),(-3.1,5.2),(3.5,5.5)):
  for j in range(3):
   ball("piscina_nuvem",(cx+(j-1)*.38,4.65,cz+(.12 if j==1 else 0)),(.43,.08,.24),m["white"])
 # Placas e decoração.
 box("piscina_placa",(-.05,3.38,4.55),(1.00,.06,.30),m["cream"],bevel=.06)
 text("FARMANDO AURA",(-.05,3.30,4.55),.21,m["dark"],"piscina_placa_texto")
 for sx in (-.75,.65):
  cyl("piscina_placa_suporte",(sx,3.43,3.40),.045,2.10,m["wood"])
 life=torus("piscina_salva_vidas",(-3.0,3.35,1.35),.43,.13,m["accent"],rot=(math.pi/2,0,0))
 # Bandeirinhas altas.
 pts=[]
 for i in range(13):
  x=-3.6+i*.6;z=3.55-.25*math.cos(i/12*math.pi*2)*.0-.28*(1-(x/3.6)**2)
  pts.append((x,3.25,z))
  me=bpy.data.meshes.new("piscina_bandeira")
  me.from_pydata([(x-.22,3.25,z),(x,3.25,z-.34),(x+.22,3.25,z)],[],[(0,1,2)])
  ob=bpy.data.objects.new("piscina_bandeira",me);bpy.context.collection.objects.link(ob)
  ob.data.materials.append([m["accent"],m["yellow"],m["second"]][i%3])
 tube("piscina_varal",pts,.012,m["cream"])
 # Vaso lateral.
 cyl("piscina_vaso",(-2.75,.55,.30),.28,.60,m["accent"],r2=.38)
 for i in range(5):
  a=i*2*math.pi/5
  o=ball("piscina_vaso_folha",(-2.75+math.cos(a)*.2,.55+math.sin(a)*.15,.85),(.14,.12,.43),m["leaf"])
  o.rotation_euler=(math.sin(a)*.4,math.cos(a)*.5,0)
 sl=None
 if slippers:
  sl=empty("cenario_Chinelos",(0.72,-.15,0))
  flipflop("piscina_chinelo1",(-.20,0,0),m["yellow"],m["accent"],-.15,sl)
  flipflop("piscina_chinelo2",(.23,.08,0),m["yellow"],m["accent"],.18,sl)
 return dict(materials=m,slippers=sl)

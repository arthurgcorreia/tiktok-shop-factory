"""prop_boca_chiclete_v1 — boca frontal de massinha com chiclete expressivo.
Variantes: rosa_morango, azul_menta. Não representa nenhum produto comercial."""
import math
import bpy
import clay3d as C

VARIANTS = {
 "rosa_morango": dict(gum=(.98,.30,.57), fade=(.62,.60,.62), lip=(.91,.32,.43)),
 "azul_menta": dict(gum=(.25,.65,.95), fade=(.65,.66,.66), lip=(.88,.38,.45)),
}

def empty(name, loc=(0,0,0), parent=None):
 o=bpy.data.objects.new(name,None)
 bpy.context.collection.objects.link(o)
 o.location=loc
 o.parent=parent
 return o

def par(o,p):
 if p is not None:o.parent=p
 return o

def ball(name,loc,scale,mat,parent=None,seg=28):
 o=C.sphere(loc,1,mat,seg=seg,name=name)
 o.scale=scale
 return par(o,parent)

def box(name,loc,size,mat,parent=None,bevel=.06):
 o=C.cube(loc=loc,scale=size,mat=mat,bevel=min(bevel,min(size)*.85),sub=0,name=name)
 for m in o.modifiers:
  if m.type=="BEVEL":m.segments=4
 return par(o,parent)

def tube(name,pts,r,mat,parent=None):
 cu=bpy.data.curves.new(name,"CURVE")
 cu.dimensions="3D";cu.bevel_depth=r;cu.bevel_resolution=4;cu.use_fill_caps=True
 sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(pts)-1)
 for b,p in zip(sp.bezier_points,pts):
  b.co=p;b.handle_left_type="AUTO";b.handle_right_type="AUTO"
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o)
 cu.materials.append(mat)
 return par(o,parent)

def text(body,loc,size,mat,name="texto",parent=None):
 cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size
 cu.align_x="CENTER";cu.align_y="CENTER";cu.extrude=.004
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(math.pi/2,0,0);cu.materials.append(mat)
 return par(o,parent)

def mats():
 M=lambda n,c,**kw:C.clay("bc_"+n,c,rough=.62,**kw)
 return dict(
  dark=M("interior",(.38,.10,.22)),
  deep=M("boca",(.20,.035,.075)),
  white=M("dente",(.98,.95,.85)),
  black=M("pupila",(.055,.045,.05)),
  green=M("bacteria",(.30,.80,.48)),
  greenlight=M("sabor",(.48,.91,.65)),
  iris=M("iris",(.20,.48,.25)),
  tongue=M("lingua",(.91,.32,.43)),
  pink=M("lingua_clara",(.96,.48,.56)),
  brown=M("mala",(.69,.40,.18)),
  yellow=M("comida",(.96,.70,.22)),
  blue=M("saliva",(.40,.78,.98)),
  stink=M("cheiro",(.65,.77,.23)),
  sweat=M("suor",(.55,.85,1.0),emission=.15),
 )

def build_gum(m,mat,loc=(0,-.05,1.40),scale=1.,parent=None):
 root=empty("Chiclete",loc,parent);root.scale=(scale,)*3
 body=empty("Chiclete_corpo",(0,0,0),root)
 box("Chiclete_bloco",(0,0,.94),(.78,.34,.94),mat,body,.23)
 for sx in (-1,1):
  ball("Chiclete_pe",(sx*.36,-.04,.07),(.25,.28,.12),mat,body)
 eyes=[];pupils=[];brows=[]
 for sx in (-1,1):
  eye=empty("Chiclete_olho",(sx*.34,-.35,1.36),body)
  ball("Chiclete_esclera",(0,0,0),(.285,.12,.31),m["white"],eye)
  pup=empty("Chiclete_pupila",(sx*-.025,-.115,.065),eye)
  ball("Chiclete_iris",(0,0,0),(.145,.045,.17),m["iris"],pup)
  ball("Chiclete_centro",(0,-.035,0),(.085,.035,.11),m["black"],pup)
  ball("Chiclete_brilho",( -.035,-.07,.055),(.043,.022,.048),m["white"],pup,16)
  brow=empty("Chiclete_sobrancelha",(sx*.32,-.37,1.73),body)
  tube("Chiclete_sobrancelha_curva",[(-.19,0,-sx*.065),(0,0,0),(.19,0,sx*.065)],.035,m["dark"],brow)
  eyes.append(eye);pupils.append(pup);brows.append(brow)
 mouth=empty("Chiclete_boca",(0,-.35,.62),body)
 ball("Chiclete_boca_aberta",(0,0,0),(.31,.07,.36),m["deep"],mouth)
 ball("Chiclete_linguinha",(0,-.065,-.21),(.20,.035,.11),m["tongue"],mouth)
 arms={}
 for side,sx in (("L",-1),("R",1)):
  arm=empty("Chiclete_braco_"+side,(sx*.75,0,.95),body)
  tube("Chiclete_braco_curva",[(0,0,0),(sx*.27,-.02,.05),(sx*.36,-.06,.36)],.105,mat,arm)
  ball("Chiclete_mao",(sx*.36,-.06,.40),(.15,.14,.17),mat,arm)
  arms[side]=arm
 sweat=[]
 for sx,z in ((-1,1.83),(1,1.66)):
  d=ball("Chiclete_suor",(sx*.91,-.28,z),(.065,.05,.12),m["sweat"],body,20)
  sweat.append(d)
 return dict(root=root,body=body,eyes=eyes,pupils=pupils,brows=brows,mouth=mouth,arms=arms,sweat=sweat,mat=mat)

def build_germ(name,m,loc,scale=1.,parent=None,suitcase=False,color=None):
 root=empty(name,loc,parent);root.scale=(scale,)*3
 mat=color or m["green"]
 body=ball(name+"_corpo",(0,0,.28),(.25,.21,.28),mat,root)
 for sx in (-1,1):
  ball(name+"_olho",(sx*.09,-.18,.36),(.085,.045,.10),m["white"],root,18)
  ball(name+"_pupila",(sx*.09,-.222,.36),(.041,.025,.052),m["black"],root,16)
  for z in (.20,.43):
   ball(name+"_nub",(sx*.23,0,z),(.085,.08,.085),mat,root,16)
  ball(name+"_pe",(sx*.12,-.02,.045),(.11,.14,.065),mat,root,18)
 ball(name+"_nub_topo",(0,0,.56),(.08,.08,.08),mat,root,18)
 ball(name+"_sorriso",(0,-.205,.21),(.085,.035,.065),m["deep"],root,18)
 if suitcase:
  tube(name+"_braco",[(.20,0,.29),(.34,-.03,.22),(.39,-.06,.29)],.055,mat,root)
  box(name+"_mala",(.40,-.08,.16),(.15,.10,.14),m["brown"],root,.035)
  tube(name+"_alca",[(.33,-.08,.29),(.33,-.08,.36),(.47,-.08,.36),(.47,-.08,.29)],.025,m["brown"],root)
 return root

def build_cloud(name,m,loc,scale=1.,parent=None):
 root=empty(name,loc,parent);root.scale=(scale,)*3
 for i,(x,z,r) in enumerate([(-.36,0,.27),(-.10,.17,.36),(.23,.10,.32),(.43,-.07,.23),(0,-.10,.32)]):
  ball(name+"_tufo",(x,0,z),(r,r*.65,r*.78),m["stink"],root,22)
 return root

def build_meter(m,loc=(0,-.65,4.98),parent=None):
 root=empty("Medidor_SABOR",loc,parent)
 box("Medidor_fundo",(0,.04,0),(1.65,.09,.25),m["deep"],root,.12)
 label=text("SABOR",(-1.17,-.08,0),.265,m["white"],"Medidor_rotulo",root)
 mat=C.clay("bc_medidor",(.30,.85,.43),rough=.5,emission=.25)
 fill=empty("Medidor_preenchimento",(-.60,-.08,0),root)
 length=2.10
 box("Medidor_barra",(length/2,0,0),(length/2,.045,.14),mat,fill,.04)
 return dict(root=root,fill=fill,mat=mat,label=label)

def build_gum_mouth(variant="rosa_morango",layout="frontal",thieves=True,meter=True,gum=True):
 v=VARIANTS[variant];m=mats()
 root=empty("prop_boca_chiclete",(0,0,0))
 gummat=C.clay("bc_chiclete",v["gum"],rough=.58)
 dark=m["dark"]
 box("Boca_fundo",(0,1.25,2.6),(6,.25,6),dark,root,.1)
 # Laterais arredondadas dão profundidade à cavidade.
 for i in range(7):
  x=-3+i
  ball("Boca_parede",(x,1.0,2.65),(.65,.32,1.65),C.clay("bc_parede_%d"%i,(.48+.025*(i%2),.14,.27),rough=.7),root)
 lip=C.clay("bc_labio",v["lip"],rough=.55)
 gumline=C.clay("bc_gengiva",(.97,.43,.49),rough=.55)
 box("Boca_labio_superior",(0,.05,6.15),(6,.65,1.65),lip,root,.3)
 box("Boca_gengiva_superior",(0,-.20,4.48),(6,.45,.20),gumline,root,.15)
 box("Boca_labio_inferior",(0,.05,-.60),(6,.7,1.05),lip,root,.3)
 upper=empty("Boca_arcada_superior",(0,0,0),root)
 lower=empty("Boca_arcada_inferior",(0,0,0),root)
 if layout=="tongue":
  # Língua ampla e inclinada para mostrar restos no fundo.
  for i in range(7):
   x=-3+i
   box("Boca_dente_superior",(x,.05,4.12),(.43,.34,.48),m["white"],upper,.18)
  ball("Boca_lingua",(0,.05,.85),(3.1,1.25,1.10),m["pink"],root,48)
  for row in range(4):
   for col in range(-4,5):
    x=col*.55+(row%2)*.2;z=1.75-row*.43
    # Superfície frontal aproximada da língua.
    yy=.05-1.25*math.sqrt(max(.05,1-(x/3.1)**2-((z-.85)/1.10)**2))
    ball("Boca_papila",(x,yy,.0+z),(.055,.035,.035),m["tongue"],root,12)
 else:
  for i in range(-3,4):
   x=i*.78
   curve=.07*(i/3)**2
   box("Boca_dente_superior",(x,-.30+curve,4.10),(.365,.38,.48),m["white"],upper,.18)
   box("Boca_dente_inferior",(x,-.30+curve,.88),(.365,.38,.43),m["white"],lower,.18)
  box("Boca_gengiva_inferior",(0,-.10,.40),(6,.65,.25),gumline,root,.18)
  ball("Boca_lingua",(0,.45,1.38),(2.8,.70,.30),m["pink"],root,40)

 out=dict(root=root,m=m,gummat=gummat,colors=v,upper=upper,lower=lower)
 if gum:
  out["gum"]=build_gum(m,gummat,loc=(0,.05,1.30 if layout!="tongue" else 1.65),scale=1.,parent=root)
 out["thieves"]=[]
 if thieves:
  for i,(x,y,z,s) in enumerate([(-1.43,-.40,2.95,.95),(1.40,-.42,2.35,1.0),(1.48,-.30,3.15,.68),(-1.48,-.48,1.95,.72)]):
   out["thieves"].append(build_germ("Ladrao_%d"%i,m,(x,y,z),s,root,suitcase=True))
 out["flavor"]=[]
 for i,(x,z) in enumerate([(-1.05,3.35),(-1.75,2.55),(-1.12,1.65),(1.10,3.43),(1.82,1.75),(1.02,1.55),(-.85,3.50),(.72,1.43)]):
  out["flavor"].append(ball("Sabor_%d"%i,(x,-.55,z),(.065,.065,.065),m["greenlight"],root,16))
 if meter:out["meter"]=build_meter(m,parent=root)
 return out

"""prop_pe_pele_diorama_v1 — pé de massinha e corte explicativo da pele do pé.
Variantes: pele_clara, pele_morena. Não representa o produto anunciado."""
import math, random
import bpy
import clay3d as C
from piscina_verao_v1 import empty, box, ball, cyl, tube, torus, M

VARIANTS={
 "pele_clara":dict(skin=(.96,.72,.57),skin2=(.91,.59,.47),bg=(.25,.65,.65),wall=(.35,.72,.70)),
 "pele_morena":dict(skin=(.69,.45,.31),skin2=(.59,.36,.25),bg=(.57,.43,.80),wall=(.66,.53,.86)),
}

def backdrop(variant="pele_clara",warm=False):
 v=VARIANTS[variant]
 bg=(.91,.55,.35) if warm else v["bg"]
 wall=(.96,.66,.43) if warm else v["wall"]
 C.floor(color=bg,z=0)
 box("diorama_fundo",(0,2.0,3.5),(10,.15,5),M("diorama_fundo",wall))
 deco=M("diorama_disco",bg)
 cyl("diorama_disco",(0,1.78,2.45),2.35,.08,deco,rot=(math.pi/2,0,0),verts=64)
 base=M("diorama_base",(.99,.94,.82))
 cyl("diorama_base",(0,0,.15),1.85,.30,base,verts=64)
 

def droplet(name,loc,s,mat,parent=None):
 r=empty(name,loc,parent)
 ball(name+"_corpo",(0,0,0),(s,s*.8,s),mat,r)
 cyl(name+"_ponta",(0,0,s*.85),s*.72,s*1.1,mat,r,r2=.015,verts=20)
 return r

def build_foot(variant="pele_clara",rough=True):
 v=VARIANTS[variant];backdrop(variant,warm=not rough)
 skin=M("pe_pele",v["skin"],sss=.08)
 dry=M("pe_ressecado",(.99,.91,.72))
 dry2=M("pe_ressecado2",(.65,.39,.23))
 crack=M("pe_rachadura",(.40,.23,.16))
 nail=M("pe_unha",(.99,.87,.79),rough=.45)
 root=empty("diorama_Pé",(0,0,.30))
 root.rotation_euler.z=math.radians(-12)
 # Silhueta lateral contínua: perna, calcanhar, sola e peito do pé.
 outline=[
 (-1.02,3.15),(-1.03,2.30),(-1.08,1.55),(-1.30,1.05),(-1.43,.55),
 (-1.30,.18),(-.95,.04),(-.35,.08),(.15,.17),(.65,.08),(1.20,.05),
 (1.40,.25),(1.37,.53),(1.05,.72),(.55,.91),(.12,1.25),(-.10,1.70),
 (-.16,2.35),(-.16,3.15)]
 # Suaviza o contorno por subdivisão de Chaikin.
 for _ in range(3):
  nxt=[]
  for i,p0 in enumerate(outline):
   p1=outline[(i+1)%len(outline)]
   nxt += [(p0[0]*.75+p1[0]*.25,p0[1]*.75+p1[1]*.25),(p0[0]*.25+p1[0]*.75,p0[1]*.25+p1[1]*.75)]
  outline=nxt
 N=len(outline)
 verts=[]
 rings=[(-.62,.72),(-.55,.90),(-.38,1.0),(.38,1.0),(.55,.90),(.62,.72)]
 for y,k in rings:
  for x,z in outline:
   zz=1.55+(z-1.55)*(.94+.06*k)
   # Mantém a parte superior da perna fechada e larga.
   verts.append((-.1+(x+.1)*(.88+.12*k),y,zz))
 faces=[]
 faces.append(tuple(range(N-1,-1,-1)))
 for r in range(len(rings)-1):
  for i in range(N):
   j=(i+1)%N
   faces.append((r*N+i,r*N+j,(r+1)*N+j,(r+1)*N+i))
 faces.append(tuple((len(rings)-1)*N+i for i in range(N)))
 me=bpy.data.meshes.new("pe_corpo");me.from_pydata(verts,[],faces);me.update()
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 body=bpy.data.objects.new("pe_corpo",me);bpy.context.collection.objects.link(body);body.parent=root
 me.materials.append(skin)
 for p in me.polygons:p.use_smooth=True
 sub=body.modifiers.new("macio","SUBSURF");sub.levels=2;sub.render_levels=2
 # Dedos agrupados na ponta do pé, do maior (frente) ao menor (fundo).
 toes=[(1.40,-.38,.34,.31),(1.43,-.08,.39,.255),(1.35,.18,.39,.215),(1.24,.39,.38,.18),(1.10,.53,.36,.145)]
 for i,(x,y,z,rr) in enumerate(toes):
  ball(f"pe_dedo{i}",(x,y,z),(rr*1.12,rr*.92,rr),skin,root,24)
  ball(f"pe_unha{i}",(x+rr*.55,y-rr*.30,z+rr*.65),(rr*.48,rr*.52,rr*.20),nail,root,16)
 shorts=M("pe_bermuda",(.95,.45,.43))
 box("pe_barra_bermuda",(-.59,0,3.10),(.57,.72,.30),shorts,root,bevel=.12)
 flakes=[]
 if rough:
  rnd=random.Random(8)
  for row in range(4):
   for col in range(5):
    x=-1.32+col*.36+(row%2)*.10
    z=.25+row*.30
    # Superfície aproximada do calcanhar e da parte de baixo.
    pts=[]
    # Projeção por raio será feita depois de atualizar a cena.
    f=empty("pe_placa",(x,-.70,z),root)
    o=box("pe_placa_massa",(0,0,0),(.15+rnd.random()*.035,.055,.115+rnd.random()*.025),dry if (row+col)%3 else dry2,f,bevel=.055)
    o.rotation_euler.y=rnd.uniform(-.35,.35)
    flakes.append(f)
  bpy.context.view_layer.update()
  # Posiciona cada placa na superfície frontal do pé usando raios no espaço local.
  inv=root.matrix_world.inverted()
  from mathutils import Vector
  deps=bpy.context.evaluated_depsgraph_get()
  foot=[o for o in root.children if o.name.startswith("pe_corpo")]
  for f in list(flakes):
   hits=[]
   for o in foot:
    oi=o.matrix_world.inverted()
    origin=oi@(root.matrix_world@Vector((f.location.x,-4,f.location.z)))
    direction=(oi.to_3x3()@root.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
    ok,loc,no,idx=o.ray_cast(origin,direction)
    if ok:
     local=inv@(o.matrix_world@loc)
     hits.append((local.y,o,no))
   if not hits:
    f.hide_render=True;f.hide_viewport=True
    for c in f.children:c.hide_render=True;c.hide_viewport=True
    flakes.remove(f);continue
   y,o,no=min(hits,key=lambda h:h[0])
   f.location.y=y-.025
   n=(root.matrix_world.to_3x3().inverted()@o.matrix_world.to_3x3()@no).normalized()
   f.rotation_mode="QUATERNION"
   f.rotation_quaternion=Vector((0,-1,0)).rotation_difference(n)
 drops=[]
 cream=M("pe_hidratante",(.99,.97,.88),rough=.35)
 if not rough:
  for i in range(3):
   drops.append(droplet("pe_hidratante"+str(i),(-.65+i*.55,-.1,2.0),.16,cream))
 return dict(root=root,flakes=flakes,drops=drops)

def build_skin(variant="pele_clara",warm=False):
 v=VARIANTS[variant];backdrop(variant,warm=warm)
 derm=M("pele_derme",(.91,.47,.45))
 derm2=M("pele_derme2",(.97,.59,.53))
 live=M("pele_viva",(.99,.76,.62))
 dry=M("pele_morta",(.91,.72,.43))
 dry2=M("pele_morta2",(.82,.59,.34))
 dry3=M("pele_morta3",(.96,.81,.53))
 root=empty("diorama_Pele",(0,0,.30))
 box("pele_derme_bloco",(0,0,.65),(1.65,1.0,.65),derm,root,bevel=.16)
 box("pele_viva_bloco",(0,0,1.43),(1.65,1.0,.22),live,root,bevel=.12)
 rnd=random.Random(4)
 for i in range(7):
  x=-1.35+i*.45
  for j in range(2):
   ball("pele_celula_interna",(x+(j%2)*.12,-1.005,.35+j*.53),(.15,.035,.10),derm2,root,16)
 for i in range(8):
  box("pele_celula_viva",(-1.40+i*.40,-1.0,1.44),(.18,.035,.15),M("pele_viva_celula",(.96,.67,.54)) if i==0 else live,root,bevel=.05)

 layers=[];flakes=[]
 for row in range(3):
  layer=empty(f"pele_camada{row}",(0,0,1.65+row*.36),root)
  layers.append(layer)
  for col in range(7):
   for depth in range(3):
    x=-1.40+col*.465
    y=-.66+depth*.66
    mat=[dry,dry2,dry3][(row+col+depth)%3]
    f=empty(f"pele_escama_{row}_{col}_{depth}",(x,y,.18),layer)
    h=.18+(.035 if (col+row)%2 else 0)
    o=box("pele_escama_massa",(0,0,0),(.225,.32,h),mat,f,bevel=.07)
    flakes.append(dict(obj=f,row=row,col=col,depth=depth,base=tuple(f.location)))

 red=M("pele_seta",(.94,.31,.30))
 arrows=[]
 for x in (-.95,0,.95):
  a=empty("pele_seta",(x,-.25,3.65),root)
  cyl("pele_seta_haste",(0,0,.38),.10,.65,red,a)
  cyl("pele_seta_ponta",(0,0,0),.27,.38,red,a,r2=.015,rot=(math.pi,0,0))
  # Cone padrão tem raio maior na base; inverter deixa a ponta para baixo.
  arrows.append(a)

 fm=M("lixa_cabo",(.23,.56,.75))
 abrasive=M("lixa_abrasivo",(.39,.36,.43))
 file=empty("diorama_Lixa",(0,-.15,3.15),root)
 box("lixa_corpo",(0,0,.13),(1.05,.58,.13),fm,file,bevel=.10)
 box("lixa_face",(0,0,-.01),(.98,.53,.06),abrasive,file,bevel=.04)
 box("lixa_cabo",(1.35,0,.16),(.40,.18,.12),fm,file,bevel=.10)

 lilac=M("pele_gota_lilas",(.57,.39,.91),rough=.3)
 water=M("pele_gota_agua",(.20,.66,.91),rough=.3)
 drops={"acid":[],"water":[]}
 for kind,mat in (("acid",lilac),("water",water)):
  for i in range(7):
   drops[kind].append(droplet(f"pele_{kind}{i}",(-1.35+i*.45,-.65,3.6),.16,mat,root))
 return dict(root=root,layers=layers,flakes=flakes,arrows=arrows,file=file,drops=drops,dry=[dry,dry2,dry3])

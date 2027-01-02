"""prop_poro_cravo_corte_v1 — diorama anatômico de um poro e da formação do cravo."""
import math, random
import bpy
import clay3d as C
from boca_chiclete_v1 import empty, ball, box, tube

VARIANTS={
 "pele_clara":dict(dermis=(.96,.57,.48),deep=(.88,.43,.39),epidermis=(1.0,.77,.62),pore=(.49,.23,.25),bg=(.40,.73,.76)),
 "pele_morena":dict(dermis=(.76,.43,.30),deep=(.62,.32,.24),epidermis=(.88,.59,.41),pore=(.34,.17,.15),bg=(.64,.60,.84)),
}

def build(variant="pele_morena"):
 v=VARIANTS[variant]
 C.floor(color=v["bg"],z=0)
 bg=C.clay("poro_fundo",v["bg"],rough=.9)
 box("poro_fundo",(0,2,3),(12,.15,5),bg)
 derm=C.clay("poro_derme",v["dermis"],rough=.8)
 deep=C.clay("poro_derme_profunda",v["deep"],rough=.8)
 epi=C.clay("poro_epiderme",v["epidermis"],rough=.72)
 inside=C.clay("poro_interior",v["pore"],rough=.9)
 oilm=C.clay("poro_oleosidade",(.98,.70,.10),rough=.35,coat=.2)
 flakem=C.clay("poro_pele_morta",(.98,.94,.80),rough=.9)
 plugm=C.clay("poro_tampao",(.96,.77,.34),rough=.65)
 tipm=C.clay("poro_ponta",(.96,.77,.34),rough=.65)
 gland=C.clay("poro_glandula",(.98,.83,.40),rough=.7)

 root=empty("Pele")
 box("poro_base",(0,.35,.13),(1.55,.85,.13),deep,root,.08)
 box("poro_traseira",(0,.85,1.35),(1.50,.30,1.25),deep,root,.15)
 box("poro_canal",(0,.48,1.45),(.43,.12,1.02),inside,root,.18)
 for sx in [-1,1]:
  box("poro_lateral",(sx*.96,.12,1.25),(.54,.68,1.12),derm,root,.16)
  box("poro_epiderme",(sx*.96,.12,2.35),(.55,.70,.17),epi,root,.13)
  # Camadas superficiais em pequenas placas.
  for j in range(4):
   x=sx*(.56+j*.26)
   ball("poro_celula",(x,-.565,2.35),(.12,.035,.095),flakem if j%2 else epi,root,16)
 box("poro_inferior",(0,.12,.43),(.46,.68,.30),derm,root,.16)
 # Fundo arredondado do canal.
 ball("poro_fundo_canal",(0,.34,.83),(.40,.10,.35),inside,root,32)
 # Glândula sebácea ligada ao canal.
 for sx in [-1]:
  tube("poro_ducto",[(sx*1.05,-.60,1.15),(sx*.72,-.60,1.18),(sx*.40,-.55,1.30)],.10,gland,root)
  for dx,dz,r in [(-1.18,1.08,.18),(-1.02,1.27,.20),(-1.00,.98,.18),(-1.22,1.30,.15)]:
   ball("poro_glandula",(dx,-.60,dz),(r,.10,r),gland,root,24)
 # Pequenos detalhes do tecido, sem rostos.
 rnd=random.Random(7)
 for i in range(14):
  sx=-1 if i%2==0 else 1
  x=sx*rnd.uniform(.58,1.35);z=rnd.uniform(.40,2.05)
  if sx<0 and .8<z<1.5:continue
  o=ball("poro_tecido",(x,-.565,z),(rnd.uniform(.08,.17),.018,.035),deep,root,16)
  o.rotation_euler.y=rnd.uniform(-.5,.5)

 oils=[]
 for i in range(7):
  o=empty("Oleosidade_"+str(i),(0,-.10,0),root)
  ball("oleosidade_gota",(0,0,0),(.15,.15,.17),oilm,o,24)
  ball("oleosidade_ponta",(0,0,.10),(.085,.09,.13),oilm,o,20)
  oils.append(o)
 flakes=[]
 for i in range(6):
  o=empty("Pele_morta_"+str(i),(0,-.12,0),root)
  f=box("flocos_pele",(0,0,0),(.16,.055,.055),flakem,o,.035)
  f.rotation_euler=(0,.35*(i%3-1),0)
  flakes.append(o)
 plug=empty("Tampao",(0,-.04,.72),root)
 ball("tampao_corpo",(0,0,.85),(.39,.33,.91),plugm,plug,40)
 for i in range(8):
  a=i*2.399
  x=.22*math.cos(a);z=.35+(i/7)*1.05
  ball("tampao_mistura",(x,-.30,z),(.10 if i%2 else .075,.055,.055 if i%2 else .09),flakem if i%2 else oilm,plug,16)
 tip=empty("Tampao_ponta",(0,-.06,2.43),root)
 ball("tampao_ponta_clara",(0,0,0),(.43,.36,.27),plugm,tip,40)
 dark=C.clay("poro_ponta_escura",(.12,.065,.045),rough=.8)
 tipdark=ball("tampao_ponta_escura",(0,-.015,.015),(.438,.37,.278),dark,tip,40)
 return dict(root=root,oils=oils,flakes=flakes,plug=plug,tip=tip,tipDark=tipdark)

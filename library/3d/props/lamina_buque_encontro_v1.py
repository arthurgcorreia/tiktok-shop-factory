"""prop_lamina_buque_encontro_v1 — buquê e lâmina descartável genérica (não é o produto anunciado)."""
import math
import clay3d as C
from boca_chiclete_v1 import empty, ball, box, tube

VARIANTS={
 "buque_girassol":dict(petal=(1.0,.73,.12),center=(.40,.20,.08),wrap=(.95,.43,.43),handle=(.25,.62,.67)),
 "buque_rosas":dict(petal=(.94,.25,.38),center=(.69,.12,.25),wrap=(.96,.91,.77),handle=(.40,.38,.76)),
}

def bouquet(variant="buque_girassol"):
 v=VARIANTS[variant]
 root=empty("Buque")
 petal=C.clay("buque_petala",v["petal"],rough=.75)
 center=C.clay("buque_centro",v["center"],rough=.8)
 wrap=C.clay("buque_papel",v["wrap"],rough=.85)
 leaf=C.clay("buque_folha",(.24,.59,.30),rough=.8)
 ribbon=C.clay("buque_laco",(.99,.94,.80),rough=.7)
 tube("buque_cabo",[(0,0,-.18),(0,0,.40)],.045,leaf,root)
 for i,(x,y,z,r) in enumerate([(-.25,0,.48,.17),(.25,.01,.49,.17),(0,-.04,.72,.19),(0,-.13,.42,.17),(-.15,.06,.70,.13),(.17,.06,.69,.13)]):
  tube("buque_haste",[(0,0,.05),(x*.5,y*.5,.25),(x,y,z)],.018,leaf,root)
  for j in range(8):
   a=j*math.pi/4
   o=ball("buque_petala",(x+math.cos(a)*r*.62,y,z+math.sin(a)*r*.62),(r*.46,.035,r*.27),petal,root,16)
   o.rotation_euler.y=-a
  ball("buque_miolo",(x,y-.035,z),(r*.38,.05,r*.38),center,root,20)
 for sx in [-1,1]:
  o=ball("buque_folha",(sx*.31,.03,.30),(.18,.04,.075),leaf,root,20);o.rotation_euler.y=-sx*.55
  o=ball("buque_papel",(sx*.11,-.09,.20),(.20,.10,.29),wrap,root,24);o.rotation_euler.y=sx*.38
 ball("buque_laco",(0,-.19,.08),(.12,.045,.055),ribbon,root,20)
 return root

def disposable_razor(variant="buque_girassol"):
 """Lâmina descartável simples, usada apenas para representar o método antigo."""
 v=VARIANTS[variant]
 root=empty("LaminaDescartavelGenerica")
 handle=C.clay("lamina_cabo",v["handle"],rough=.65)
 silver=C.clay("lamina_metal",(.78,.82,.86),rough=.3,coat=.2)
 white=C.clay("lamina_borda",(.97,.95,.88),rough=.7)
 box("lamina_cabo",(0,0,.02),(.065,.055,.25),handle,root,.045)
 box("lamina_pescoco",(0,0,.29),(.045,.04,.10),handle,root,.025)
 box("lamina_cabeca",(0,0,.40),(.23,.065,.085),white,root,.035)
 for z in [.375,.425]:
  box("lamina_fio",(0,-.065,z),(.19,.012,.012),silver,root,.005)
 return root

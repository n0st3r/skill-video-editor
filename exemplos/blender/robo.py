"""Modelo de robô montável peça por peça (de um projeto real). Importado por robo_still.py.
`corpo()` monta e devolve as juntas; `aramado()` faz a versão em arame para a animação de modelagem."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from comum import *
MODO=ARG[0] if ARG else ""
def rmat(n,cor,rug,metal=0.,coat=0.,suj=.0):
  """material com leve variação de rugosidade e sujeira"""
  m=mat(n,cor,rug,metal,coat);nt=m.node_tree;b=next(x for x in nt.nodes if x.type=="BSDF_PRINCIPLED");no=nt.nodes.new("ShaderNodeTexNoise");no.inputs["Scale"].default_value=2.2;no.inputs["Detail"].default_value=6;tc=nt.nodes.new("ShaderNodeTexCoord");nt.links.new(tc.outputs["Object"],no.inputs["Vector"])
  mr=nt.nodes.new("ShaderNodeMapRange");mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.7;mr.inputs[3].default_value=max(.03,rug-.09);mr.inputs[4].default_value=rug+.16;nt.links.new(no.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],b.inputs["Roughness"])
  if suj:
    mx=nt.nodes.new("ShaderNodeMix");mx.data_type="RGBA";r=nt.nodes.new("ShaderNodeValToRGB");r.color_ramp.elements[0].position=.52;r.color_ramp.elements[1].position=.78;r.color_ramp.elements[0].color=(0,0,0,1);r.color_ramp.elements[1].color=(suj,suj,suj,1);n2=nt.nodes.new("ShaderNodeTexNoise");n2.inputs["Scale"].default_value=1.1;n2.inputs["Detail"].default_value=9;n2.inputs["Roughness"].default_value=.68;nt.links.new(tc.outputs["Object"],n2.inputs["Vector"]);nt.links.new(n2.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],mx.inputs["Factor"])
    c=b.inputs["Base Color"].default_value;A_=[i for i in mx.inputs if i.type=="RGBA"];A_[0].default_value=c;A_[1].default_value=(c[0]*.42,c[1]*.38,c[2]*.35,1);nt.links.new([o for o in mx.outputs if o.type=="RGBA"][0],b.inputs["Base Color"])
  return m
OR=rmat("or","#DC6B40",.36,0,.45,.55);CR=rmat("cr","#EFE8DB",.38,0,.35,.5);GR=rmat("gr","#2B2D31",.42,.75,0);GR2=rmat("gr2","#4A4D53",.38,.85,0);VI=mat("vi",(.004,.005,.007),.16,0,.12);OL=mat("ol","#FFF3E2",.3,0,0,2.2,"#FFE9CC");EM=mat("em","#E8602C",.3,0,0,1.15,"#FF6A2A")
CLAY=mat("clay",(.42,.42,.43),.62);FIO=mat("fio",(.0,.0,.0),.6,0,0,3.2,"#FF8A4C")
PEC=[];FIOS=[]
def fim(o,m,pai,bev,seg,nome):
  o.name=nome;o.data.materials.clear();o.data.materials.append(m)
  if bev:k=o.modifiers.new("b","BEVEL");k.width=bev;k.segments=seg;k.limit_method="ANGLE";k.angle_limit=.6
  for p in o.data.polygons:p.use_smooth=True
  w=o.modifiers.new("w","WEIGHTED_NORMAL");w.keep_sharp=False
  if pai:o.parent=pai
  PEC.append(o);return o
def vazio(n,loc,pai=None):o=bpy.data.objects.new(n,None);S.collection.objects.link(o);o.location=loc;o.parent=pai;return o
def bloco(n,d,loc,m,pai,bev=.1,seg=5,rot=(0,0,0),taper=None):
  bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.data.transform(Matrix.Diagonal((*d,1)))
  if taper:
    for v in o.data.vertices:
      if v.co.z<0:v.co.x*=taper;v.co.y*=(1+taper)/2
  o.location=loc;o.rotation_euler=rot;return fim(o,m,pai,bev,seg,n)
def cil(n,r,h,loc,m,pai,eixo="Z",bev=.05,seg=3,v=48,r2=None):
  bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h);o=bpy.context.object
  if eixo=="X":o.data.transform(Matrix.Rotation(math.pi/2,4,"Y"))
  if eixo=="Y":o.data.transform(Matrix.Rotation(math.pi/2,4,"X"))
  o.location=loc;return fim(o,m,pai,bev,seg,n)
def esf(n,r,loc,m,pai,esc=(1,1,1)):bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=48,ring_count=24);o=bpy.context.object;o.data.transform(Matrix.Diagonal((*esc,1)));o.location=loc;return fim(o,m,pai,0,0,n)
def anel(n,R_,r,loc,m,pai,eixo="Z"):
  bpy.ops.mesh.primitive_torus_add(major_radius=R_,minor_radius=r,major_segments=56,minor_segments=14);o=bpy.context.object
  if eixo=="X":o.data.transform(Matrix.Rotation(math.pi/2,4,"Y"))
  if eixo=="Y":o.data.transform(Matrix.Rotation(math.pi/2,4,"X"))
  o.location=loc;return fim(o,m,pai,0,0,n)
def simb(r,esp,loc,m,ml,pai,rot=(0,0,0)):o=logo("claude",r,esp,.02,m,ml);o.location=loc;o.rotation_euler=rot;o.parent=pai;PEC.append(o);return o
def texto(s,tam,loc,m,pai,rot=(0,0,0),esp=.05):
  o=letra(s,tam,esp,.004,m,m);o.data.transform(Matrix.Translation((-o["x0"]-o["w"]/2,0,-o["z0"]-o["h"]/2)));o.location=loc;o.rotation_euler=rot;o.parent=pai;PEC.append(o);return o
def mao(pai,k=1.,lado=1,mp=CR,md=CR):
  """mão com 4 dedos + polegar; punho na origem, dedos para +Z, palma para -Y. devolve juntas"""
  P_=vazio("palma",(0,0,.62*k),pai);bloco("palma",(1.25*k,.52*k,1.15*k),(0,0,0),mp,P_,.16*k,5,taper=.8);bloco("dorso",(.92*k,.14*k,.78*k),(0,.27*k,.02*k),OR,P_,.06*k,4);bloco("almof",(.95*k,.10*k,.30*k),(0,-.27*k,.36*k),GR,P_,.05*k,3);bloco("almof2",(.6*k,.10*k,.42*k),(0,-.27*k,-.18*k),GR,P_,.05*k,3)
  J_=[]
  for i in range(4):
    x=(-.465+.31*i)*k;l=(.92,1.06,1.0,.80)[i if lado>0 else 3-i];a=vazio(f"d{i}a",(x,0,.60*k),P_);cil(f"n{i}",.155*k,.28*k,(0,0,0),GR,a,"X",.03*k,2,28);bloco(f"f{i}1",(.265*k,.30*k,.50*l*k),(0,0,.30*l*k),md,a,.085*k,4)
    b=vazio(f"d{i}b",(0,0,.58*l*k),a);cil(f"m{i}",.135*k,.27*k,(0,0,0),GR,b,"X",.03*k,2,28);bloco(f"f{i}2",(.25*k,.28*k,.40*l*k),(0,0,.25*l*k),md,b,.08*k,4);c=vazio(f"d{i}c",(0,0,.48*l*k),b);cil(f"o{i}",.12*k,.25*k,(0,0,0),GR,c,"X",.03*k,2,28);bloco(f"f{i}3",(.24*k,.27*k,.34*l*k),(0,0,.20*l*k),OR if md is CR else md,c,.10*k,5);J_.append((a,b,c))
  t=vazio("pola",(-.62*k*lado,-.05*k,-.22*k),P_);t.rotation_euler=(0,-.95*lado,0);cil("pj",.17*k,.30*k,(0,0,0),GR,t,"Y",.03*k,2,28);bloco("p1",(.30*k,.32*k,.52*k),(0,0,.32*k),md,t,.10*k,4);t2=vazio("polb",(0,0,.62*k),t);bloco("p2",(.28*k,.30*k,.44*k),(0,0,.20*k),OR if md is CR else md,t2,.11*k,5);return P_,J_,(t,t2)
def dobra(J_,q,abre=0.):
  """fecha os dedos: q lista ou número (rad) em torno de X (para a palma)"""
  for i,(a,b,c) in enumerate(J_):v=q[i] if isinstance(q,(list,tuple)) else q;a.rotation_euler=(v*.9,abre*(i-1.5)*.16,0);b.rotation_euler=(v*1.1,0,0);c.rotation_euler=(v*.8,0,0)
def corpo():
  R0=vazio("raiz",(0,0,0));T_=vazio("tronco",(0,0,3.6),R0)
  bloco("peito",(4.3,2.4,2.9),(0,0,1.45),OR,T_,.55,8,taper=.74);bloco("placa",(2.7,.30,2.0),(0,-1.18,1.62),CR,T_,.20,6,taper=.86);cil("emb",.78,.22,(0,-1.34,1.92),GR,T_,"Y",.05,4,64);anel("embA",.78,.07,(0,-1.45,1.92),GR2,T_,"Y");em=simb(.56,.10,(0,-1.50,1.92),EM,EM,T_)
  for s in(-1,1):
    for j in range(2):cil("paraf",.075,.08,(s*1.12,-1.34,2.38-1.45*j),GR2,T_,"Y",.02,2,20)
  bloco("cint",(3.0,1.9,.5),(0,0,-.10),GR,T_,.18,5);bloco("abd",(2.5,1.7,1.0),(0,0,-.8),CR,T_,.25,5);cil("base",1.05,.9,(0,0,-1.7),GR,T_,"Z",.12,4,48,r2=.55);cil("base2",.62,.35,(0,0,-2.25),GR2,T_,"Z",.05,3,40,r2=.8);anel("jato",.50,.10,(0,0,-2.42),EM,T_);bloco("gola",(1.9,1.7,.34),(0,0,2.96),CR,T_,.14,5)
  N_=vazio("pescoco",(0,0,3.05),T_)
  for j in range(4):anel("bel",.60-.02*j,.10,(0,0,.06+.15*j),GR,N_)
  C_=vazio("cabeca",(0,0,.62),N_);bloco("cranio",(3.3,2.7,2.75),(0,0,1.38),CR,C_,.78,10);bloco("face",(2.72,.5,1.86),(0,-1.20,1.34),GR,C_,.24,6);bloco("visor",(2.52,.5,1.66),(0,-1.27,1.34),VI,C_,.30,8)
  ol=[]
  for s in(-1,1):o=bloco("olho",(.36,.06,.70),(s*.56,-1.535,1.38),OL,C_,.03,2);o.modifiers["b"].width=.028;o.data.transform(Matrix.Identity(4));ol.append(o)
  for o in ol:   # cantos bem redondos no plano da frente
    m=o.data;o.modifiers.remove(o.modifiers["b"]);import bmesh;bm=bmesh.new();bm.from_mesh(m);e=[x for x in bm.edges if abs(x.verts[0].co.y-x.verts[1].co.y)>.01];bmesh.ops.bevel(bm,geom=e,offset=.175,segments=10,affect="EDGES",profile=.5);bm.to_mesh(m);bm.free()
  bo=bpy.data.curves.new("boca","CURVE");bo.dimensions="3D";bo.bevel_depth=.045;bo.bevel_resolution=4;sp=bo.splines.new("POLY");sp.points.add(16)
  for i,p in enumerate(sp.points):a=-.9+1.8*i/16;p.co=(.42*math.sin(a),0,-.34*math.cos(a)+.2,1)
  bo.use_fill_caps=True;oo=bpy.data.objects.new("boca",bo);S.collection.objects.link(oo);oo.location=(0,-1.54,.86);oo.parent=C_;bo.materials.append(OL);PEC.append(oo)
  bloco("faixa",(.62,2.78,.30),(0,0,2.70),OR,C_,.13,5);bloco("queixo",(1.7,.5,.34),(0,-1.12,.20),OR,C_,.15,5)
  for s in(-1,1):cil("orelha",.68,.36,(s*1.74,0,1.36),OR,C_,"X",.09,5,56);cil("orelha2",.46,.20,(s*1.95,0,1.36),GR,C_,"X",.05,4,48);z=simb(.33,.08,(s*2.07,0,1.36),CR,CR,C_,(0,0,s*math.pi/2))
  cil("ant",.055,.95,(1.05,.3,3.02),GR2,C_,"Z",.02,2,20);esf("antb",.17,(1.05,.3,3.55),EM,C_)
  B={}
  for s in(-1,1):
    o=vazio(f"ombro{s}",(s*2.55,0,2.25),T_);esf("junta",.72,(0,0,0),GR,o);bloco("ombr",(1.65,1.95,1.45),(s*.28,0,.28),OR,o,.50,8);bloco("ombrf",(1.05,2.02,.26),(s*.30,0,.34),CR,o,.10,4);texto("5.6",.52,(s*.34,-1.03,.02),CR,o)
    cil("braco",.46,1.9,(0,0,-1.15),GR2,o,"Z",.06,3);bloco("bracoc",(1.0,1.05,1.15),(0,0,-1.25),CR,o,.26,6);c=vazio(f"cotov{s}",(0,0,-2.15),o);cil("cot",.50,1.12,(0,0,0),GR,c,"X",.08,4,44);cil("cot2",.30,1.24,(0,0,0),OR,c,"X",.05,3,36)
    bloco("antebr",(1.15,1.20,1.75),(0,0,-1.18),OR,c,.30,7,taper=.80);bloco("antebr2",(.80,1.26,1.0),(0,0,-1.10),CR,c,.18,5);cil("pulso",.40,.36,(0,0,-2.16),GR,c,"Z",.06,3,40);h=vazio(f"mao{s}",(0,0,-2.28),c);h.rotation_euler=(math.pi,0,0);B[s]=(o,c,h,mao(h,1.0,s))
  return dict(raiz=R0,tronco=T_,pesc=N_,cab=C_,olhos=ol,emb=em,B=B)

def felizes(C_):
  """olhos fechados sorrindo (arcos), para alternar com os normais"""
  L=[]
  for s in(-1,1):
    bo=bpy.data.curves.new("arco","CURVE");bo.dimensions="3D";bo.bevel_depth=.075;bo.bevel_resolution=4;sp=bo.splines.new("POLY");sp.points.add(18);bo.use_fill_caps=True
    for i,p in enumerate(sp.points):a=-1.25+2.5*i/18;p.co=(.27*math.sin(a),0,.27*math.cos(a)-.05,1)
    o=bpy.data.objects.new("arco",bo);S.collection.objects.link(o);o.location=(s*.56,-1.54,1.32);o.parent=C_;bo.materials.append(OL);L.append(o)
  return L
def vazios():return [o for o in S.objects if o.type=="EMPTY"]
def aramado(PEC_):
  L=[]
  for o in PEC_:
    if o.type!="MESH" or o.name.split(".")[0] in("5","claude","olho"):continue
    d=o.copy();d.data=o.data.copy();S.collection.objects.link(d);d.data.materials.clear();d.data.materials.append(FIO)
    for m in list(d.modifiers):
      if m.type=="WEIGHTED_NORMAL":d.modifiers.remove(m)
      elif m.type=="BEVEL":m.segments=2
    w=d.modifiers.new("f","WIREFRAME");w.thickness=.022;w.use_replace=True;w.offset=1;L.append((d,o))
  return L

"""Funções comuns de cena 3D (Blender 4+): materiais, texto, câmera casada com a filmagem, luz, render."""
import bpy,json,math,sys,os,random,time
from mathutils import Euler,Vector,Matrix
D=os.environ.get("PROJ",os.getcwd())   # pasta do projeto: fontes em D/models, renders em D/render
J=json.load(open(D+"/logos.json")) if os.path.exists(D+"/logos.json") else {};   # {"nome":[{"p":[[x,y],...]}]} para logos extrudados
S=bpy.context.scene;R=S.render
[bpy.data.objects.remove(o,do_unlink=True) for o in list(bpy.data.objects)]
lin=lambda h:tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5))
cl=lambda x,a=0.,b=1.:max(a,min(b,x));sai=lambda p:1-(1-p)**3;io=lambda p:p*p*(3-2*p);P=lambda t,a,d:cl((t-a)/d)
def mola(p):return 1+2.2*(p-1)**3+1.2*(p-1)**2 if p<1 else 1.
def mat(n,cor,rug=.4,metal=0.,coat=0.,emi=0.,emic=None):
  m=bpy.data.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED");c=lin(cor) if isinstance(cor,str) else cor
  b.inputs["Base Color"].default_value=(*c,1);b.inputs["Roughness"].default_value=rug;b.inputs["Metallic"].default_value=metal;b.inputs["Coat Weight"].default_value=coat;b.inputs["Coat Roughness"].default_value=.08
  if emi:b.inputs["Emission Color"].default_value=(*(lin(emic) if emic else c),1);b.inputs["Emission Strength"].default_value=emi
  return m
def malha(o):
  """converte curva/texto em malha"""
  bpy.ops.object.select_all(action="DESELECT");o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target="MESH");return bpy.context.object
def faces(o,frente,lado,eixo=1,lim=.93):
  """frente nas faces voltadas para o eixo, lado no resto"""
  o.data.materials.clear();o.data.materials.append(frente);o.data.materials.append(lado)
  for f in o.data.polygons:f.material_index=0 if abs(f.normal[eixo])>lim else 1
FT={}
def letra(s,tam,esp,bev,frente,lado,fonte="Anton"):
  """texto em pé no plano XZ, virado para -Y; origem no centro da base"""
  if fonte not in FT:FT[fonte]=bpy.data.fonts.load(f"{D}/models/{fonte}.ttf")
  c=bpy.data.curves.new(s,"FONT");c.body=s;c.font=FT[fonte];c.size=tam;c.extrude=esp/2;c.bevel_depth=bev;c.bevel_resolution=2;c.resolution_u=6;o=bpy.data.objects.new(s,c);S.collection.objects.link(o);o=malha(o)
  o.data.transform(Matrix.Rotation(math.pi/2,4,"X"));v=[p.co for p in o.data.vertices];x0,x1=min(p.x for p in v),max(p.x for p in v);z0=min(p.z for p in v);z1=max(p.z for p in v)
  o["w"]=x1-x0;o["h"]=z1-z0;o["x0"]=x0;o["z0"]=z0;faces(o,frente,lado);return o
def logo(n,raio,esp,bev,frente,lado):
  """logo extrudado em pé, centro na origem, raio em metros"""
  cs=J[n];xs=[abs(q) for k in cs for p in k["p"] for q in p];e=raio/max(xs);c=bpy.data.curves.new(n,"CURVE");c.dimensions="2D";c.fill_mode="BOTH";c.extrude=esp/2;c.bevel_depth=bev;c.bevel_resolution=3;c.offset=-bev*.9
  for k in cs:
    s=c.splines.new("POLY");s.points.add(len(k["p"])-1);s.use_cyclic_u=True
    for q,(x,y) in zip(s.points,k["p"]):q.co=(x*e,y*e,0,1)
  o=bpy.data.objects.new(n,c);S.collection.objects.link(o);o=malha(o);o.data.transform(Matrix.Rotation(math.pi/2,4,"X"));faces(o,frente,lado);return o
def camera(f,horiz,alt,w=1080,h=1920,larg=698,cy=621.,yaw=0.,cx=349.):
  """câmera casada com a filmagem de 698 px de largura: f em px da filmagem, horizonte em y"""
  cam=bpy.data.cameras.new("c");co=bpy.data.objects.new("c",cam);S.collection.objects.link(co);S.camera=co;hp=h*larg/w;cam.lens_unit="FOV";cam.sensor_fit="VERTICAL";cam.angle=2*math.atan(hp/2/f);cam.clip_end=500;cam.clip_start=.05
  co.location=(0,0,alt);co.rotation_euler=(math.pi/2+math.atan((horiz-cy)/f),0,yaw);R.resolution_x=w;R.resolution_y=h;R.resolution_percentage=100;return co
def sol(d,forca,cor=(1,.95,.86),ang=1.2):
  l=bpy.data.lights.new("sol","SUN");l.energy=forca;l.color=cor;l.angle=math.radians(ang);o=bpy.data.objects.new("sol",l);S.collection.objects.link(o);o.rotation_euler=Vector(d).to_track_quat("-Z","Y").to_euler();return o
def area(p,al,t,e,cor=(1,1,1)):
  l=bpy.data.lights.new("a","AREA");l.energy=e;l.size=t;l.color=cor;o=bpy.data.objects.new("a",l);S.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(al)-Vector(p)).to_track_quat("-Z","Y").to_euler();return o
def mundo(chao=(.62,.58,.52),ceu=(.35,.52,.85),f=1.):
  w=bpy.data.worlds.new("w");S.world=w;w.use_nodes=True;nt=w.node_tree;bg=next(x for x in nt.nodes if x.type=="BACKGROUND");tc=nt.nodes.new("ShaderNodeTexCoord");sp=nt.nodes.new("ShaderNodeSeparateXYZ");ra=nt.nodes.new("ShaderNodeValToRGB")
  mr=nt.nodes.new("ShaderNodeMapRange");mr.inputs[1].default_value=-1;mr.inputs[2].default_value=1;nt.links.new(tc.outputs["Generated"],sp.inputs[0]);nt.links.new(sp.outputs[2],mr.inputs[0]);nt.links.new(mr.outputs[0],ra.inputs[0]);nt.links.new(ra.outputs[0],bg.inputs[0])
  e=ra.color_ramp.elements;e[0].position=.40;e[0].color=(*chao,1);e[1].position=.56;e[1].color=(*ceu,1);bg.inputs[1].default_value=f;return bg
def motor(am=16,ray=True,mb=False,trans=True):
  for e in("BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
    try:R.engine=e;break
    except TypeError:pass
  for k,v in(("taa_render_samples",am),("use_raytracing",ray),("use_shadows",True)):
    try:setattr(S.eevee,k,v)
    except Exception:print("sem",k)
  R.use_motion_blur=mb;R.motion_blur_shutter=.5;R.fps=30;R.film_transparent=trans;R.image_settings.file_format="PNG";R.image_settings.color_mode="RGBA";R.image_settings.compression=30;S.view_settings.view_transform="Standard"
def borda(x0,y0,x1,y1):
  """região em px da saída (y para baixo)"""
  R.use_border=True;R.use_crop_to_border=False;w,h=R.resolution_x,R.resolution_y;R.border_min_x=x0/w;R.border_max_x=x1/w;R.border_min_y=1-y1/h;R.border_max_y=1-y0/h
def foto(nome):
  R.filepath=f"{D}/render/{nome}.png";t=time.time();bpy.ops.render.render(write_still=True);print("FOTO",nome,round(time.time()-t,2),flush=True)
def anima(por,objs,ini,fim):
  for f in range(max(0,ini-1),fim+2):
    por(f)
    for o in objs:
      for c in("location","rotation_euler","scale","hide_render"):o.keyframe_insert(c,frame=f)
  for o in objs:
    a=o.animation_data.action
    try:cs=[c for l in a.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
    except AttributeError:cs=a.fcurves
    for c in cs:
      for k in c.keyframe_points:k.interpolation="LINEAR" if c.data_path!="hide_render" else "CONSTANT"
def filme(nome,ini,fim,pas=1):
  os.makedirs(f"{D}/render/{nome}",exist_ok=True)
  for f in range(ini,fim,pas):
    p=f"{D}/render/{nome}/{f:04d}.png"
    if os.path.exists(p):continue
    S.frame_set(f);R.filepath=p;t=time.time();bpy.ops.render.render(write_still=True);print("Q",nome,f,round(time.time()-t,2),flush=True)
ARG=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []

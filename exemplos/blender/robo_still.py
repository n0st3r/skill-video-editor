"""blender -b --factory-startup -P robo_still.py   -> render/robo.png (fundo transparente)
Precisa de PROJ (ou rodar na pasta do projeto) com models/Anton.ttf (modelos.py) e, para o emblema, logos.json."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from robo import *
os.makedirs(D+"/render",exist_ok=True)
corpo()
motor(am=16)
mundo()
sol((-.5,.7,-.6),3.0);area((-6,-8,9),(0,0,4),5,900)
cam=bpy.data.cameras.new("c");co=bpy.data.objects.new("c",cam);S.collection.objects.link(co);S.camera=co
cam.lens=60;co.location=(0,-24,5.0);co.rotation_euler=(1.5708,0,0);R.resolution_x=540;R.resolution_y=960
R.filepath=D+"/render/robo.png";bpy.ops.render.render(write_still=True);print("FOTO",R.filepath)

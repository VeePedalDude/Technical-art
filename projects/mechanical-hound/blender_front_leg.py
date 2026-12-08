"""Render a front-leg design study with an editable exploded pose."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_motion_test import aim, block, cylinder, finish, light, material
from blender_schematic import loom


def root(name, displacement):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    for frame, position in ((1, (0, 0, 0)), (48, displacement)):
        obj.location = position
        obj.keyframe_insert(data_path="location", frame=frame)
    obj.location = (0, 0, 0)
    return obj


def plate(name, points, y, width, mat, parent=None, bevel=.055):
    n = len(points)
    vertices = [(x, y+s*width/2, z) for s in (-1, 1) for x, z in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return finish(name, mat, parent, bevel)


def bore(obj, x, z, radius):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=radius, depth=3, location=(x,obj.location.y,z),
        rotation=(math.pi/2,0,0),
    )
    cutter=bpy.context.object
    mod=obj.modifiers.new("Machined bearing bore","BOOLEAN")
    mod.operation="DIFFERENCE"
    mod.object=cutter
    bpy.context.view_layer.objects.active=obj
    obj.modifiers.move(len(obj.modifiers)-1,0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)


def pin(name, x, z, y0, y1, r, mat, parent):
    return cylinder(name,(x,y0,z),(x,y1,z),r,mat,parent)


def bolt_ring(x,z,y,r,count,mat,parent):
    for i in range(count):
        angle=i*math.tau/count
        pin("Socket-head fastener",x+r*math.cos(angle),z+r*math.sin(angle),y,y+.07,.045,mat,parent)


def texture(mat, color, scar):
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bsdf=nodes.get("Principled BSDF")
    coordinates=nodes.new("ShaderNodeTexCoord")
    noise=nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=36
    noise.inputs["Detail"].default_value=3
    links.new(coordinates.outputs["Object"],noise.inputs["Vector"])
    ramp=nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.28
    ramp.color_ramp.elements[0].color=(*color,1)
    ramp.color_ramp.elements[1].position=.73
    ramp.color_ramp.elements[1].color=(*scar,1)
    links.new(noise.outputs["Fac"],ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"],bsdf.inputs["Base Color"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.16
    bump.inputs["Distance"].default_value=.019
    links.new(noise.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    out=parser.parse_args(sys.argv[sys.argv.index("--")+1:]).folder.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    iron=material("Black oxide casting",(.055,.075,.073))
    armor=material("Ceramic enamel over cast steel",(.14,.18,.16),.55)
    brass=material("Oxidized bronze",(.30,.15,.056),.8)
    chrome=material("Brushed shaft steel",(.46,.52,.55),.86)
    rubber=material("Soot-black bellows",(.025,.031,.034),.12)
    hose=material("Dark red pressure hose",(.20,.038,.027),.19)
    pale=material("Old ivory ceramic",(.47,.38,.24),.35)
    lens=material("Amber inspection lamp",(.8,.12,.025),.15,3)
    floor=material("Dark stage",(.029,.041,.048),.24)
    texture(iron,(.022,.035,.038),(.09,.12,.11))
    texture(armor,(.06,.085,.075),(.23,.25,.20))
    texture(brass,(.14,.055,.021),(.38,.22,.075))

    upper=root("02 | Upper fork",(.23,0,.08))
    lower=root("04 | Lower leg",(.62,0,-.24))
    cover=root("03 | Bearing cap",(0,-1.22,.16))
    shock=root("05 | Hydraulic cartridge",(.17,-.73,-.17))
    shell=root("06 | Armor shield",(.07,.06,.92))
    hip=(-1.64,2.55)
    knee=(.32,3.26)
    ankle=(1.76,.41)

    anchor=plate("Chassis section",[(-3.12,1.62),(-3.30,2.70),(-2.90,3.08),
                 (-2.02,3.09),(-1.43,2.89),(-1.29,2.18),(-1.76,1.83),(-2.86,1.55)],0,1.12,iron)
    bore(anchor,*hip,.265)
    plate("Mount reinforcement",[(-3.04,1.86),(-3.09,2.67),(-2.83,2.87),(-2.19,2.88),
          (-2.10,2.22),(-2.41,1.89)],-.60,.14,armor)
    for i in range(7):
        block("Cast vent fin",(-2.98+i*.116,-.688,2.27),(.05,.16,.40),brass,bevel=.014)
    pin("Recessed hip lip",*hip,-.65,-.55,.41,brass,None)
    pin("Hip stub axle",*hip,-.61,.59,.23,chrome,None)
    bolt_ring(*hip,-.70,.33,8,chrome,None)
    for x in (-3.03,-2.15):
        pin("Chassis rivet",x,2.78,-.77,-.67,.053,brass,None)

    fork=[(-1.93,2.34),(-1.93,2.73),(-1.51,2.99),(-.56,3.29),
          (-.28,3.57),(.37,3.65),(.64,3.46),(.63,3.10),
          (.33,2.91),(-.05,2.92),(-.89,2.48)]
    for y in (-.43,.43):
        prong=plate("Machined fork cheek",fork,y,.18,armor,upper)
        bore(prong,*hip,.25)
        bore(prong,*knee,.215)
        band_y=y+math.copysign(.10,y)
        plate("Fork spine", [(-1.43,2.67),(-.65,3.04),(-.27,3.37),
              (-.09,3.28),(-.39,2.99),(-1.37,2.56)],band_y,.10,iron,upper)
    pin("Knee through-pin",*knee,-.52,.54,.202,chrome,upper)
    pin("Rear thrust washer",*knee,.50,.61,.32,brass,upper)
    for x,z in [(-1.29,2.77),(-.89,2.96),(-.49,3.10)]:
        pin("Fork rivet",x,z,-.57,-.49,.047,brass,upper)
    pin("Knee cover casting",*knee,-.65,-.53,.325,iron,cover)
    pin("Knee cover inset",*knee,-.70,-.63,.225,brass,cover)
    pin("Knee grease port",*knee,-.75,-.67,.072,chrome,cover)
    bolt_ring(*knee,-.72,.272,7,chrome,cover)

    strut=plate("Lower yoke",[(.05,3.39),(.24,3.58),(.60,3.53),(.77,3.21),
                (1.04,2.61),(1.14,2.30),(1.90,.60),(1.87,.35),(1.59,.31),
                (1.42,.66),(.68,2.14),(.36,2.33),(.10,2.96)],0,.32,iron,lower)
    bore(strut,*knee,.199)
    plate("Knee-to-ankle gusset",[(.38,3.04),(.55,3.18),(1.68,.74),
          (1.63,.59),(1.53,.75),(.52,2.64)],-.19,.13,armor,lower)
    for x,z in [(1.12,1.57),(1.25,1.31),(1.38,1.05)]:
        pin("Lower inspection rivet",x,z,-.29,-.21,.058,brass,lower)
    pin("Ankle pivot",*ankle,-.24,.25,.21,brass,lower)
    for y in (-.21,.21):
        plate("Split carbide talon",[(1.53,.40),(1.82,.56),(2.11,.39),
              (2.35,.12),(2.17,.06),(1.87,.21),(1.61,.15)],y,.18,iron,lower,.047)
        plate("Carbide tip",[(2.07,.27),(2.14,.30),(2.35,.12),(2.17,.06)],y,.20,chrome,lower,.026)

    a=Vector((-.32,-.27,3.06))
    b=Vector((1.48,-.27,.71))
    axis=(b-a).normalized()
    cylinder("Ram barrel",a,a+axis*1.24,.17,iron,shock)
    cylinder("Piston shaft",a+axis*.99,b,.092,chrome,shock)
    for i in range(9):
        p=a+axis*(.22+.064*i)
        cylinder("Accordion seal",p,p+axis*.031,.188,rubber,shock)
    for p in (a+axis*.12,a+axis*1.16,b-axis*.07):
        cylinder("Ram end fitting",p,p+axis*.09,.189,brass,shock)
    for y in (.28,.47):
        loom("Hydraulic return line",[(-1.37,y,2.47),(-.95,y,2.27),(-.47,y,2.40),
             (-.23,y,2.77),(.08,y,2.99)],.052,hose,upper)
        pin("Hydraulic union",-.23,2.76,y-.04,y+.05,.083,brass,upper)

    plate("Lift-off armature armor",[(-1.65,2.89),(-1.23,3.24),(-.84,3.68),
          (-.30,3.89),(.48,3.87),(.76,3.63),(.53,3.47),(-.22,3.41),(-.90,3.07)],
          .015,.88,armor,shell,.095)
    plate("Raised ceramic spine",[(-1.24,3.25),(-.82,3.69),(-.24,3.92),
          (.38,3.92),(.44,3.82),(-.22,3.80),(-.81,3.58)],
          0,.27,pale,shell,.05)
    for i in range(5):
        x=-.63+i*.18
        z=3.60+i*.042
        block("Armor grille", (x,-.462,z),(.083,.08,.19),iron,shell,.02)
    pin("Maintenance indicator",.44,3.64,-.52,-.46,.049,lens,shell)

    block("Stage",(0,0,-.16),(200,200,.2),floor,bevel=0)
    bpy.ops.object.camera_add(location=(.2,-10.5,6.15))
    cam=bpy.context.object
    cam.name="Orthographic inspection"
    cam.data.type="ORTHO"
    aim(cam,(-.08,0,2.28))
    scene=bpy.context.scene
    scene.camera=cam
    scene.world=bpy.data.worlds.new("Studio")
    scene.world.color=(.14,.14,.14)
    light("Cold broad key",(-3,-5,8),(-.2,0,2.4),1800,(.69,.86,1),5.5)
    light("Bronze rim",(4,4,7),(.1,0,2.6),2400,(1,.61,.33),4)
    light("Front softbox",(3,-5,4),(0,0,2.4),500,(.7,1,.92),3)
    scene.frame_end=48
    scene.render.fps=24
    scene.render.engine="CYCLES"
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1320
    scene.render.resolution_y=880
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=8
    scene.render.image_settings.file_format="PNG"
    for frame, name, scale in ((1,"hound-leg-assembled",7.0),(48,"hound-leg-exploded",8.1)):
        cam.data.ortho_scale=scale
        cam.data.keyframe_insert(data_path="ortho_scale",frame=frame)
        scene.frame_set(frame)
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)
    scene.frame_set(1)
    scene.render.filepath="//leg-"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"hound-front-leg-study.blend"))


if __name__=="__main__":
    main()

"""Blender motion blockout for a fictional six-legged Mechanical Hound."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

END = 72


def material(name, rgb, metal=0.6, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = 0.36
    shader.inputs["Emission Color"].default_value = (*rgb, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def group(name, shift):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    for frame, fraction in ((1, 0), (13, 0), (37, 1), (49, 1), (END, 0)):
        root.location = Vector(shift) * fraction
        root.keyframe_insert(data_path="location", frame=frame)
    root.location = (0, 0, 0)
    return root


def finish(name, mat, parent, bevel):
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    obj.parent = parent
    if bevel:
        edge = obj.modifiers.new("Machined edges", "BEVEL")
        edge.width = bevel
        edge.segments = 2
        obj.modifiers.new("Corner normals", "WEIGHTED_NORMAL")
    return obj


def block(name, center, size, mat, parent=None, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(name, mat, parent, bevel)


def cylinder(name, a, b, radius, mat, parent=None, end_radius=None):
    a, b = Vector(a), Vector(b)
    axis = b-a
    bpy.ops.mesh.primitive_cone_add(
        vertices=16, radius1=radius, radius2=radius if end_radius is None else end_radius,
        depth=axis.length, location=(a+b)/2,
    )
    bpy.context.object.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return finish(name, mat, parent, 0.024)


def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, position, target, energy, color, size):
    bpy.ops.object.light_add(type="AREA", location=position)
    obj=bpy.context.object
    obj.name=name
    obj.data.energy=energy
    obj.data.color=color
    obj.data.size=size
    aim(obj,target)


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    steel = material("Blackened steel", (0.12, 0.16, 0.17))
    armor = material("Dark oxide armor", (0.25, 0.29, 0.27))
    metal = material("Machined alloy", (0.39, 0.43, 0.42))
    brass = material("Oxidized brass", (0.32, 0.17, 0.062))
    optic = material("Red inspection optic", (0.8, 0.025, 0.006), 0, 3)
    floor = material("Slate", (0.066, 0.080, 0.089), 0.13)

    block("Fixed chassis", (0, 0, 1.49), (3.45, 0.97, 0.62), steel)
    for index, x in enumerate((-1.24, -0.47, 0.38, 1.15)):
        block("Chassis cross rib", (x, 0, 1.75), (0.15, 1.16, 0.2), metal)
    for side in (-1, 1):
        for i, x in enumerate((-1.24, -0.1, 1.10)):
            sweep = (-0.92, -0.22, 0.79)[i]
            hip = Vector((x, side*0.61, 1.55))
            knee = Vector((x+sweep, side*(1.46+0.09*i), 2.18+0.14*i))
            foot = Vector((x+sweep*1.58, side*(2.16+0.12*(i%2)), 0.22))
            name = ("L" if side<0 else "R")+str(i+1)
            upper = group(name+" upper leg", (sweep*0.65, side*0.7, 0.23))
            lower = group(name+" lower leg", (sweep, side*1.02, 0.05))
            cylinder(name+" fixed socket", (x,side*0.41,1.55), hip, 0.23, brass)
            cylinder(name+" upper spar", hip, knee, 0.22-i*0.018, armor, upper, 0.16)
            cylinder(name+" upper piston", hip+Vector((0,0,-0.18)),
                     knee+Vector((0,0,-0.13)), 0.067, metal, upper)
            collar = Vector((0.18,0,0))
            cylinder(name+" knee bearing", knee-collar, knee+collar, 0.245, brass, upper)
            cylinder(name+" lower spar", knee, foot, 0.165, steel, lower, 0.094)
            offset=Vector((0.10,0,0))
            cylinder(name+" lower piston", knee+offset, foot+offset, 0.064, metal, lower)
            for toe in (-0.13, 0.11):
                tip=foot+Vector((toe,side*0.29,-0.16))
                cylinder(name+" talon", foot, tip, 0.096, brass, lower, 0.025)

    carapace = group("Carapace", (0,0,1.22))
    for i,x in enumerate((-1.21,-0.41,0.42,1.14)):
        panel=block("Dorsal armor", (x,0,1.96), (0.84,1.10-0.08*i,0.35), armor, carapace, 0.15)
        panel.rotation_euler.y=math.radians((-14,-5,7,13)[i])
        for side in (-1,1):
            cylinder("Carapace fastener",(x,side*0.36,2.08),(x,side*0.36,2.17),0.065,brass,carapace)
    head=group("Sensor head", (1.12,0,0.18))
    block("Neck mounting plate",(1.68,0,1.48),(0.16,0.67,0.43),metal)
    block("Armored sensor cowl",(2.03,0,1.48),(0.79,0.66,0.54),steel,head,0.17)
    cylinder("Optic bezel",(2.34,0,1.48),(2.47,0,1.48),0.145,brass,head)
    cylinder("Optic",(2.46,0,1.48),(2.48,0,1.48),0.083,optic,head)

    block("Stage",(0,0,-0.12),(200,200,0.2),floor,bevel=0)
    bpy.ops.object.camera_add(location=(7.8,-11.5,7.6))
    camera=bpy.context.object
    aim(camera,(0.12,0,1.27))
    camera.data.type="ORTHO"
    camera.data.ortho_scale=10.7
    light("Warm key",(3,-5,7),(0,0,1),1600,(1,0.83,0.66),5)
    light("Cold rim",(-4,3,6),(0,0,1),2000,(0.48,0.74,1),4)
    light("Front fill",(6,4,4),(0,0,1),750,(0.68,0.83,1),4)
    scene=bpy.context.scene
    scene.camera=camera
    scene.world=bpy.data.worlds.new("Studio")
    scene.world.color=(0.2,0.2,0.2)
    scene.frame_end=END
    scene.render.fps=18
    scene.render.resolution_x=800
    scene.render.resolution_y=450
    scene.render.resolution_percentage=100
    scene.render.engine="CYCLES"
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=5
    scene.render.image_settings.file_format="PNG"
    return scene


def main():
    output = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    scene = build_scene()
    scene.render.filepath=str(output / "frame-")
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "hound-motion-test.blend"))
    bpy.ops.render.render(animation=True)


if __name__=="__main__":
    main()

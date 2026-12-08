"""Build the CAD-style Hound scene and render the outward motion pass."""
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_motion_test import aim, block, build_scene, cylinder, material

PARTS = {
    "armor": ("Carapace", (-0.41, 0.1, 2.15)),
    "chassis": ("Fixed chassis", (0.45, -0.49, 1.55)),
    "actuator": ("L1 lower leg", (-2.29, -1.85, 1.24)),
    "optic": ("Sensor head", (2.46, 0, 1.48)),
}


def loom(name, points, radius, alloy, parent):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points)-1)
    for knot, point in zip(spline.bezier_points, points):
        knot.co = point
        knot.handle_left_type = knot.handle_right_type = "AUTO"
    cable = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(cable)
    cable.parent = parent
    curve.materials.append(alloy)


def main():
    output = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    scene = build_scene()
    bpy.data.objects.remove(bpy.data.objects["Stage"], do_unlink=True)
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.cycles.samples = 8
    scene.camera.data.ortho_scale = 11.5
    aim(scene.camera, (0.12, 0, 1.24))
    steel = bpy.data.materials["Blackened steel"]
    armor = bpy.data.materials["Dark oxide armor"]
    bronze = bpy.data.materials["Oxidized brass"]
    alloy = bpy.data.materials["Machined alloy"]
    copper = material("Oxide-red insulating jacket", (0.18, 0.041, 0.022), 0.25)
    for mat, color in ((steel,(0.038,0.053,0.056)),(armor,(0.093,0.135,0.14))):
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*color, 1)
    carapace = bpy.data.objects["Carapace"]
    head = bpy.data.objects["Sensor head"]
    for i,x in enumerate((-1.21,-0.41,0.42,1.14)):
        for side in (-1,1):
            flank = block("Carapace skirt", (x,side*0.43,1.92), (0.75,0.24,0.24), steel, carapace, 0.065)
            flank.rotation_euler.x = side*math.radians(21)
            for j in range(5):
                u=x-0.24+j*0.115
                block("Skirt cooling rib", (u,side*0.54,1.94), (0.047,0.075,0.16), alloy, carapace, 0.015)
        block("Reinforced dorsal ridge", (x,0,2.17), (0.54,0.19,0.13), steel, carapace, 0.06)
    for side in (-1,1):
        for i,x in enumerate((-1.24,-0.1,1.10)):
            name=("L" if side<0 else "R")+str(i+1)
            upper=bpy.data.objects[name+" upper leg"]
            lower=bpy.data.objects[name+" lower leg"]
            spar=bpy.data.objects[name+" lower spar"]
            knee=Vector((x+(-0.92,-0.22,0.79)[i],side*(1.46+0.09*i),2.18+0.14*i))
            axis=(spar.location-knee).normalized()
            start,end=knee+axis*0.14,knee+axis*0.77
            cylinder("Telescoping actuator barrel",start,end,0.128,alloy,lower)
            for j in range(7):
                p=start+axis*(j*0.076)
                cylinder("Actuator gaiter ring",p,p+axis*0.025,0.147,steel,lower)
            for direction in (-1,1):
                center=knee+Vector((direction*0.194,0,0))
                cylinder("Bearing seal",center,center+Vector((direction*0.045,0,0)),0.18,steel,upper)
                for j in range(5):
                    angle=j*math.tau/5
                    p=center+Vector((direction*0.048,math.cos(angle)*0.127,math.sin(angle)*0.127))
                    cylinder("Bearing bolt",p,p+Vector((direction*0.026,0,0)),0.024,alloy,upper)
            for lane in (-1,1):
                loom("Upper leg pressure hose",[(x+lane*0.11,side*0.64,1.47),
                     (x+lane*0.14,side*0.87,1.34),
                     (knee.x+lane*0.12,side*1.27,1.73),
                     (knee.x+lane*0.13,knee.y,knee.z-0.17)],0.04,copper,upper)
            cylinder("Hip flange", (x,side*0.49,1.55),(x,side*0.68,1.55),0.28,steel)
            for j in range(6):
                a=j*math.tau/6
                p=(x+0.228*math.cos(a),side*0.69,1.55+0.228*math.sin(a))
                cylinder("Hip flange bolt",p,(p[0],side*0.72,p[2]),0.033,alloy)
        for i in range(7):
            x=-1.39+i*0.37
            block("Chassis vent", (x,side*0.485,1.32), (0.17,0.1,0.11), alloy, bevel=0.024)
        loom("Sensor conduit",[(1.72,side*0.22,1.52),(1.81,side*0.42,1.27),
             (2.15,side*0.38,1.19),(2.33,side*0.24,1.34)],0.056,copper,head)
        cheek=block("Sensor cheek shield",(2.09,side*0.26,1.45),(0.73,0.24,0.37),steel,head,0.1)
        cheek.rotation_euler.z=side*math.radians(10)
        for i in range(4):
            block("Sensor heat sink", (1.91+i*0.10,side*0.34,1.44),(0.05,0.06,0.20),bronze,head,0.02)
    for y in (-0.17,0.17):
        cylinder("Spinal rail",(-1.64,y,1.82),(1.60,y,1.82),0.083,bronze)
    scene.frame_set(13)
    scene.render.filepath="//frame-"
    bpy.ops.wm.save_as_mainfile(filepath=str(output/"hound-schematic.blend"))
    frames={}
    for frame in range(13,38,2):
        scene.frame_set(frame)
        coords={}
        for key,(name,point) in PARTS.items():
            root=bpy.data.objects[name]
            pos=Vector(point) if key=="chassis" else root.matrix_world @ Vector(point)
            ndc=world_to_camera_view(scene,scene.camera,pos)
            coords[key]=[ndc.x,1-ndc.y]
        frames[frame]=coords
        scene.render.filepath=str(output/f"raw-{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    (output/"anchors.json").write_text(json.dumps(frames),encoding="utf-8")


if __name__=="__main__":
    main()

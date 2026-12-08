"""Verify Blender's Python API, scene saving, and background rendering."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the test scene and PNG")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    cube = bpy.context.object
    bevel = cube.modifiers.new("Edge bevel", "BEVEL")
    bevel.width = 0.14
    bevel.segments = 3

    bpy.ops.object.camera_add(location=(4, -6, 3.5))
    camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.9

    bpy.ops.object.light_add(type="AREA", location=(1, -3, 5))
    light = bpy.context.object
    light.rotation_euler = (Vector((0, 0, 0)) - light.location).to_track_quat("-Z", "Y").to_euler()
    light.data.energy = 600
    light.data.shape = "DISK"
    light.data.size = 4

    scene = bpy.context.scene
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.render.resolution_x = 320
    scene.render.resolution_y = 240
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output / "blender-smoke.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "blender-smoke.blend"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()

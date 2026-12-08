# Technical Art

Tools and workflows for procedural technical illustration and animation. The first project is the six-legged Mechanical Hound from the Fahrenheit 451 design study.

## Mechanical Hound

Install Python 3.10 or newer and the Python dependencies. FFmpeg with libx264 on PATH is required for video.

```sh
python -m pip install "numpy>=1.24" "Pillow>=9.1"
python projects/mechanical-hound/render.py renders/hound-servitor.mp4 --preview
python projects/mechanical-hound/render.py renders/hound-servitor.mp4
```

The first command after install produces assembled and exploded PNGs. Review both stills for silhouette, spacing between parts, and readability of all three leg pairs before rendering the seven-second MP4. The second render writes the same stills alongside the video. Use a distinct output stem for each revision. Add `--style blueprint` for the earlier blue schematic look.

The servitor pass gives the chassis a lower stance, higher knees, hooked feet, riveted armor, and recessed red optics. The motion separates and reassembles the same six-leg rig. It is a fictional assembly study.

Keep renderer sources and workflow notes in Git. Put generated review files under `renders/` and use the output stem to identify the revision.

## Blender schematic pass

Run from the repository root. On Windows, use the full path to `blender.exe` if it is outside PATH. The composition step uses Python with Pillow and FFmpeg with libx264.

```sh
blender --background --python-exit-code 1 --python projects/mechanical-hound/blender_schematic.py -- renders/hound-schematic
python projects/mechanical-hound/composite_schematic.py renders/hound-schematic
```

The first command writes the editable Blender scene, transparent viewport renders, and projected part anchors. The second writes the schematic animation and endpoint stills.

Keep model and interface changes reviewable in source. Before publishing a revision, inspect both endpoint stills, count the three leg pairs, confirm leaders track their parts, and verify the encoded frame count and duration with FFprobe. Keep intermediate and final render files in the ignored `renders/` directory.

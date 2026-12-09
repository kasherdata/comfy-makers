# Wrapping a base mesh onto a sculpt

The Character Maker's 3D files are **sculpts**: they have the right shape and colours, but the mesh is a dense, messy surface
with no clean edge loops, no rig and no sensible UVs. Games need a clean mesh. Wrapping keeps your clean, rigged base mesh
(same points, UVs and rig) and only moves its points onto the sculpt's surface. You end up with your character's shape on a mesh you can animate.

## What you need

- **A base mesh:** a clean human body, ideally rigged. Free options:
  - **MPFB** (the MakeHuman add-on for Blender; its base mesh and assets are CC0): Blender → Edit → Preferences → Get Extensions → search "MPFB". It makes a rigged human in a few clicks.
  - Any base mesh you have the rights to.
- **Blender 4.2 or newer.**

## Before wrapping, either way

1. Import the sculpt (`03_body.glb`) and your base mesh into one Blender scene.
2. **Same height, same facing, same pose.** The sculpt stands in a relaxed A-pose. Pose your base the same way: rotate the upper arms down to match, and spread the legs a little. Then apply the pose as the rest pose (Pose mode → Pose → Apply → Apply Pose as Rest Pose; with MPFB, use its own "apply pose" option).
3. Make sure both face the same way. glTF files usually face −Y in Blender.

## Option A: automatic (the Character Maker's "wrap" box)

1. Set `blender` in `settings.json`.
2. Tick **wrap**, give the base mesh's full path and the character's height, and queue.

The same thing from a command line:

```
blender -b --factory-startup -P tools/blender_wrap.py -- base.glb 03_body.glb wrapped.glb 1.75 2048
```

It scales both to the height, pulls the base onto the sculpt in five rounds (strong smoothing first, almost none at the end), then bakes the sculpt's colours onto the base's UVs (`<mesh>_color.png` next to the output).

Check the result for:
- fingers stuck together;
- armpits or the crotch pulled across;
- eyes, mouth and ears.

Those spots usually need a hand fix (below). If the pose or facing didn't match, the wrap will look twisted: fix that first.

## Option B: by hand in Blender (more control)

1. Select the base mesh. Add a **Shrinkwrap** modifier: Target = the sculpt, Wrap Method = *Nearest Surface Point*.
2. Add a **Corrective Smooth** modifier under it (Factor 1, Repeat 20, Smooth Type *Length Weight*). This keeps the edge flow even while the shape follows the sculpt.
3. Lower Corrective Smooth's Repeat bit by bit and watch the base settle onto the sculpt. Apply both when it looks right, then add a fresh pair at a gentler setting and repeat.
4. Problem areas: use a **vertex group** on the Shrinkwrap so hands, inner lips, eyes and the inside of the ears are left alone. Then fix them with Sculpt mode's *Smooth* and *Grab* brushes, or with the base's own shape.
5. **Bake the colours:** give the base a material with an empty Image Texture node (selected). In Cycles, open Bake: type *Diffuse*, only *Color*, *Selected to Active* on, Extrusion about 0.02 m. Select the sculpt, then the base, and click Bake. Save the image.

## Option C: dedicated wrapping tools

Commercial tools made for this: **Faceform Wrap** (formerly R3DS Wrap) or **ZWrap** for ZBrush. You place matching points on both meshes, which handles faces and hands much better. They're worth it if you do this a lot; check their licence and price.

## The head

`04_head.glb` usually has more facial detail than the body sculpt. Wrap the base's head onto it the same way (use a vertex group so only the head moves), or use it as a sculpting reference.

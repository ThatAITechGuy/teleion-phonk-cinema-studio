# Underpass

A low rear-quarter portrait of the T09 coupe. Open `Underpass.blend` in Blender 5.2 to adjust the camera, lights, materials or architecture. The scene contains the car and its plate texture. Frame 119 is the rendered plate in `Underpass.png`.

The camera slides past the parked car for 12 beats at 142 BPM, from frame 1 through 153 at 30 fps. The timeline marks each bar. Scrub the scene in camera view with Numpad 0. Use F12 for a single image. Save a copy and set a fresh output path before rendering a sequence.

## Rebuild from the Three.js coupe

Run from this folder. The script expects `../renders/coupe.glb` from the web scene. It replaces the process's current scene so run it via the separate Python process below.

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python bpy==5.2.6
.venv/bin/python underpass.py --preview
.venv/bin/python underpass.py
```

A preview writes `preview.png`. The full run writes `Underpass.blend` and `Underpass.png`. Add `--metal` on supported Macs to use the GPU. The first render may pause for shader compilation. The default CPU path uses three threads. Select another point on the slider with `--frame 1` or `--frame 153`. Use `--width` and `--samples` to change full-quality settings.

## Render the camera move

`Underpass.mp4` is a 122-frame Cycles render at 24 fps. The first twelve beats of the studio’s original *Midnight Drift* track accompany the move. The audio fades over its last quarter-second. The video rounds up to 5.083 seconds to land on a whole frame.

With FFmpeg on the path, run this after installing the environment above.

```sh
.venv/bin/python slider.py
```

The script opens the saved scene and samples its 30 fps animation at fractional frames. It keeps the source scene and still intact and replaces `Underpass.mp4`. The default uses Metal, 816 × 348 resolution and three denoised samples per frame. Reflections can shimmer at this sample count. Use `--cpu` for machines without Metal. For a cleaner export, try `--width 1920 --samples 32`. To resume an interrupted render, repeat the same command with `--resume` while the scene is unchanged. Temporary frames are removed after encoding.

The script reads `../../out/01_midnight_drift.wav` by default. Use `--audio path/to/track.wav` to point to another copy. The cut timing assumes 142 BPM.

## Lighting study

The [shot studies](../REFERENCES.md) informed the long overhead reflections and irregular highlights on the road. Broad changes in roughness place puddles between patches of exposed aggregate, while a finer bump layer breaks up each reflection. The composition uses an original tunnel with steel ribs, cable ducts, recessed safety lights and paired drainage runs.

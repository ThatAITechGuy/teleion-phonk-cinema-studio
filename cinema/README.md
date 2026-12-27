# Night Relay

A local 3D director for Teleion Phonk Studio. The existing presets, audio engine and finished videos in the parent folder are unchanged.

## Watch

Open [Screening.html](Screening.html) in a browser. It plays local files without a server. Select the time beside a reference to jump to our corresponding shot. Only the six reference titles take you to YouTube.

| Cut | Render | Sound |
| --- | --- | --- |
| [Signal](renders/signal.mp4) | 5 minutes, 1920 × 1080, 30 fps, Three.js | Five 36-bar movements and ten drops at 144 BPM |
| [The Last Tram](renders/the-last-tram.mp4) | 90 seconds, 1920 × 1080, 30 fps, Three.js | Original Motion Lab voice and music mix, 26 captions |
| [The Night Collector](renders/the-night-collector.mp4) | 90 seconds, 1920 × 1080, 30 fps, Three.js | Original Motion Lab voice and music mix, 29 captions |
| [Afterlight](renders/afterlight.mp4) | 5 minutes, 1920 × 1080, 30 fps, Three.js | 180 bars, six movements and 12 drops at 144 BPM |
| [Night Relay](renders/night-relay.mp4) | 45 seconds, 1920 × 1080, 30 fps, Three.js | New 144 BPM instrumental with three 15-second movements |
| [Midnight Drift](renders/midnight-drift-portrait.mp4) | 16 seconds, 1080 × 1920, 30 fps, Three.js | Studio preset 01 at 142 BPM |
| [Underpass](blender/Underpass.mp4) | 5.08 seconds, 816 × 348, 24 fps, Blender Cycles | First 12 beats of Midnight Drift with a short fade |

[Three.js shot grid](renders/contact.jpg) · [Vertical grid](renders/vertical.jpg) · [Cycles still](blender/Underpass.png) · [Editable scene](blender/Underpass.blend) · [Coupe GLB](renders/coupe.glb)

The [4K pursuit](renders/still-0.png), [tunnel](renders/still-6.13.png) and [two-car shot](renders/still-38.6.png) are stills. The Cycles sequence uses three denoised samples per frame and can shimmer. The 2560 × 1089 still uses 48 samples. See the [Blender guide](blender/README.md) to raise the animation quality.

## Signal · the second five-minute film

[Shot grid](renders/signal-grid.jpg) · [Instrumental](music/signal.mp3) · [Score and scene sources](SIGNAL.md)

In the screening room, use the five chapter buttons to jump to a different world. Select **The Last Tram** or **The Night Collector**, then **Compare with original**. The left player drives both views. The source player stays muted. The two original films are read from the neighboring Motion Lab project.

In the live director, choose **Signal · 5 min**. Its authored camera sequence uses the Story setting and widescreen framing. The Beat response slider controls the post effects. The music and the 3D scenes use the same 30 fps timeline. The two 90-second remakes are separate films in the screening room.

## Afterlight · five-minute edition

The long edit follows the T09 from a rainy city through the industrial district and light tunnel to the coast at dawn. Afterlight in the [screening room](Screening.html) has six chapter buttons. Its lightning and rhythmic light changes are visible throughout the night sections.

| Start | Movement | Visual cue |
| --- | --- | --- |
| 00:00 | Afterlight | City rain, the NR monogram and the first lightning strike |
| 00:50 | Burn Line | Amber refinery, steel pipes and steam |
| 01:40 | Crossfade | Second coupe and a tunnel of luminous arches |
| 02:30 | Low Tide | Overhead tracking and a quieter passage above the bridge |
| 03:20 | Overtake | Two-car pursuit and synchronized neon choreography |
| 04:10 | First Light | Bridge exit, wind turbines and sunrise |

[Frame grid](renders/afterlight-grid.jpg) · [Dancer detail](renders/afterlight-dancers.jpg) · [WAV](music/afterlight.wav) · [MP3](music/afterlight.mp3) · [Frame cues](music/afterlight.json)

Choose **Afterlight · 5 min** in the director's soundtrack menu. This prearranged track activates the six-part shot list in `afterlight.js` and three additional environments from `afterlight_world.js`. Use Story for the original locations. The separate quick-take builder and audio import still use a 45-second limit.

`aura.js` draws the monogram, its pulsing halo, rotating arcs, rain, lightning and chapter titles. `dancers.js` draws two original adult street dancers in neon outline, with jointed limbs and three eight-beat movement phrases. The dancers appear in the lower corners during each drop. The music comes from the local studio synth and the arrangement in `afterlight_score.py`. Low drum and bass levels control different visual responses. The first and second drops occur 10 and 36⅔ seconds into each movement.

The fast export uses Chrome's hardware H.264 encoder through WebCodecs. It checks the frame order and count at each two-second boundary, then muxes the stereo master through FFmpeg. The following commands run from this directory. The first rebuilds the original WAV and JSON in place. Skip it when using the supplied score.

```sh
.venv/bin/python afterlight_score.py
.venv/bin/python fast_export.py --track afterlight --name afterlight-take
```

On a machine without hardware WebCodecs support, use `.venv/bin/python studio.py render --track afterlight --size 1080p --name afterlight-take`. To make an annotated production still, use `.venv/bin/python studio.py render --track afterlight --size 4K --name frame --stills 112.1`.

## Make a cut

Double-click **Start Studio.command** on this Mac. Keep the Terminal window open until the render finishes. Press Control-C there to quit. The launcher binds a web server to the loopback interface and opens a browser. [Studio preview](renders/studio.png)

1. Choose a soundtrack or use **+ Add**. Generate a 4–45 second take from a synth preset or select a local audio file. The import saves the first 45 seconds at most. Imported files are decoded by the browser and the resulting PCM and grid are saved locally under `music/custom`. Supply the tempo if known. Imported drum intensities and drops are estimates from spectral changes. The built-in cues use the original sequencer's stem data.
2. Select **Story** for moving between locations or lock to **Harbor**, **Tunnel** or **Bridge**. Adjust **Beat response** for zoom, vibration, color separation and exposure. Space toggles playback, J and L jump between drops, and arrow keys step by frame.
3. Pick the output size and **Render video**. The preview remains widescreen. The vertical export changes the camera distance and field of view. The local encoder writes a time-stamped MP4 under `renders/`. Only one export or track build runs at once.

The editor uses preset shots and procedural scenes. It does not interpret free-form prompts or generate footage with a video model. The car has keyframed yaw and countersteering, approximate wheel rotation and screen-space shutter blur. The paint uses a synthetic HDR environment. The road uses a second camera and a roughness shader. For path-traced reflections, use the separate Cycles scene.

## How the original 45-second edit works

The [six reference studies](REFERENCES.md) use publicly available YouTube cover images, stills and creator descriptions. No reference frames, soundtracks or game assets were incorporated. The T09 coupe, roads, lights, city facades and effects are generated from code.

The lead camera starts behind the rear axle. At 2.50 seconds a wheel insert leads into a taillight detail. The first drop at 5 seconds opens the tunnel. The camera crosses in front at 7.50 seconds and rises onto the bridge at 10. The second movement switches to a warmer grade. The last movement introduces the amber car at 30 seconds. Both pull away at 42.50. The original 45-second edit has 23 shots and six drop cues.

- `director.js` contains the shot list in beats, tracking rigs, countersteer, particle spray and the two-car sequence.
- `world.js`, `car.js` and `optics.js` build the geometry, HDR light bands, reflected pavement, motion blur, glow and color response. Three.js r175 and its MIT license are in `vendor/`.
- `score.py` uses the parent project's NumPy synth, original note sequences, an engine sweep and stereo road noise. [WAV](music/relay.wav) · [MP3](music/relay.mp3) · [Cue data](music/relay.json)
- `studio.py` serves the editor. It drives a separate Chrome WebGL canvas at explicit timestamps and pipes JPEG frames into FFmpeg for H.264 and AAC encoding. Export timing is independent of live playback speed.

## Rebuild

Run from this folder, keeping the parent `phonk_audio.py` and `out/` folder in place. The local environment is already installed. A fresh installation uses Python 3.13, uv, Google Chrome with WebGL 2 and FFmpeg with libx264. Blender is optional and uses its own environment.

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python studio.py serve --open
```

The command-line renderer replaces outputs with the same name. These example names keep the supplied videos intact.

```sh
.venv/bin/python studio.py render --name relay-take --size 1080p
.venv/bin/python studio.py render --track 01_midnight_drift --size vertical --name drift-take
.venv/bin/python studio.py render --size 4K --name plate --stills 0 6.13 38.6
.venv/bin/python studio.py batch --look tunnel --size preview --name review
.venv/bin/python verify.py
```

To update the hero model run `.venv/bin/python studio.py glb`. To rebuild the Night Relay WAV and cue data run `.venv/bin/python score.py`, then regenerate the listening copy with `ffmpeg -y -i music/relay.wav -q:a 2 music/relay.mp3`. These commands replace their respective generated assets. The supplied video checks in `verify.py` use FFprobe, FFmpeg, Pillow and Chrome.

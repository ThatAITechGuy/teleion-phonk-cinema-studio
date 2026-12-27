# Signal · production notes

[Watch the five-minute film](renders/signal.mp4) · [20 frames](renders/signal-grid.jpg) · [Music](music/signal.mp3) · [Full-resolution stereo WAV](music/signal.wav)

Signal was rendered in Three.js from geometry and shaders at 1920 × 1080 and 30 fps. Its five movements run for 36 bars each at 144 BPM. The new instrumental uses the local synth, with ten drops, a quieter telescope passage and a fading piano figure at the end. The NR mark, the dancers and the T09 coupe return from Afterlight. The final chapter contains lightning and rhythmic lights.

| Time | Chapter | Construction |
| --- | --- | --- |
| 0:00 | The Last Tram | The Godot route directs the tram across the open bridge. Lit windows spread through the town. |
| 1:00 | Salt Line | The road rises and bends. Two cameras follow the curve from hood height and above the coast. The second coupe joins midway. |
| 2:00 | The Night Collector | The roof opens, the refractor separates into parts and rays illustrate the focus. |
| 3:00 | Red Shift | Nine shots move through an invented nebula, a ring system with 1,650 rocks and a volcanic moon. |
| 4:00 | Return Signal | A rain-soaked night run with neon dancers, moving cameras and pulsing roadway lights. |

## Two full-length remakes

Open the [screening room](Screening.html), select either title, then choose **Compare with original**. Play or seek in the left player. The right player is muted and periodically corrected to the same time. This is a playback comparison with independent video decoders, so it can drift by a few frames.

[The Last Tram](renders/the-last-tram.mp4) follows the nine ten-second scenes of the original Godot / Panda3D film. It uses the original town dimensions, bridge closure, path through nodes 2, 1, 0, 7, 6, 5, 4, and delivery timing. The tram body, lamps, water and lighting are newly drawn. [Nine frames](renders/the-last-tram-grid.jpg)

[The Night Collector](renders/the-night-collector.mp4) ports the original Blender miniature, camera cues, telescope component offsets, focus shift and shutter timing. Three.js uses different reflections, shading and depth of field. The rays illustrate the optical path schematically. [Nine frames](renders/the-night-collector-grid.jpg)

Both 90-second films retain the existing local narrator and music mixes and the original caption timings. The images are new renders. The five-minute film uses alternate 60-second arrangements and the Signal score. Local sources are under [Motion Lab Studio 03](../../motion-lab-2026-11-08-studio/), especially [the city](../../motion-lab-2026-11-08-studio/scenes/godot_tram/world.json), [route](../../motion-lab-2026-11-08-studio/research/godot-route.json), [Panda3D sequence](../../motion-lab-2026-11-08-studio/source/godot_cpu_film.py) and [Blender source](../../motion-lab-2026-11-08-studio/source/cinema_scene.py).

## Reference notebook · checked 26 December 2026

Teleion Intel's public index led to four useful ideas. I read the entries as technique descriptions and built the scenes locally. No source code or assets from the indexed games were imported.

- [Nightdrive](https://intel.teleionlabs.com/i/github-starknightt-nightdrive-ac7745197f) pairs procedural terrain with changing light. Salt Line advances a common road coordinate through the elevation profile and shifts the sky toward dusk.
- [Skyward](https://intel.teleionlabs.com/i/github-arjunemirchandani-skyward-flight-simulator-d422b48764) contrasts chase and cockpit cameras above generated coastlines. Compare the overhead opening at 1:00 with the hood view at 1:12.
- [Paper World](https://intel.teleionlabs.com/i/github-aadil6971-paperworld-b2d02281ff) uses folded terrain. Here low-poly silhouettes make the distant shoreline distinct from the wet road.
- [Neon Drift](https://intel.teleionlabs.com/i/github-trustworthy-coder-neon-drift-a6ced3249a) suggested urban drift lighting. The 4:00 finale uses instanced buildings and emissive guardrails.

The YouTube studies used public preview stills and descriptions. No footage or soundtrack was downloaded or embedded.

- [Enoden cab view](https://www.youtube.com/watch?v=ilAMBhrPgzk) for the transition from a dense settlement to open water.
- [Carmel and Big Sur coastal drive](https://www.youtube.com/watch?v=UG2HRfFjLNs) for changing foreground trees, road edges and water sight lines.
- [Horsehead Nebula zoom](https://www.youtube.com/watch?v=-PQpNb_yJVE) for the change in scale from a field of stars to a fly-through. The planet and moon in Signal are fictional.

## Rebuild

The local environment is described in [README.md](README.md). Run from this directory. The first two commands regenerate the packaged inputs. The three export commands below use fresh filenames.

```sh
.venv/bin/python library.py
.venv/bin/python signal_score.py
ffmpeg -y -i music/signal.wav -q:a 2 music/signal.mp3
.venv/bin/python fast_export.py --track signal --name signal-take --mbps 15
.venv/bin/python fast_export.py --track last_tram --name tram-take --mbps 9
.venv/bin/python fast_export.py --track night_collector --name observatory-take --mbps 9
.venv/bin/python verify.py
```

The reusable modules are [archive.js](archive.js) for Motion Lab, [signal_road.js](signal_road.js) for the road, [orbit.js](orbit.js) for space, [signal.js](signal.js) for editing and glow, and [signal_score.py](signal_score.py) for music. The quick-take audio importer remains limited to 45 seconds. Choose the built-in Signal track for the five-minute timeline.

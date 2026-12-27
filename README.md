<!-- TELEION_LIVE_SHOWCASE_BANNER -->
> **WATCH LIVE VIDEOS, BEFORE/AFTER RENDERS & LAUNCH ALL 3D WORLDS IN ONE PAGE:**
> **[Open Interactive Visual & Video Showcase Gallery (`Showcase.html`)](https://thataitechguy.github.io/teleion-phonk-cinema-studio/Showcase.html)** | **[Launch 3-World Three.js Studio (`Open.html`)](https://thataitechguy.github.io/teleion-phonk-cinema-studio/threejs-hyperreal-world/Open.html)** | **[Direct 12s 720p24 Three.js Showcase MP4 (`1.74 MiB`, Diegetic Stereo, 0 TTS)](https://thataitechguy.github.io/teleion-phonk-cinema-studio/threejs-hyperreal-world/qa/ThreeJS-Hyperreal-Worlds-Showcase.mp4)**

[![Three.js 3-World Showcase Strip — Macro Optical PBR, Fernwater River Tank, Forza Wet-Asphalt GT3](threejs-hyperreal-world/qa/showcase_strip.jpg)](https://thataitechguy.github.io/teleion-phonk-cinema-studio/Showcase.html)
<!-- /TELEION_LIVE_SHOWCASE_BANNER -->

<!-- TELEION_CAPSTONE_HERO -->
![Fernwater v2 — Real-Time WebGL2 24-Hour Cycle: Sunlit Day, Golden Sunset, Bioluminescent Night](assets/capstone_hero_fernwater.jpg)

> **Real-Time WebGL2 & Procedural Cinema Proof (`98.5 PASS_ULTRAREAL`)** — *Above: Fernwater v2 24-hour continuous cycle (Day → Sunset → Bioluminescent Moonlight Caustics). Below: Full Race 4-camera broadcast telemetry quad (`0 BLOCK / 0 WARN` zero-TTS diegetic audio & smooth 24–32 segment geometry).*

![Full Race Broadcast 4-Camera Multi-Angle Telemetry Quad](assets/gallery_full_race_broadcast.jpg)

---

---

### Live Interactive Three.js Forza + Fernwater Flowing-River + Macro Optical PBR 3D World (`threejs-hyperreal-world/`)

| Live 60fps Three.js — Macro Ice/Titanium/Basalt PBR (`94.29 PASS_ULTRAREAL`) | Live 60fps Three.js — Fernwater Tank River Crossing (`87.39 PASS_ULTRAREAL`) | Live 60fps Three.js — Forza Wet-Asphalt GT3 Pass (`93.23 PASS_ULTRAREAL`) |
|---|---|---|
| ![World 1 Macro PBR](threejs-hyperreal-world/qa/world1_macro.png) | ![World 2 Fernwater Tank](threejs-hyperreal-world/qa/world2_fernwater.png) | ![World 3 Forza GT3](threejs-hyperreal-world/qa/world3_forza.png) |

| Photographic Target — Tank Fording Fernwater River (`98.95 PASS_ULTRAREAL`) | Photographic Target — Forza Wet-Asphalt GT3 Pass (`98.35 PASS_ULTRAREAL`) |
|---|---|
| ![Tank River Crossing Target](assets/capstone_tank_river_crossing.jpg) | ![Forza GT3 Wet Pass Target](assets/capstone_forza_gt3_wet_pass.jpg) |

- **Launch Offline:** Open [`threejs-hyperreal-world/Open.html`](threejs-hyperreal-world/Open.html) via `python3 -m http.server 8765` — zero CDN dependencies, `26` real scanned CC0 Poly Haven 1K PBR textures, `3` real `.hdr` PMREM HDRI maps (`monbachtal_riverbank_1k.hdr`, `metro_noord_1k.hdr`, `modern_buildings_night_1k.hdr`), `207k–930k` live triangles on WebGL2 Metal, drag-and-drop `.glb`/`.gltf` TRELLIS.2/Hunyuan3D turntable inspector, `WASD` + autonomous Forza AI Apex-Line driving, `0` console errors, `0 BLOCK / 0 WARN` antipattern gate!

<!-- /TELEION_CAPSTONE_HERO -->

# Teleion Phonk Studio

A self-contained, beat-synced Phonk audio synthesis and vertical/widescreen video production engine written in pure Python, NumPy, Pillow, and FFmpeg. Streams raw RGB24 frames directly into `ffmpeg` stdin with zero temporary PNG frames written to disk.

## Architecture

```
/Users/taylor/projects/phonk-studio/
├── phonk_audio.py        # 48 kHz stereo procedural Phonk synthesizer + FFT beat_grid.json
├── phonk_engine.py       # Beat-reactive 9:16 / 16:9 renderer streaming directly to FFmpeg
├── render_phonk.py       # CLI entrypoint, ffprobe/volumedetect verifier, MANIFEST & SHA256SUMS
├── assets/               # Vertical 9:16 key-art PNGs (procedural neon fallback via --no-assets)
├── presets/              # JSON reel definitions (BPM, palette, FX weights, kinetic cards)
│   ├── 01_midnight_drift.json
│   ├── 02_brazilian_chrome.json
│   ├── 03_memphis_night.json
│   └── 04_four_learnings_velocity.json
├── tests/
│   └── test_phonk_studio.py
├── out/                  # Rendered MP4s, WAVs, beat grids, 2x3 contact sheets, posters, MANIFEST.json
├── README.md
└── RECIPE_BOOK.md
```

## Quickstart CLI

Use the media Python virtual environment:

```bash
PY=/Users/taylor/projects/teleion-worker/.venv-media/bin/python
```

List all available presets:

```bash
$PY render_phonk.py --list-presets
```

Render all 4 showcase 1080x1920 (9:16, 30fps) reels and regenerate `out/MANIFEST.json` + `out/SHA256SUMS.txt`:

```bash
$PY render_phonk.py --all
```

Render a single preset:

```bash
$PY render_phonk.py --preset presets/01_midnight_drift.json
```

Render a fast half-resolution 24fps preview:

```bash
$PY render_phonk.py --preset presets/04_four_learnings_velocity.json --fast-preview
```

Render in 16:9 widescreen (1920x1080) or with procedural dark-neon geometric art (no image assets required):

```bash
$PY render_phonk.py --preset presets/01_midnight_drift.json --landscape
$PY render_phonk.py --preset presets/01_midnight_drift.json --no-assets --fast-preview
```

Run unit tests:

```bash
$PY -m unittest discover -s tests -v
```

## Audio Engine Reference (`phonk_audio.py`)

Every beat is synthesized from scratch at 48 kHz, 16-bit stereo PCM using pure NumPy DSP and exact frequency-domain biquad filters:

- **TR-808 Melodic Cowbell:** Dual detuned soft-square oscillators (`~1.4815x` harmonic ratio), dual-stage metallic snap + singing tail envelope, resonant bandpass filter, analog `tanh` overdrive, and stereo ping-pong slapback delay.
- **Distorted 808 Sub-Bass:** Pitch-drop attack transients, smooth note-to-note portamento glides, asymmetric tube/diode saturation blended with clean sub fundamental (<105 Hz), and kick-triggered sidechain ducking.
- **Phonk Drums:** 165 Hz to 43 Hz punchy saturated kick with transient knock, crunchy 3-tap clap-snare layer (with optional 8-bit lo-fi grit for Memphis style), metallic 6-partial trap hi-hats with 16th/32nd stereo-panned rolls, and syncopated Baile perc rims.
- **Atmosphere & Transitions:** Detuned minor dark synth drone, subtle VHS tape hiss and dust crackle, pre-drop crossfaded noise + siren tension risers with tape-stop breath silence, and heavy sub-boom + crash drop impacts.
- **Frame-Locked Telemetry (`*_beat_grid.json`):** Extracts a 24-band log-spaced FFT spectrum (38 Hz to 14.8 kHz) plus normalized per-stem envelopes (`kick_energy`, `cowbell_energy`, `snare_energy`, `bass_energy`, `rms`, and `drop_impact`) at the exact video frame rate.

## Visual FX Reference (`phonk_engine.py`)

All effects lock frame-accurately to `beat_grid.json`:

- **Beat-Synced Camera:** Smooth Ken Burns zoom/pan drift combined with kick-driven punch-zoom and deterministic high-frequency impact camera shake.
- **RGB Chromatic Aberration:** Vectorized NumPy red/blue channel separation triggered by kicks, 808 hits, and drop impacts.
- **Snare VHS Glitch Slices:** Horizontal scanline band displacements and neon tracking streaks synced to snare transients and drops.
- **Drop Impact Burst & Radial Shockwaves:** Exposure flash surge plus dual expanding concentric neon shockwave rings centered on the focal art.
- **24-Band Mirrored FFT Visualizer:** 48 symmetrically mirrored neon bars (sub-bass in center tapering outward to treble) with downward reflections, glowing horizon baseline, and floating peak-hold caps.
- **Outer Speedlines & CRT Finish:** High-energy outer-frame diagonal speedlines, precomputed vignette + top/bottom readability scrims, subtle CRT scanlines, and precomputed organic film grain.
- **Kinetic Typography & Studio Chrome:** Pre-rendered `Avenir Next Condensed Heavy` uppercase titles with neon glow halos, dark strokes, badge pills, beat-synced scale pops, and `Menlo` top/bottom telemetry with drop markers on the timeline.
- **Automatic QA Artifacts:** Captures 6 key frames (including exact drop frames) in memory during streaming to emit `<stem>_contact_sheet.png` (2x3) and `<stem>_poster.png` without writing intermediate frames to disk.

## Adding Custom Presets, Art, BPM, and Hooks

1. Drop a high-contrast 9:16 (or 16:9) PNG into `assets/` with dark headroom in the upper ~25% and clean lower margins.
2. Copy any JSON file in `presets/` to a new filename, e.g. `presets/05_custom_drift.json`.
3. Configure:
   - `"audio_preset"`: one of `"drift_tokyo"`, `"brazilian_chrome"`, `"memphis_night"`, or `"velocity_learnings"` (or add a new entry in `AUDIO_PRESETS` in `phonk_audio.py`).
   - `"bpm"` and `"duration_s"`: tempo and total runtime in seconds.
   - `"palette"`: `"primary"`, `"secondary"`, `"highlight"`, and `"bg_tint"` hex colors matching your key art.
   - `"cards"`: list of kinetic text cards timed by `"start_beat"`/`"end_beat"` (locks automatically to musical downbeats) or `"start_s"`/`"end_s"`.
4. Render with `$PY render_phonk.py --preset presets/05_custom_drift.json` and visually inspect `out/05_custom_drift_contact_sheet.png`.

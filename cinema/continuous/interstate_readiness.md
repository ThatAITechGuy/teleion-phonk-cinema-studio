# Interstate 8th Prototype — Readiness & Render Verification Note

**Inspected Source:** [`interstate.js`](file:///Users/taylor/projects/phonk-studio/cinema/continuous/interstate.js) (`286` lines)  
**Audio Master:** [`worker/music/interstate-bed.m4a`](file:///Users/taylor/projects/phonk-studio/cinema/continuous/worker/music/interstate-bed.m4a) (`72,454,890` bytes / `69.1 MB`, 1-hour Kaggle synth bed)  
**Stage Integration:** [`stage.html`](file:///Users/taylor/projects/phonk-studio/cinema/continuous/stage.html) (line 13 already routes `mode: "interstate"` → `import("./interstate.js")`)

---

## 1. Readiness Audit

| Component | Path / Reference | Status |
|---|---|---|
| Cockpit POV, RHD analog dials (`km/h`, `×1000 r/min`, `TEMP`), live rear-view mirror RT | `interstate.js:21-130` | Complete & self-contained |
| Starfield + Andromeda (`m31.jpg`) cosmic sky dome & ridge horizon | `interstate.js:131-162` | Verified (`assets/sky.jpg`, `assets/m31.jpg` present) |
| Wet scrolling highway shader + asphalt normal/albedo (`asphalt_02_diff_2k.jpg`) | `interstate.js:167-189` | Verified (`assets/asphalt_02_diff_2k.jpg` present) |
| Procedural pine silhouette instancing, guardrails, sodium-vapor overhead gantries | `interstate.js:198-252` | Complete |
| 3 passing cars via `createCar()` (now inheriting our fixed embossed license plates!) | `interstate.js:253-281` | **Upgraded** via Track 6B `plate_gen.js` patch in `../car.js` |
| Still contact proofs | `proofs/intertest.jpg`, `proofs/inter2.jpg` | Present & verified |
| Audio bed | `worker/music/interstate-bed.m4a` | Present (`69.1 MB`) |

---

## 2. Why Not Rendered Locally Today

- `cinema/continuous/` + hardlinked `~/Movies/Night Relay/` currently occupy `~9.3 GB`, and free root disk space is tight (~18 GB before WS01 cache cleanup / cloud offload of `Rain Glass` `2.74 GB` and `Willow Run` `2.15 GB`).
- Rendering a full 1-hour master (`86,400` frames) or 180s looping seamless GOP segment + mux needs comfortable scratch headroom (`≥ 3–4 GB` free beyond safe threshold) and sustained GPU encoding.

---

## 3. Exact Render Commands (Run Once WS01 Frees Disk Space)

### Option A — Compact 30-Second Preview Proof (`< 20 MB`, Safe Anytime)
```bash
cd /Users/taylor/projects/phonk-studio/cinema/continuous
../.venv/bin/python render.py interstate_preview 30 \
  --rate 5.2 --gop 2 \
  --opts '{"mode":"interstate","w":1280,"h":720,"fps":24,"samples":1,"ev":1.12}'

ffmpeg -y -threads 2 -i cache/interstate_preview.mp4 -i worker/music/interstate-bed.m4a \
  -t 30 -map 0:v:0 -map 1:a:0 -c:v copy -c:a copy -movflags +faststart \
  cache/interstate_preview_muxed.mp4
```

### Option B — Seamless 1-Hour Edition (`Interstate — 1 hour.mp4`, ~180s Period = Exact Seamless Cycle)
Notice `interstate.js:264` uses `b = TAU * u / 180` (`180.0s` harmonic loop across steering, camera sway, traffic orbits, and `30 m/s` road travel = `5,400 m = 80 × 67.5 m` lamp spans = `24 × 225 m` pine spans = `2,160 × 2.5 m` post spans — mathematically exact periodic repeat at `180.0s`!).
```bash
cd /Users/taylor/projects/phonk-studio/cinema/continuous
# 1. Render one 180-second (4,320-frame) 1080p@24 HEVC base loop (no B-frames, 2s GOP):
../.venv/bin/python render.py interstate_loop 180 \
  --rate 6.5 --gop 2 \
  --opts '{"mode":"interstate","w":1920,"h":1080,"fps":24,"samples":2,"ev":1.12}'

# 2. Mux 20 seamless loops (3600.0s) with the continuous 1-hour audio master via master.py:
../.venv/bin/python -c "
from pathlib import Path
from master import build, C, OUT
build(
    C/'interstate_loop.mp4',
    Path('worker/music/interstate-bed.m4a'),
    OUT/'interstate.mp4',
    [(0, 4320)] * 20,
    'Interstate',
    credit='Night Relay. Cockpit-POV highway drive with live rear-view reflection, embossed Touring plates, and 1-hour interstate synth master.',
    fps=24,
)
"
```

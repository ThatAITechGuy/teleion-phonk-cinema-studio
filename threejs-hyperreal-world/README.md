# Teleion Hyperreal 3D World (Three.js r185 • 100% Offline WebGL2)

A museum-grade, zero-CDN, offline-ready **Three.js WebGL2** interactive 3D studio combining **real scanned CC0 Poly Haven 1K PBR texture sets**, **3 real 1K `.hdr` HDRI Image-Based Lighting maps (`RGBELoader` + `PMREMGenerator`)**, **real photogrammetry glTF models (`fern_02`, `rock_moss_set_01`)**, **`ACESFilmicToneMapping`**, and **`PCFSoftShadowMap`** across **three seamless 60 FPS animated 3D worlds**.

## Three Seamless Interactive 3D Worlds (`Open.html`)

### 1. World 1 — Macro Optical PBR & Q-Octree Foundry
Real-time 3D upgrade of the optical material quartet resting on a wet honed-basalt plinth:
- **Crystal Glacial Ice Block:** `MeshPhysicalMaterial` (`transmission: 0.98`, `ior: 1.31`, `thickness: 1.9`, `dispersion: 0.09`, `clearcoat: 1.0`), 150 instanced trapped freeze-column micro air bubbles, internal crystal fracture planes, feathered organic meltwater meniscus shader, and a **live animated rainbow dispersion caustic light shader** projected onto the wet basalt stone.
- **CNC-Milled Brushed Aerospace Titanium / Damascus Bar:** Physical `anisotropy: 0.85`, brushed Damascus grain normal/roughness maps blended with real Poly Haven `metal_plate` micro-detail, and subtly heat-blued chamfered titanium collar bolts.
- **Wet Mossy Volcanic Basalt Boulder:** High-subdivision `64×48` displaced sphere using real scanned Poly Haven `mossy_rock` (`diff`, `nor_gl`, `rough`, `disp`) with glistening wet clearcoat sheen, accompanied by a real photogrammetry `rock_moss_set_01` boulder.
- **Sculpted Forged Carbon-Fiber Motorsport Aero Vane:** Swept NACA-profile carbon airfoil with 2×2 twill weave normal/roughness maps (`clearcoat: 1.0`) mounted on a billet titanium stand.
- **Q-Octree & glTF Inspector Mode:** Press **`O`** to toggle the 4-level spatial **3D Q-Octree error-subdivision visualization** (`THREE.LineSegments`), press **`E`** for smooth **Animated Exploded View**, click **Scan Rock / Scan Fern** to inspect bundled CC0 photogrammetry scans, click **Export GLB** to download binary glTF 2.0 via `GLTFExporter`, or **drag-and-drop ANY `.glb`/`.gltf` file** directly onto the viewport for automatic HDRI relighting.

### 2. World 2 — Fernwater Flowing-River Canyon
- **Real Environment & Scanned PBR Terrain:** `monbachtal_riverbank_1k.hdr` PMREM IBL, golden canyon sunlight, volumetric dawn sunbeam shafts, real scanned `ganges_river_pebbles`, `forest_ground_04`, `mossy_rock`, and `bark_willow` maps with wet-bank roughness darkening (`roughness -> 0.085`).
- **Real Photogrammetry Foliage & Boulders:** Instanced real 3D scanned `fern_02` ferns with Fernwater v2 multi-frequency vertex-shader wind sway, `rock_moss_set_01` river boulders, and feathery alpha-to-coverage spruce conifers.
- **Fernwater v2 Custom GLSL Flowing River:** Live planar mirror reflection render target, obstacle-deflected streamlines around every boulder and the fording tank, physical Schlick Fresnel (`F0 = 0.02037`), Beer-Lambert emerald-teal depth absorption, dual-layer animated Voronoi underwater caustics, sunlit specular glints, and aerated white foam wakes.
- **Full 3D Rigged & Animated Next-Gen MBT Tank Fording:** Hierarchical rig (`hull` heave/pitch/roll, independent yaw-scanning `turret`, pitch-stabilized `mantlet + 120mm L/55 barrel`, CITV emerald optic, RWS, 14 rotating road wheels with individual bounce, live scrolling rubber-pad track tread UVs, twin warm LED convoy headlamps, and bow-wave water spray particles).
- **Articulated `MANN-Lite` Red Fox:** Smooth articulated quadruped with fibrous fur PBR maps trotting along the opposite mossy boulder bank while tracking the fording tank.

### 3. World 3 — Forza Horizon Wet-Asphalt Mountain Pass
- **Wet Alpine Highway (`asphalt_02` + Planar Mirror Puddles):** Closed 380m mountain pass circuit with real scanned 1K `asphalt_02` PBR maps, live planar reflection camera, **GLSL Rain-Puddle Roughness Modulation** (`0.76 -> 0.04` mirror puddles), stochastic raindrop splash rings, metallic W-beam guardrails, sweeping amber pass lamps, Alpine Twilight Sky Dome + `modern_buildings_night_1k.hdr` / `metro_noord_1k.hdr` PMREM reflections, and falling atmospheric rain streaks.
- **Full 3D Rigged & Animated GT3 Endurance Supercar:** Smooth multi-station lofted Liquid Titanium Metallic widebody shell (`clearcoat: 1.0`, 4 switchable liveries), smoked teardrop canopy, exposed 2×2 forged-carbon splitter/diffuser/canards/louvers, **active hydraulic DRS swan-neck rear wing** (flattens at high speed, pitches into airbrake under braking), 4 spinning & front-steering 10-spoke bronze center-lock wheels, **incandescent orange-hot carbon-ceramic brake rotors** driven by thermal braking physics, double-wishbone roll/pitch suspension, volumetric LED headlights, twin laser-red LED tailbars, and dynamic rain-spray rooster-tail wake.
- **Driving & 4 Live Cameras:** Autonomous **Forza AI Apex-Line Demo (default ON)** OR instant manual driving with **`W/A/S/D` / Arrow Keys + `Space` brake** (`P` toggles AI Autopilot), plus **`C`** to switch between **Forza Chase Cam**, **Wheel-Well Action Cam**, **Helicopter Orbit**, and **Trackside Pass**.

## Quick Start (100% Offline)

Serve the folder locally using Python's built-in HTTP server (required for ES module & `.hdr`/`.gltf` loading):

```bash
python3 -m http.server 8080
```

Then open `http://127.0.0.1:8080/Open.html`.

### Keyboard Shortcuts
| Key | Action |
| --- | --- |
| `1` / `2` / `3` | Switch between Macro PBR, Fernwater River, and Forza Wet Pass |
| `H` | Hide / show minimal glass HUD for pure cinema capture |
| `O` / `E` | World 1: Toggle 3D Q-Octree overlay / Animated Exploded View |
| `W A S D` / Arrows / `Space` | World 3: Instant manual GT3 driving & braking |
| `C` / `P` | World 3: Cycle 4 live cameras / Toggle Forza AI Autopilot |

## Automated Visual QA & Gate Results

All three worlds are verified automatically in Headless Chrome WebGL2 (`qa/capture_worlds.py`), visually inspected at 1280×720, and audited against the Teleion Photorealism Setpoint Evaluator, Cinema Antipattern Gate, and Secret/Path Sanitizer (`qa/qa_report.json`):

| World | Capture | Photoreal Score | Verdict | Spectral `beta` (`R²`) | Low-Poly Risk | Fractal Risk | ACES | Chrome Errors |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| World 1 — Macro PBR Foundry | `qa/world1_macro.png` | **94.29 / 100** | `PASS_ULTRAREAL` | `2.72` (`0.959`) | `0.031` | `0.000` | `100.0` | `0` |
| World 2 — Fernwater River Canyon | `qa/world2_fernwater.png` | **87.39 / 100** | `PASS_ULTRAREAL` | `2.44` (`0.853`) | `0.000` | `0.008` | `100.0` | `0` |
| World 3 — Forza Wet Mountain Pass | `qa/world3_forza.png` | **93.23 / 100** | `PASS_ULTRAREAL` | `2.92` (`0.977`) | `0.010` | `0.000` | `100.0` | `0` |

- **Mean Photorealism Score:** **`91.64 / 100`** (`3 / 3 PASS_ULTRAREAL`)
- **Cinema Antipattern Gate:** `0 BLOCK`, `0 WARN`
- **Strict Path & Secret Sanitizer:** `0` findings (`100%` clean)

## Running Tests & Capturing Fresh QA Frames

```bash
python3 qa/capture_worlds.py
python3 -m unittest discover -s tests -v
```

See [ATTRIBUTION_CC0.md](./ATTRIBUTION_CC0.md) for Poly Haven CC0 1.0 and Three.js MIT license credits.

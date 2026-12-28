# Teleion Multi-Platform Social Media Video Factory (Native 9:16 WebGL2 + Zero TTS)

A 1-command local studio that turns live 60 FPS Three.js WebGL2 worlds, hyperreal reference plates, and before/after neural graphics comparisons into **ready-to-post `1080×1920` (9:16) vertical Social Reels** (YouTube Shorts, Instagram Reels, TikTok) plus **compact `< 1.85 MiB` `720×1280` HD GitHub Pages web previews**, timed **SRT/VTT captions**, and an **A/B/C 3-Hook `publish_pack.json`** — with **zero robotic TTS** and **100% procedural stereo audio mastered to `-14 LUFS`**.

![Teleion 3-Pack 9:16 Social Reels Preview](output/previews_web/social_reels_3pack_strip.jpg)

## What It Generates (1 Command)

```bash
uv run --with numpy --with pillow python3 social_video_factory.py --render-pack
```

Or selectively re-render specific reels (`--reels 1`, `--reels 1,2`, etc.):

```bash
uv run --with numpy --with pillow python3 social_video_factory.py --render-pack --reels 1
```

### Included Ready-to-Post Vertical Social Reels (15s · 24fps · `-14 LUFS` Stereo · 0 Robotic TTS)

| # | Reel | Live Engine / Assets | Styles / Beats | Procedural Stereo Audio (`audio_forge.py`) |
|---|---|---|---|---|
| **1** | **GT3 StyleFX + Drift Phonk** | Native `1080×1920` Headless Chrome Metal render of `StyleFXStudio.html` (534,656 tris, real CC0 PBR + HDRI) with animated split-wipe & cinematic orbit | Vision3 500T Anamorphic → Cinestill 800T Red Halation → Bleach-Bypass ENR → Arcane Painterly Kuwahara PBR → FLIR Ironbow Thermal | `phonk_drift_gt3`: 130 BPM 808 sub-bass (mono-safe `< 120 Hz`), Memphis cowbell hook, crisp trap hi-hats & GT3 exhaust revs |
| **2** | **Fox Hyperreal Motion AI** | 98,880-tri anatomical `fieldwork-quadrupeds` Before/After animated wipes + biological macro & LOVO anti-overfitting explainer | Macro Biology (IOR 1.55/1.376) → Portrait `86.7→96.4 ULTRAREAL` wipe → Motion `Low-Poly -91%` wipe → LOVO `-83.1%` unseen error → Rotary Gallop | `ai_tech_pulse_fox`: Documentary harmonic pulse, woodland stereo ambience & crisp micro-transients |
| **3** | **Rain Over Leaves ASMR** | Native `1080×1920` Headless Chrome Metal render of `Rain-Fernwater-1080p.html` (986,868 tris, sliding water droplets, Voronoi caustics) | Misty Dawn Rain → Concentric Creek Ripples (`98.45`) → Golden-Amber Forest Shower → Twilight Bio-Caustic Fireflies | `asmr_rain_leaves`: Stereo canopy rainfall, Minnaert resonant broadleaf droplet plinks & low-passed flowing creek |

## Engineering & Quality Guardrails Built In

- **Multi-Platform Safe-Zone Kinetic Typography (`platform_profiles.json`):** Supports `youtube_shorts`, `instagram_reels`, `tiktok`, `x_landscape`, and `square_feed`. Frosted-glass hook cards (`y = 13%..23.5%`) and lower metric pills (`y = 70%..75.6%`) with right-rail clearance (`x <= 84%`) stay 100% clear of platform UI buttons, handles, and caption zones.
- **Zero Robotic TTS (`AP-A01`–`AP-A06`):** Pure-NumPy stereo 48 kHz procedural foley & music (`audio_forge.py`) with a Frame-0 acoustic transient (`0.05–0.06s`), mono-safe low-end, and FFmpeg EBU R128 `loudnorm=I=-14.0:TP=-1.5:LRA=11`.
- **Dual-Output Encoding (`yuv420p`, `SAR 1:1`, `+faststart`):**
  - Full upload masters (`output/renders_1080x1920/*.mp4`, `1080×1920` CRF 20, kept local for direct YouTube/IG/TikTok upload).
  - Compact web previews (`output/previews_web/*_web.mp4`, `720×1280` HD strictly `<= 1.85 MiB` for GitHub Pages inline playback).
- **Timed Captions & A/B/C Hooks:** Generates strict `<= 2`-line `.srt` + `.vtt` caption files per Reel plus 3 title/hook variants & platform hashtags in `output/publish_pack.json`.

## Verified QA & Security Checks

- **Unit Tests (`tests/test_social_factory.py`):** `4/4` PASS (zero-TTS audio synthesis & transient checks, safe-zone overlay dimensions & bright Frame-0 luminance, platform profile schema, SRT/VTT `<= 2`-line format).
- **Cinema Anti-Pattern Gate (`antipattern_gate.py`):** **`0 BLOCK / 0 WARN`** across all source code, all 3 `1080×1920` masters, and all 3 `720×1280` HD web previews (`9/9` targets PASS).
- **High-Poly Flatness & Parallel Poly-Line Critic (`AP-C08`/`AP-C09`):** `3/3 PASS_RICH_ORGANIC_SURFACE` (`flat_risk 0.004–0.019`, `0` flags).
- **Sanitizer (`sanitizer.py --strict-paths`):** `0` secrets, `0` PII, `0` local home paths, every published artifact strictly `<= 1.95 MiB`.

## Running Tests

```bash
uv run --with numpy --with pillow python3 -m unittest discover -s tests -v
```

# Teleion Phonk Studio Recipe Book

Production recipes, tempo/scale design rules, and multi-tool workflows for pairing Phonk Studio with Nano Banana, Blender, Seedance, and Muse reels.

## Preset Matrix & Musical Guide

| Preset ID | Style | BPM | Root / Scale | Drop Bars | Duration | Visual Mood & Palette |
| :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `01_midnight_drift` | Drift Phonk | 142 | F Phrygian (F1 sub / F5 cowbell) | Bar 3, Bar 7 | 16.0s | Tokyo midnight expressway, crimson `#FF1E56` + electric cyan `#00F0FF` |
| `02_brazilian_chrome` | Brazilian Phonk | 130 | D Phrygian (D1 sub / D5 cowbell) | Bar 3, Bar 7 | 16.0s | Liquid chrome Oni mask, hot magenta `#FF1F8F` + molten amber `#FFA600` |
| `03_memphis_night` | Memphis VHS Phonk | 126 | C Minor / Phrygian (C1 sub / C5 cowbell) | Bar 3, Bar 6 | 16.0s | Gritty 1996 VHS night street, swung 16ths, 8-bit snare grit, violet `#B84DFF` + amber `#FF9B26` |
| `04_four_learnings_velocity` | Cyber Velocity Phonk | 148 | E Minor / Phrygian (E1 sub / E5 cowbell) | Bar 2, Bar 6 | 18.0s | Hyperspace cyber grid, 4 beat-locked kinetic learning cards, cyan `#00F5FF` + magenta `#FF1CF7` |

## Phonk BPM & Scale Cheat Sheet

- **120 to 128 BPM (Memphis Dark / Classic Lo-Fi Phonk):** Apply 10% to 16% 16th-note swing (`"swing": 0.14`), darken the 808 lowpass (`500-600 Hz`), enable 8-bit snare grit (`"snare_lofi_bits": 8`), and raise VHS hiss/crackle plus CRT scanline alpha (`0.18-0.22`).
- **128 to 136 BPM (Brazilian / Baile Phonk):** Use syncopated tamborzao kick steps (`[0, 3, 6, 8, 11, 14]`), hard octave 808 glides, metallic perc rims, and aggressive bass saturation (`"bass_drive": 4.4`, `"bass_lp": 940.0`).
- **138 to 146 BPM (Japanese Drift Phonk):** Straight tight 16ths (`"swing": 0.02`), driving Phrygian half-step cowbell tension (`root -> b2 -> root`), high-contrast speedlines (`1.0`), and crisp RGB split on every kick.
- **146 to 156 BPM (Cyber / Velocity Showcase):** Fast arpeggiated cowbell hooks, early Drop 1 (Bar 2 = ~3.2s) for instant short-form retention, and 2-bar card intervals so viewers can read punchy 2 to 4 word headlines effortlessly.

### Why Phrygian Works for Phonk
The flat second (`b2`, one semitone above the root) creates instant dark adrenaline in both the 808 glide and the TR-808 cowbell melody:
- **F Phrygian:** F, Gb, Ab, Bb, C, Db, Eb (MIDI cowbell sweet spot: 72 to 84)
- **D Phrygian:** D, Eb, F, G, A, Bb, C (MIDI cowbell sweet spot: 72 to 81)
- **C Phrygian:** C, Db, Eb, F, G, Ab, Bb (MIDI cowbell sweet spot: 67 to 79)
- **E Phrygian:** E, F, G, A, B, C, D (MIDI cowbell sweet spot: 76 to 88)

## Kinetic Copy & Framing Rules

- **Word budget:** Keep main card titles to 2 to 4 uppercase words (`SHIP FAST`, `FULL DRIFT`, `HEAVY METAL 808`) and subtitles to 3 to 6 words. The renderer automatically shrinks font size inside 86% safe width so text never clips.
- **Headroom discipline:** Upper kinetic cards center at `y = 17.2%` on 9:16 reels (below the top telemetry bar at `3.6%` to `7.2%`), leaving `y = 26%` to `75%` completely clear for the hero focal subject.
- **Visualizer clearance:** The 24-band mirrored FFT visualizer sits cleanly between `y = 77%` and `90%`, above the bottom timeline at `y = 93%`.
- **Beat-locked card switching:** Define `"start_beat"` and `"end_beat"` in JSON presets instead of raw seconds so changing BPM automatically keeps every card cut locked to bar downbeats.

## Multi-Tool Production Recipes

### 1. Nano Banana Key Art + Phonk Studio
1. Generate 9:16 vertical art (`756x1344` or `1080x1920`) with prompt directives: *"zero text, zero watermarks, dark atmospheric headroom in top 25%, clean dark wet foreground in bottom 20%, vivid dual-color rim lighting on central hero subject"*.
2. Save PNG into `assets/<name>.png`.
3. Sample the two dominant rim-light colors into `palette.primary` and `palette.secondary` so the neon titles, radial shockwaves, and FFT visualizer unify with the artwork.

### 2. Blender 3D Renders + Phonk Studio
1. Render either a hero still frame (Cycles/EEVEE 1080x1920 PNG with dark top sky and vignette lighting) for direct use in `presets/*.json`, OR render a silent 30fps loopable camera move MP4.
2. To lock a Blender camera animation to a Phonk Studio beat: run `phonk_audio.py --preset drift_tokyo --out-wav out/beat.wav --out-grid out/beat_grid.json` first, then read `frames[i]["kick_energy"]` and `frames[i]["drop_impact"]` inside a Blender Python driver script to keyframe camera FOV pulses, emissive shader strength, or exhaust flames directly on the beat!

### 3. Seedance AI Video Clips + Phonk Studio Audio
1. Synthesize the Phonk track first with `phonk_audio.py` and inspect `drop_times_s` in `beat_grid.json` (for example, Drop 1 at `5.07s`).
2. Cut Seedance B-roll clips right on `drop_times_s` using FFmpeg concat, then mux the Phonk Studio 48 kHz WAV (`-c:a aac -b:a 192k`) so visual scene transitions slam on the exact drop impact frame.

### 4. Muse Reels & Distilled Learnings Cards
1. Clone `presets/04_four_learnings_velocity.json`.
2. Edit the 4 `LEARNING 01..04` entries inside `"cards"` (each spans 8 beats / 2 bars = ~3.24 seconds at 148 BPM, ideal reading pace for high-energy vertical shorts).
3. Render with `render_phonk.py --preset presets/04_four_learnings_velocity.json` and verify readability across all 6 panels of `out/04_four_learnings_velocity_contact_sheet.png`.

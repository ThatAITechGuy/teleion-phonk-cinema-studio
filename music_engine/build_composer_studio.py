#!/usr/bin/env python3
"""Build self-contained offline Web Audio Studio: `music_engine/Composer_Studio.html`.

Embeds `presets_24.json` and the 12-FX catalog directly so the Studio runs 100%
offline in Safari (even over `file://`) with zero external network dependencies.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from composable_audio_dag import FX_CATALOG, load_presets_24  # noqa: E402


def build() -> Path:
    presets = load_presets_24()
    fx_meta = {
        k: {
            "label": v["label"],
            "category": v["category"],
            "defaults": v["defaults"],
            "ranges": v["ranges"],
        }
        for k, v in FX_CATALOG.items()
    }
    presets_json = json.dumps(presets)
    fx_meta_json = json.dumps(fx_meta)

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Night Relay — Composable Audio DAG Studio (24 Presets × 12 Insertable FX)</title>
<link rel="icon" href="data:,">
<style>
  :root {{
    --bg: #07090f;
    --panel: #0f1420;
    --panel2: #151c2c;
    --card: #192235;
    --border: rgba(140, 175, 255, 0.16);
    --text: #edf2ff;
    --muted: #8ea1c2;
    --accent: #ff2e63;
    --cyan: #22e6d6;
    --amber: #ffb830;
    --violet: #9d6bff;
    --green: #38e59b;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: radial-gradient(circle at 18% 0%, #161d34 0%, var(--bg) 52%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
    min-height: 100vh;
    padding: 16px;
  }}
  .app {{ max-width: 1580px; margin: 0 auto; display: flex; flex-direction: column; gap: 14px; }}
  .topbar {{
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
    background: rgba(15, 20, 32, 0.92); border: 1px solid var(--border);
    border-radius: 14px; padding: 12px 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.45);
  }}
  .brand {{ display: flex; flex-direction: column; gap: 2px; }}
  .brand h1 {{ font-size: 18px; letter-spacing: 0.02em; display: flex; align-items: center; gap: 8px; }}
  .pill {{ font: 700 10px/1 Menlo, monospace; padding: 4px 8px; border-radius: 999px; background: rgba(34,230,214,0.14); color: var(--cyan); border: 1px solid rgba(34,230,214,0.35); }}
  .brand small {{ color: var(--muted); font-size: 12px; }}
  .transport {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  button, select, input {{
    font-family: inherit; color: var(--text);
  }}
  .btn {{
    border: 1px solid var(--border); background: rgba(255,255,255,0.06);
    border-radius: 8px; padding: 7px 12px; font-size: 12px; font-weight: 700;
    cursor: pointer; transition: all 0.14s ease;
  }}
  .btn:hover {{ background: rgba(255,255,255,0.14); border-color: rgba(255,255,255,0.3); }}
  .btn.play {{ background: linear-gradient(135deg, #ff2e63, #ff5b2e); border-color: #ff6987; color: #fff; min-width: 112px; }}
  .btn.play.playing {{ background: linear-gradient(135deg, #16c784, #0ea5a4); border-color: #4bf3c5; }}
  .btn.cyan {{ background: rgba(34,230,214,0.14); border-color: rgba(34,230,214,0.45); color: #8afdf3; }}
  .btn.violet {{ background: rgba(157,107,255,0.18); border-color: rgba(157,107,255,0.5); color: #d8c3ff; }}
  .btn.amber {{ background: rgba(255,184,48,0.16); border-color: rgba(255,184,48,0.45); color: #ffe09e; }}
  .btn.tiny {{ padding: 3px 7px; font-size: 11px; border-radius: 6px; }}
  .btn.danger {{ color: #ff8ea3; border-color: rgba(255,46,99,0.35); }}
  .btn.active-m {{ background: #d9264c; border-color: #ff6685; color: #fff; }}
  .btn.active-s {{ background: #e6a817; border-color: #ffd56b; color: #111; }}
  select, input[type="number"] {{
    background: #0b101b; border: 1px solid var(--border); border-radius: 8px;
    padding: 6px 9px; font-size: 12px;
  }}
  .control-strip {{
    display: grid; grid-template-columns: 1.5fr 1.15fr 1.2fr; gap: 12px;
  }}
  @media (max-width: 1180px) {{ .control-strip {{ grid-template-columns: 1fr; }} }}
  .panel {{
    background: rgba(15, 20, 32, 0.90); border: 1px solid var(--border);
    border-radius: 13px; padding: 12px 14px;
  }}
  .panel h2 {{
    font: 800 11px/1 Menlo, monospace; letter-spacing: 0.09em; text-transform: uppercase;
    color: var(--cyan); margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between;
  }}
  .row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  .kv {{ display: flex; flex-direction: column; gap: 3px; font-size: 11px; color: var(--muted); }}
  .kv strong {{ color: var(--text); font-family: Menlo, monospace; }}
  input[type="range"] {{ accent-color: var(--cyan); cursor: pointer; }}
  #scopeCanvas {{
    width: 100%; height: 96px; display: block; border-radius: 9px;
    background: #060910; border: 1px solid rgba(255,255,255,0.08);
  }}
  .dag-grid {{
    display: grid; grid-template-columns: repeat(5, minmax(230px, 1fr)); gap: 12px;
    align-items: start;
  }}
  @media (max-width: 1280px) {{ .dag-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
  @media (max-width: 720px) {{ .dag-grid {{ grid-template-columns: 1fr; }} }}
  .lane {{
    background: linear-gradient(180deg, rgba(21,28,44,0.94), rgba(12,16,26,0.96));
    border: 1px solid var(--border); border-radius: 13px; padding: 11px;
    display: flex; flex-direction: column; gap: 8px;
  }}
  .lane.master-lane {{
    border-color: rgba(255, 46, 99, 0.45);
    background: linear-gradient(180deg, rgba(35,17,32,0.92), rgba(13,15,24,0.97));
  }}
  .lane-hdr {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; }}
  .lane-title {{ font-weight: 800; font-size: 13px; display: flex; align-items: center; gap: 6px; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
  .synth-badge {{
    font: 600 10.5px/1.3 Menlo, monospace; color: #a9c1e8;
    background: rgba(8,12,20,0.72); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 7px; padding: 6px 8px;
  }}
  .meter-track {{ height: 6px; border-radius: 99px; background: rgba(255,255,255,0.08); overflow: hidden; }}
  .meter-fill {{ height: 100%; width: 0%; background: linear-gradient(90deg, var(--green), var(--amber), var(--accent)); transition: width 0.06s linear; }}
  .insert-slot {{
    border: 1px dashed rgba(34,230,214,0.32); border-radius: 8px;
    padding: 4px 6px; display: flex; gap: 4px; align-items: center;
    background: rgba(34,230,214,0.04);
  }}
  .insert-slot select {{ flex: 1; padding: 3px 5px; font-size: 11px; min-width: 0; }}
  .fx-card {{
    background: var(--card); border: 1px solid rgba(157,107,255,0.32);
    border-radius: 9px; padding: 8px; display: flex; flex-direction: column; gap: 6px;
  }}
  .fx-card.disabled {{ opacity: 0.48; border-style: dashed; }}
  .fx-top {{ display: flex; align-items: center; justify-content: space-between; gap: 4px; }}
  .fx-name {{ font-size: 11.5px; font-weight: 800; color: #e2d4ff; }}
  .fx-cat {{ font: 600 9.5px/1 Menlo, monospace; color: var(--muted); }}
  .param-row {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; font-size: 10.5px; color: var(--muted); }}
  .param-row input[type="range"] {{ width: 92px; height: 14px; }}
  .param-val {{ font-family: Menlo, monospace; color: var(--cyan); min-width: 44px; text-align: right; }}
  .arrow-flow {{ text-align: center; font: 700 10px/1 Menlo, monospace; color: #566b8c; user-select: none; }}
  .log-box {{
    font: 11px/1.45 Menlo, monospace; color: #9de8c8; background: #070b12;
    border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
    max-height: 76px; overflow-y: auto;
  }}
  .modal-bg {{
    display: none; position: fixed; inset: 0; z-index: 60;
    background: rgba(4, 7, 13, 0.82); backdrop-filter: blur(6px);
    align-items: center; justify-content: center; padding: 20px;
  }}
  .modal-bg.open {{ display: flex; }}
  .modal {{
    width: min(860px, 95vw); background: #0f1523; border: 1px solid var(--border);
    border-radius: 14px; padding: 16px; display: flex; flex-direction: column; gap: 10px;
  }}
  textarea {{
    width: 100%; height: 340px; background: #060910; color: #9ef7d4;
    border: 1px solid var(--border); border-radius: 8px; padding: 10px;
    font: 11.5px/1.45 Menlo, monospace; resize: vertical;
  }}
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <h1>NIGHT RELAY — COMPOSABLE AUDIO DAG STUDIO <span class="pill">24 PRESETS × 12 INSERTABLE FX</span></h1>
      <small>True insert-between-layer multi-stem DSP graph · Offline Web Audio API · -14 LUFS Python DAG JSON compatible</small>
    </div>
    <div class="transport">
      <button id="playBtn" class="btn play">▶ Play Live</button>
      <label class="kv"><span>BPM <strong id="bpmVal">130</strong></span>
        <input id="bpmSlider" type="range" min="68" max="182" step="1" value="130" style="width:110px">
      </label>
      <label class="kv"><span>Key Root <strong id="keyVal">F2</strong></span>
        <input id="keySlider" type="range" min="34" max="52" step="1" value="41" style="width:82px">
      </label>
      <label class="kv"><span>Master Vol <strong id="volVal">80%</strong></span>
        <input id="volSlider" type="range" min="0" max="100" step="1" value="80" style="width:82px">
      </label>
      <button id="jsonBtn" class="btn cyan">Export / Import JSON</button>
    </div>
  </header>

  <section class="control-strip">
    <div class="panel">
      <h2>1. 24-Genre Preset Selector <span id="presetBadge" style="color:var(--amber)">24 Loaded</span></h2>
      <div class="row" style="margin-bottom:8px">
        <select id="presetSelect" style="flex:1;min-width:240px"></select>
        <button id="prevPresetBtn" class="btn tiny">◀ Prev</button>
        <button id="nextPresetBtn" class="btn tiny">Next ▶</button>
      </div>
      <div id="presetDesc" style="font-size:12px;color:var(--muted)"></div>
    </div>

    <div class="panel">
      <h2>2. Seeded Genetic Mutation &amp; Crossover</h2>
      <div class="row" style="margin-bottom:8px">
        <label style="font-size:11px;color:var(--muted)">Seed
          <input id="seedInput" type="number" value="20261227" style="width:94px;margin-left:4px">
        </label>
        <button id="mutateBtn" class="btn violet">🧬 Mutate Preset</button>
        <button id="randSeedBtn" class="btn tiny" title="New random seed">🎲</button>
      </div>
      <div class="row">
        <select id="crossBSelect" style="flex:1;min-width:170px"></select>
        <button id="crossoverBtn" class="btn amber">⚡ Crossover A × B</button>
      </div>
    </div>

    <div class="panel">
      <h2>3. Live Master Oscilloscope &amp; Spectrum <span id="stepLed" style="color:var(--green)">READY</span></h2>
      <canvas id="scopeCanvas" width="460" height="96"></canvas>
    </div>
  </section>

  <section id="dagGrid" class="dag-grid"></section>

  <section class="panel">
    <h2>DAG Topology &amp; Mutation Event Log <span id="nodeCountBadge" style="color:var(--muted)">0 FX Nodes</span></h2>
    <div id="eventLog" class="log-box"></div>
  </section>
</div>

<div id="jsonModal" class="modal-bg">
  <div class="modal">
    <div class="row" style="justify-content:space-between">
      <strong style="font-size:14px">Composable Audio DAG Recipe JSON (100% compatible with composable_audio_dag.py)</strong>
      <button id="closeJsonBtn" class="btn tiny">Close ✕</button>
    </div>
    <textarea id="jsonArea" spellcheck="false"></textarea>
    <div class="row">
      <button id="copyJsonBtn" class="btn cyan">Copy JSON</button>
      <button id="downloadJsonBtn" class="btn amber">Download .json</button>
      <button id="applyJsonBtn" class="btn violet">Import &amp; Apply JSON</button>
      <span id="jsonStatus" style="font-size:12px;color:var(--green)"></span>
    </div>
  </div>
</div>

<script>
(() => {{
  const PRESETS_24 = {presets_json};
  const FX_META = {fx_meta_json};
  const FX_KEYS = Object.keys(FX_META);
  const STEM_META = {{
    "808_sub":     {{ title: "808 Sub / Bass",   color: "#ff2e63" }},
    "melody_lead": {{ title: "Melody / Cowbell", color: "#22e6d6" }},
    "drums":       {{ title: "Drums / Kit",      color: "#ffb830" }},
    "atmos_vocal": {{ title: "Atmos / Vocal",    color: "#9d6bff" }},
    "master":      {{ title: "MASTER BUS",       color: "#38e59b" }},
  }};
  const NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];
  const midiName = m => NOTE_NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
  const midiHz = m => 440 * Math.pow(2, (m - 69) / 12);
  const deepClone = obj => JSON.parse(JSON.stringify(obj));

  // Deterministic PRNG (Mulberry32) for seeded mutation & crossover
  function mulberry32(seed) {{
    let a = (seed >>> 0) || 1;
    return () => {{
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }};
  }}

  let currentRecipe = deepClone(PRESETS_24.brazilian_phonk);
  let audioCtx = null;
  let masterAnalyser = null;
  let masterOutGain = null;
  let busRuntime = {{}};
  let isPlaying = false;
  let stepIndex = 0;
  let timerId = null;
  let meterLevels = {{ "808_sub": 0, "melody_lead": 0, "drums": 0, "atmos_vocal": 0, "master": 0 }};

  const presetKeys = Object.keys(PRESETS_24);
  const $ = id => document.getElementById(id);

  function logEvent(msg) {{
    const el = $("eventLog");
    const ts = new Date().toTimeString().slice(0, 8);
    el.textContent = `[${{ts}}] ${{msg}}\\n` + el.textContent.slice(0, 2000);
  }}

  function initSelectors() {{
    const pSel = $("presetSelect");
    const bSel = $("crossBSelect");
    pSel.innerHTML = ""; bSel.innerHTML = "";
    presetKeys.forEach((k, idx) => {{
      const p = PRESETS_24[k];
      const lbl = `${{String(idx + 1).padStart(2, "0")}}. ${{p.title}} (${{p.bpm}} BPM)`;
      pSel.add(new Option(lbl, k));
      bSel.add(new Option(lbl, k));
    }});
    pSel.value = currentRecipe.id;
    bSel.value = "synthwave_outrun";
  }}

  // -------------------------------------------------------------------------
  // Real-Time Web Audio API Insertable FX Graph Builder
  // -------------------------------------------------------------------------
  function makeWaveShaperCurve(fn) {{
    const n = 1024;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {{
      const x = (i * 2) / (n - 1) - 1;
      curve[i] = Math.max(-1, Math.min(1, fn(x)));
    }}
    return curve;
  }}

  function makeReverbIR(ctx, decayS, lpfHz) {{
    const sr = ctx.sampleRate;
    const len = Math.max(512, Math.floor(sr * Math.min(3.5, decayS)));
    const buf = ctx.createBuffer(2, len, sr);
    for (let ch = 0; ch < 2; ch++) {{
      const d = buf.getChannelData(ch);
      let lp = 0;
      const a = Math.min(0.95, Math.max(0.05, lpfHz / (sr * 0.5)));
      for (let i = 0; i < len; i++) {{
        const env = Math.exp((-4.6 * i) / len);
        const w = (Math.random() * 2 - 1) * env;
        lp = lp + a * (w - lp);
        d[i] = lp * 0.5;
      }}
    }}
    return buf;
  }}

  function buildWebAudioFXNode(ctx, nodeSpec, busObj) {{
    const input = ctx.createGain();
    const output = ctx.createGain();
    const disposables = [];
    if (!nodeSpec.enabled) {{
      input.connect(output);
      return {{ input, output, disposables }};
    }}
    const t = nodeSpec.type;
    const p = nodeSpec.params || {{}};

    if (t === "tape_saturation") {{
      const drive = Number(p.drive ?? 2.0);
      const asym = Number(p.asymmetry ?? 0.12);
      const mix = Number(p.mix ?? 0.75);
      const ws = ctx.createWaveShaper();
      ws.curve = makeWaveShaperCurve(x => (Math.tanh((x + asym * 0.2) * drive) - Math.tanh(asym * 0.2 * drive)) / (Math.tanh(drive) + 1e-5));
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Number(p.tone_hz ?? 12000);
      const dry = ctx.createGain(); dry.gain.value = 1 - mix;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(ws); ws.connect(lp); lp.connect(wet); wet.connect(output);
    }} else if (t === "bitcrush_12bit") {{
      const bits = Number(p.bits ?? 11);
      const mix = Number(p.mix ?? 0.7);
      const steps = Math.max(4, Math.pow(2, Math.min(12, bits) - 1));
      const ws = ctx.createWaveShaper();
      ws.curve = makeWaveShaperCurve(x => Math.round(x * steps) / steps);
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Math.max(1800, 14000 / Number(p.downsample ?? 2));
      const dry = ctx.createGain(); dry.gain.value = 1 - mix;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(ws); ws.connect(lp); lp.connect(wet); wet.connect(output);
    }} else if (t === "wow_flutter_vhs") {{
      const mix = Number(p.mix ?? 0.8);
      const delay = ctx.createDelay(0.08);
      delay.delayTime.value = 0.012;
      const lfo1 = ctx.createOscillator(); lfo1.frequency.value = Number(p.wow_hz ?? 0.55);
      const g1 = ctx.createGain(); g1.gain.value = Number(p.wow_depth_ms ?? 3.0) * 0.0007;
      const lfo2 = ctx.createOscillator(); lfo2.frequency.value = Number(p.flutter_hz ?? 6.5);
      const g2 = ctx.createGain(); g2.gain.value = Number(p.flutter_depth_ms ?? 0.6) * 0.0005;
      lfo1.connect(g1); g1.connect(delay.delayTime);
      lfo2.connect(g2); g2.connect(delay.delayTime);
      lfo1.start(); lfo2.start();
      disposables.push(lfo1, lfo2);
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 9500;
      const dry = ctx.createGain(); dry.gain.value = 1 - mix;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(delay); delay.connect(lp); lp.connect(wet); wet.connect(output);
    }} else if (t === "half_time_warp") {{
      const mix = Number(p.mix ?? 0.48);
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Number(p.lpf_hz ?? 3200);
      const d = ctx.createDelay(1.0); d.delayTime.value = Math.min(0.65, (60 / currentRecipe.bpm) * 0.5);
      const ls = ctx.createBiquadFilter(); ls.type = "lowshelf"; ls.frequency.value = 260; ls.gain.value = 5.5;
      const dry = ctx.createGain(); dry.gain.value = 1 - mix * 0.65;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(d); d.connect(lp); lp.connect(ls); ls.connect(wet); wet.connect(output);
    }} else if (t === "cavern_reverb") {{
      const mix = Number(p.mix ?? 0.30);
      const conv = ctx.createConvolver();
      conv.buffer = makeReverbIR(ctx, Number(p.decay_s ?? 1.8), Number(p.lpf_hz ?? 4800));
      const dry = ctx.createGain(); dry.gain.value = 1 - mix * 0.35;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(conv); conv.connect(wet); wet.connect(output);
    }} else if (t === "chorus_drift") {{
      const mix = Number(p.mix ?? 0.42);
      const d = ctx.createDelay(0.06); d.delayTime.value = Number(p.base_ms ?? 12) * 0.001;
      const lfo = ctx.createOscillator(); lfo.frequency.value = Number(p.rate_hz ?? 0.65);
      const lg = ctx.createGain(); lg.gain.value = Number(p.depth_ms ?? 6) * 0.0005;
      lfo.connect(lg); lg.connect(d.delayTime); lfo.start();
      disposables.push(lfo);
      const dry = ctx.createGain(); dry.gain.value = 1 - mix * 0.4;
      const wet = ctx.createGain(); wet.gain.value = mix;
      input.connect(dry); dry.connect(output);
      input.connect(d); d.connect(wet); wet.connect(output);
    }} else if (t === "formant_chop_gate") {{
      const mix = Number(p.mix ?? 0.58);
      const depth = Number(p.depth ?? 0.6);
      const vowels = [730, 540, 340, 1280];
      const bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = vowels[Math.abs(Math.round(p.vowel ?? 0)) % 4]; bp.Q.value = 2.6;
      const gate = ctx.createGain(); gate.gain.value = 1 - depth * 0.5;
      const lfo = ctx.createOscillator(); lfo.type = "square";
      lfo.frequency.value = (Number(p.rate_div ?? 4) * currentRecipe.bpm) / 240;
      const lg = ctx.createGain(); lg.gain.value = depth * 0.45;
      lfo.connect(lg); lg.connect(gate.gain); lfo.start();
      disposables.push(lfo);
      const dry = ctx.createGain(); dry.gain.value = 1 - mix;
      const wet = ctx.createGain(); wet.gain.value = mix * 1.4;
      input.connect(dry); dry.connect(output);
      input.connect(bp); bp.connect(gate); gate.connect(wet); wet.connect(output);
    }} else if (t === "sub_harmonic_exciter") {{
      const ls = ctx.createBiquadFilter(); ls.type = "lowshelf"; ls.frequency.value = Number(p.sub_hz ?? 95); ls.gain.value = Number(p.sub_mix ?? 0.32) * 14;
      const hs = ctx.createBiquadFilter(); hs.type = "highshelf"; hs.frequency.value = 3400; hs.gain.value = Number(p.air_mix ?? 0.18) * 12;
      input.connect(ls); ls.connect(hs); hs.connect(output);
    }} else if (t === "sidechain_duck") {{
      const scGain = ctx.createGain();
      scGain.gain.value = 1.0;
      busObj.sidechainNodes.push({{ gain: scGain, depth: Number(p.depth ?? 0.55), releaseMs: Number(p.release_ms ?? 140) }});
      input.connect(scGain); scGain.connect(output);
    }} else if (t === "rain_vinyl_foley") {{
      input.connect(output);
      const rainLvl = Number(p.rain_level ?? 0.14);
      const vinLvl = Number(p.vinyl_level ?? 0.08);
      if (rainLvl + vinLvl > 0.005) {{
        const len = ctx.sampleRate * 2;
        const nBuf = ctx.createBuffer(2, len, ctx.sampleRate);
        for (let ch = 0; ch < 2; ch++) {{
          const d = nBuf.getChannelData(ch);
          for (let i = 0; i < len; i++) {{
            const pop = Math.random() < 0.00035 ? (Math.random() * 2 - 1) * vinLvl * 2.2 : 0;
            d[i] = (Math.random() * 2 - 1) * (rainLvl * 0.12 + vinLvl * 0.05) + pop;
          }}
        }}
        const src = ctx.createBufferSource(); src.buffer = nBuf; src.loop = true;
        const bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 2400; bp.Q.value = 0.5;
        src.connect(bp); bp.connect(output); src.start();
        disposables.push(src);
      }}
    }} else if (t === "eq_tilt_dark") {{
      const tilt = Number(p.tilt_db ?? -3.5);
      const piv = Number(p.pivot_hz ?? 900);
      const ls = ctx.createBiquadFilter(); ls.type = "lowshelf"; ls.frequency.value = piv * 0.6; ls.gain.value = -tilt * 0.65;
      const hs = ctx.createBiquadFilter(); hs.type = "highshelf"; hs.frequency.value = piv * 1.8; hs.gain.value = tilt * 0.85;
      const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Number(p.lpf_hz ?? 14000);
      input.connect(ls); ls.connect(hs); hs.connect(lp); lp.connect(output);
    }} else if (t === "haas_stereo_wide") {{
      const splitter = ctx.createChannelSplitter(2);
      const merger = ctx.createChannelMerger(2);
      const dR = ctx.createDelay(0.05);
      dR.delayTime.value = Number(p.delay_ms ?? 8.5) * 0.0008;
      input.connect(splitter);
      splitter.connect(merger, 0, 0);
      splitter.connect(dR, 1);
      dR.connect(merger, 0, 1);
      merger.connect(output);
    }} else {{
      input.connect(output);
    }}
    return {{ input, output, disposables }};
  }}

  function teardownGraph() {{
    Object.values(busRuntime).forEach(b => {{
      (b.disposables || []).forEach(n => {{ try {{ n.stop(); }} catch (_) {{}} }});
      try {{ b.input.disconnect(); b.gain.disconnect(); }} catch (_) {{}}
    }});
    busRuntime = {{}};
  }}

  function rebuildAudioGraph() {{
    if (!audioCtx) return;
    teardownGraph();
    const anySolo = ["808_sub","melody_lead","drums","atmos_vocal"].some(s => currentRecipe.stems[s].solo);

    // Build Master chain first
    const masterObj = {{ input: audioCtx.createGain(), gain: audioCtx.createGain(), sidechainNodes: [], disposables: [] }};
    let prev = masterObj.input;
    (currentRecipe.master.fx_chain || []).forEach(spec => {{
      const fx = buildWebAudioFXNode(audioCtx, spec, masterObj);
      prev.connect(fx.input);
      prev = fx.output;
      masterObj.disposables.push(...fx.disposables);
    }});
    const comp = audioCtx.createDynamicsCompressor();
    comp.threshold.value = -10; comp.ratio.value = 6; comp.attack.value = 0.004; comp.release.value = 0.12;
    prev.connect(masterObj.gain);
    masterObj.gain.gain.value = (Number($("volSlider").value) / 100) * 0.85;
    masterObj.gain.connect(comp);
    comp.connect(masterAnalyser);
    masterAnalyser.connect(masterOutGain);
    busRuntime.master = masterObj;

    // Build each of the 4 stem chains into masterObj.input
    ["808_sub","melody_lead","drums","atmos_vocal"].forEach(s => {{
      const st = currentRecipe.stems[s];
      const obj = {{ input: audioCtx.createGain(), gain: audioCtx.createGain(), sidechainNodes: [], disposables: [] }};
      let cur = obj.input;
      (st.fx_chain || []).forEach(spec => {{
        const fx = buildWebAudioFXNode(audioCtx, spec, obj);
        cur.connect(fx.input);
        cur = fx.output;
        obj.disposables.push(...fx.disposables);
      }});
      const active = !st.muted && (!anySolo || st.solo);
      obj.gain.gain.value = active ? Number(st.gain ?? 0.9) * 0.55 : 0.0;
      cur.connect(obj.gain);
      obj.gain.connect(masterObj.input);
      busRuntime[s] = obj;
    }});
  }}

  function triggerSidechains(when) {{
    Object.values(busRuntime).forEach(b => {{
      (b.sidechainNodes || []).forEach(sc => {{
        const g = sc.gain.gain;
        g.cancelScheduledValues(when);
        g.setValueAtTime(1.0, when);
        g.linearRampToValueAtTime(Math.max(0.08, 1.0 - sc.depth), when + 0.006);
        g.exponentialRampToValueAtTime(1.0, when + Math.max(0.05, sc.releaseMs / 1000));
      }});
    }});
  }}

  // -------------------------------------------------------------------------
  // Real-Time Procedural Multi-Genre Step Sequencer
  // -------------------------------------------------------------------------
  function triggerStep(step, now) {{
    if (!audioCtx || !busRuntime.master) return;
    const stepDur = (60 / currentRecipe.bpm) / 4;
    const root = Number(currentRecipe.key_root_midi || 41);
    const scale = currentRecipe.scale_intervals || [0, 2, 3, 5, 7, 8, 10];
    const bar = Math.floor(step / 16);
    const s16 = step % 16;

    // 1) DRUMS
    const kit = currentRecipe.stems.drums.synth?.kit || "memphis_trap";
    const kickMap = {{
      brazilian_phonk_kit: [0,3,6,8,11,14],
      synthwave_linn: [0,4,8,12],
      industrial_stomp: [0,4,8,12,14],
      liquid_dnb: [0,10],
      liquid_halftime: [0,10],
      ambient_minimal: [0,10],
      drill_kit: [0,9,14],
      dusty_boombap: [0,7,10],
    }}[kit] || [0,6,10,14];
    const snareMap = (kit === "liquid_halftime" || kit === "ambient_minimal") ? [8] : (kit === "drill_kit" ? [6,12] : [4,12]);

    if (kickMap.includes(s16)) {{
      const osc = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      osc.frequency.setValueAtTime(165, now);
      osc.frequency.exponentialRampToValueAtTime(44, now + 0.085);
      g.gain.setValueAtTime(0.95, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
      osc.connect(g); g.connect(busRuntime.drums.input);
      osc.start(now); osc.stop(now + 0.25);
      triggerSidechains(now);
      meterLevels.drums = 1.0;
    }}
    if (snareMap.includes(s16)) {{
      const nLen = Math.floor(audioCtx.sampleRate * 0.16);
      const nb = audioCtx.createBuffer(1, nLen, audioCtx.sampleRate);
      const d = nb.getChannelData(0);
      for (let i = 0; i < nLen; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (nLen * 0.28));
      const src = audioCtx.createBufferSource(); src.buffer = nb;
      const bp = audioCtx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = kit === "brazilian_phonk_kit" ? 1750 : 2100;
      const g = audioCtx.createGain(); g.gain.setValueAtTime(0.72, now);
      src.connect(bp); bp.connect(g); g.connect(busRuntime.drums.input);
      src.start(now);
      meterLevels.drums = Math.max(meterLevels.drums, 0.82);
    }}
    if (Math.random() < Number(currentRecipe.stems.drums.synth?.hat_density ?? 0.78)) {{
      const hLen = Math.floor(audioCtx.sampleRate * 0.04);
      const hb = audioCtx.createBuffer(1, hLen, audioCtx.sampleRate);
      const d = hb.getChannelData(0);
      for (let i = 0; i < hLen; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (hLen * 0.25));
      const src = audioCtx.createBufferSource(); src.buffer = hb;
      const hp = audioCtx.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 6500;
      const g = audioCtx.createGain(); g.gain.value = (s16 % 2 === 0 ? 0.24 : 0.14);
      src.connect(hp); hp.connect(g); g.connect(busRuntime.drums.input);
      src.start(now);
    }}

    // 2) 808 SUB / BASS
    const bStyle = currentRecipe.stems["808_sub"].synth?.style || "distorted_808";
    const bPat = currentRecipe.stems["808_sub"].synth?.pattern_style || "drift_glide";
    const fireBass = (bPat === "synthwave_16th" || bPat === "arcade_bounce") ? true : (bPat === "mandelao" ? [0,3,6,8,11,14].includes(s16) : [0,6,10,14].includes(s16));
    if (fireBass) {{
      const deg = scale[(s16 + bar) % Math.min(4, scale.length)] || 0;
      const osc = audioCtx.createOscillator();
      osc.type = (bStyle.includes("reese") || bStyle.includes("synthwave") || bStyle.includes("acid")) ? "sawtooth" : "sine";
      const f = midiHz(root + (s16 === 14 ? 1 : (s16 === 10 ? deg : 0)));
      osc.frequency.setValueAtTime(f * 1.45, now);
      osc.frequency.exponentialRampToValueAtTime(f, now + 0.035);
      const lp = audioCtx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = bStyle.includes("acid") ? 920 : 380;
      lp.Q.value = bStyle.includes("acid") ? 6.0 : 1.0;
      const g = audioCtx.createGain();
      const dur = bPat === "synthwave_16th" ? stepDur * 0.9 : stepDur * 3.2;
      g.gain.setValueAtTime(0.75, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + dur);
      osc.connect(lp); lp.connect(g); g.connect(busRuntime["808_sub"].input);
      osc.start(now); osc.stop(now + dur + 0.02);
      meterLevels["808_sub"] = 0.95;
    }}

    // 3) MELODY LEAD (Cowbell / Supersaw / Rhodes / Strings / Bell)
    const mInst = currentRecipe.stems.melody_lead.synth?.instrument || "tr808_cowbell";
    const melSteps = [0, 3, 6, 8, 10, 14];
    if (melSteps.includes(s16)) {{
      const degIdx = (melSteps.indexOf(s16) + bar * 2) % scale.length;
      const midi = root + 24 + scale[degIdx];
      const f = midiHz(midi);
      const dur = mInst.includes("cowbell") ? stepDur * 1.8 : stepDur * 3.2;
      const g = audioCtx.createGain();
      g.gain.setValueAtTime(0.001, now);
      g.gain.linearRampToValueAtTime(0.45, now + (mInst.includes("orchestral") ? 0.06 : 0.006));
      g.gain.exponentialRampToValueAtTime(0.001, now + dur);
      if (mInst.includes("cowbell")) {{
        const o1 = audioCtx.createOscillator(); o1.type = "square"; o1.frequency.value = f;
        const o2 = audioCtx.createOscillator(); o2.type = "square"; o2.frequency.value = f * 1.4815;
        const bp = audioCtx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = f * 1.4; bp.Q.value = 2.6;
        o1.connect(bp); o2.connect(bp); bp.connect(g); g.connect(busRuntime.melody_lead.input);
        o1.start(now); o2.start(now); o1.stop(now + dur + 0.02); o2.stop(now + dur + 0.02);
      }} else {{
        const o1 = audioCtx.createOscillator();
        o1.type = mInst.includes("supersaw") || mInst.includes("orchestral") || mInst.includes("acid") ? "sawtooth" : (mInst.includes("arcade") ? "square" : "triangle");
        o1.frequency.value = f;
        const o2 = audioCtx.createOscillator(); o2.type = o1.type; o2.frequency.value = f * 1.006;
        const lp = audioCtx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 3800;
        o1.connect(lp); o2.connect(lp); lp.connect(g); g.connect(busRuntime.melody_lead.input);
        o1.start(now); o2.start(now); o1.stop(now + dur + 0.03); o2.stop(now + dur + 0.03);
      }}
      meterLevels.melody_lead = 0.88;
    }}

    // 4) ATMOS / VOCAL PAD (every bar downbeat)
    if (s16 === 0) {{
      const chords = currentRecipe.stems.atmos_vocal.synth?.chord_progression || [[0,3,7],[1,5,8]];
      const chord = chords[bar % chords.length];
      const dur = stepDur * 16;
      chord.slice(0, 3).forEach(semi => {{
        const osc = audioCtx.createOscillator(); osc.type = "sawtooth";
        osc.frequency.value = midiHz(root + 12 + semi);
        const lp = audioCtx.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = Number(currentRecipe.stems.atmos_vocal.synth?.pad_lpf_hz ?? 1900);
        const g = audioCtx.createGain();
        g.gain.setValueAtTime(0.001, now);
        g.gain.linearRampToValueAtTime(0.16, now + dur * 0.25);
        g.gain.linearRampToValueAtTime(0.001, now + dur);
        osc.connect(lp); lp.connect(g); g.connect(busRuntime.atmos_vocal.input);
        osc.start(now); osc.stop(now + dur + 0.04);
      }});
      meterLevels.atmos_vocal = 0.72;
    }}
    $("stepLed").textContent = `BAR ${{bar + 1}} · STEP ${{String(s16 + 1).padStart(2, "0")}}`;
  }}

  function startAudio() {{
    if (!audioCtx) {{
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      masterAnalyser = audioCtx.createAnalyser();
      masterAnalyser.fftSize = 256;
      masterOutGain = audioCtx.createGain();
      masterOutGain.gain.value = 0.9;
      masterOutGain.connect(audioCtx.destination);
    }}
    if (audioCtx.state === "suspended") audioCtx.resume();
    rebuildAudioGraph();
    isPlaying = true;
    stepIndex = 0;
    $("playBtn").textContent = "■ Stop Live";
    $("playBtn").classList.add("playing");
    scheduleLoop();
    logEvent(`Started live Web Audio playback: ${{currentRecipe.title}} @ ${{currentRecipe.bpm}} BPM`);
  }}

  function scheduleLoop() {{
    if (!isPlaying) return;
    triggerStep(stepIndex++, audioCtx.currentTime + 0.02);
    const stepMs = ((60 / currentRecipe.bpm) / 4) * 1000;
    timerId = setTimeout(scheduleLoop, stepMs);
  }}

  function stopAudio() {{
    isPlaying = false;
    if (timerId) {{ clearTimeout(timerId); timerId = null; }}
    teardownGraph();
    $("playBtn").textContent = "▶ Play Live";
    $("playBtn").classList.remove("playing");
    $("stepLed").textContent = "STOPPED";
    logEvent("Stopped live Web Audio playback.");
  }}

  // -------------------------------------------------------------------------
  // Visual Insert-Between-Layer DAG Rack Renderer
  // -------------------------------------------------------------------------
  function getBusObj(busName) {{
    return busName === "master" ? currentRecipe.master : currentRecipe.stems[busName];
  }}

  function makeInsertSlot(busName, index) {{
    const slot = document.createElement("div");
    slot.className = "insert-slot";
    const sel = document.createElement("select");
    FX_KEYS.forEach(k => sel.add(new Option(`+ ${{FX_META[k].label}}`, k)));
    const btn = document.createElement("button");
    btn.className = "btn tiny cyan";
    btn.textContent = "Insert";
    btn.onclick = () => {{
      const fxType = sel.value;
      const chain = getBusObj(busName).fx_chain;
      chain.splice(index, 0, {{ type: fxType, enabled: true, params: deepClone(FX_META[fxType].defaults) }});
      logEvent(`Inserted FX [${{fxType}}] into ${{busName}} at slot #${{index}}`);
      renderDAG();
      if (isPlaying) rebuildAudioGraph();
    }};
    slot.append(sel, btn);
    return slot;
  }}

  function renderDAG() {{
    $("bpmSlider").value = Math.round(currentRecipe.bpm);
    $("bpmVal").textContent = Number(currentRecipe.bpm).toFixed(1);
    $("keySlider").value = currentRecipe.key_root_midi;
    $("keyVal").textContent = midiName(currentRecipe.key_root_midi);
    $("presetDesc").textContent = `${{currentRecipe.title}} · Genre: ${{currentRecipe.genre}} · Mood: ${{currentRecipe.mood}} · Target: -14.0 LUFS / <= -1.0 dBTP`;

    const grid = $("dagGrid");
    grid.innerHTML = "";
    let totalFx = 0;

    ["808_sub", "melody_lead", "drums", "atmos_vocal", "master"].forEach(busName => {{
      const meta = STEM_META[busName];
      const bus = getBusObj(busName);
      bus.fx_chain = bus.fx_chain || [];
      totalFx += bus.fx_chain.length;

      const lane = document.createElement("div");
      lane.className = "lane" + (busName === "master" ? " master-lane" : "");

      const hdr = document.createElement("div");
      hdr.className = "lane-hdr";
      hdr.innerHTML = `<div class="lane-title"><span class="dot" style="background:${{meta.color}}"></span>${{meta.title}}</div>`;

      const ctl = document.createElement("div");
      ctl.className = "row";
      if (busName !== "master") {{
        const mBtn = document.createElement("button");
        mBtn.className = "btn tiny" + (bus.muted ? " active-m" : "");
        mBtn.textContent = "M";
        mBtn.title = "Mute stem";
        mBtn.onclick = () => {{
          bus.muted = !bus.muted;
          logEvent(`${{bus.muted ? "Muted" : "Unmuted"}} stem ${{busName}}`);
          renderDAG();
          if (isPlaying) rebuildAudioGraph();
        }};
        const sBtn = document.createElement("button");
        sBtn.className = "btn tiny" + (bus.solo ? " active-s" : "");
        sBtn.textContent = "S";
        sBtn.title = "Solo stem";
        sBtn.onclick = () => {{
          bus.solo = !bus.solo;
          logEvent(`${{bus.solo ? "Soloed" : "Unsoloed"}} stem ${{busName}}`);
          renderDAG();
          if (isPlaying) rebuildAudioGraph();
        }};
        ctl.append(mBtn, sBtn);
      }} else {{
        const badge = document.createElement("span");
        badge.className = "pill";
        badge.textContent = "-14 LUFS";
        ctl.append(badge);
      }}
      hdr.append(ctl);
      lane.append(hdr);

      // Synth / Bus info badge
      const badge = document.createElement("div");
      badge.className = "synth-badge";
      if (busName === "master") {{
        badge.textContent = `SUM(4 Stems) → Master FX (${{bus.fx_chain.length}}) → EBU R128`;
      }} else {{
        const sy = bus.synth || {{}};
        badge.textContent = sy.style || sy.instrument || sy.kit || (sy.vocal_formant_chops ? "pad + vocal_formant" : "stereo_pad");
      }}
      lane.append(badge);

      // Gain fader + live meter
      const gRow = document.createElement("div");
      gRow.className = "param-row";
      const gLbl = document.createElement("span"); gLbl.textContent = "Gain";
      const gIn = document.createElement("input");
      gIn.type = "range"; gIn.min = "0"; gIn.max = "1.4"; gIn.step = "0.02"; gIn.value = bus.gain ?? 1.0;
      const gVal = document.createElement("span"); gVal.className = "param-val"; gVal.textContent = Number(bus.gain ?? 1.0).toFixed(2);
      gIn.oninput = () => {{
        bus.gain = Number(gIn.value);
        gVal.textContent = bus.gain.toFixed(2);
        if (isPlaying && busRuntime[busName]) rebuildAudioGraph();
      }};
      gRow.append(gLbl, gIn, gVal);
      lane.append(gRow);

      const mTrack = document.createElement("div");
      mTrack.className = "meter-track";
      const mFill = document.createElement("div");
      mFill.className = "meter-fill"; mFill.id = `meter_${{busName}}`;
      mTrack.append(mFill);
      lane.append(mTrack);

      // Insert slot at head (index 0)
      lane.append(makeInsertSlot(busName, 0));

      // FX Sublayer Cards with Reorder & Insert-Between slots
      bus.fx_chain.forEach((node, idx) => {{
        const fm = FX_META[node.type] || {{ label: node.type, category: "DSP", ranges: {{}} }};
        const card = document.createElement("div");
        card.className = "fx-card" + (node.enabled ? "" : " disabled");

        const top = document.createElement("div");
        top.className = "fx-top";
        top.innerHTML = `<div><div class="fx-name">${{idx + 1}}. ${{fm.label}}</div><div class="fx-cat">${{fm.category}}</div></div>`;

        const acts = document.createElement("div");
        acts.className = "row"; acts.style.gap = "3px";

        const tog = document.createElement("button");
        tog.className = "btn tiny";
        tog.textContent = node.enabled ? "ON" : "OFF";
        tog.onclick = () => {{ node.enabled = !node.enabled; renderDAG(); if (isPlaying) rebuildAudioGraph(); }};

        const up = document.createElement("button");
        up.className = "btn tiny"; up.textContent = "↑"; up.disabled = idx === 0;
        up.onclick = () => {{
          if (idx > 0) {{
            [bus.fx_chain[idx - 1], bus.fx_chain[idx]] = [bus.fx_chain[idx], bus.fx_chain[idx - 1]];
            logEvent(`Reordered ${{busName}}: moved ${{node.type}} ${{"#"+idx}} → #${{idx-1}}`);
            renderDAG(); if (isPlaying) rebuildAudioGraph();
          }}
        }};

        const dn = document.createElement("button");
        dn.className = "btn tiny"; dn.textContent = "↓"; dn.disabled = idx === bus.fx_chain.length - 1;
        dn.onclick = () => {{
          if (idx < bus.fx_chain.length - 1) {{
            [bus.fx_chain[idx + 1], bus.fx_chain[idx]] = [bus.fx_chain[idx], bus.fx_chain[idx + 1]];
            logEvent(`Reordered ${{busName}}: moved ${{node.type}} #${{idx}} → #${{idx+1}}`);
            renderDAG(); if (isPlaying) rebuildAudioGraph();
          }}
        }};

        const del = document.createElement("button");
        del.className = "btn tiny danger"; del.textContent = "×";
        del.onclick = () => {{
          bus.fx_chain.splice(idx, 1);
          logEvent(`Removed FX [${{node.type}}] from ${{busName}}`);
          renderDAG(); if (isPlaying) rebuildAudioGraph();
        }};
        acts.append(tog, up, dn, del);
        top.append(acts);
        card.append(top);

        // Parameter sliders
        Object.entries(fm.ranges || {{}}).slice(0, 3).forEach(([pk, [lo, hi]]) => {{
          const pr = document.createElement("div");
          pr.className = "param-row";
          const curVal = Number(node.params?.[pk] ?? fm.defaults?.[pk] ?? lo);
          const step = Number.isInteger(lo) && Number.isInteger(hi) && (hi - lo) <= 16 ? 1 : (hi - lo) / 100;
          const lbl = document.createElement("span"); lbl.textContent = pk;
          const inp = document.createElement("input");
          inp.type = "range"; inp.min = lo; inp.max = hi; inp.step = step; inp.value = curVal;
          const valEl = document.createElement("span"); valEl.className = "param-val";
          valEl.textContent = hi > 100 ? Math.round(curVal) : curVal.toFixed(2);
          inp.oninput = () => {{
            const v = Number(inp.value);
            node.params[pk] = v;
            valEl.textContent = hi > 100 ? Math.round(v) : v.toFixed(2);
            if (isPlaying) rebuildAudioGraph();
          }};
          pr.append(lbl, inp, valEl);
          card.append(pr);
        }});

        lane.append(card);
        const arrow = document.createElement("div");
        arrow.className = "arrow-flow"; arrow.textContent = "↓";
        lane.append(arrow);
        lane.append(makeInsertSlot(busName, idx + 1));
      }});

      grid.append(lane);
    }});

    $("nodeCountBadge").textContent = `${{totalFx}} Active FX Sublayers across 5 Buses`;
  }}

  // -------------------------------------------------------------------------
  // Seeded Genetic Mutate & Crossover (Matches composable_audio_dag.py!)
  // -------------------------------------------------------------------------
  function mutateCurrent() {{
    const seed = parseInt($("seedInput").value || "20261227", 10);
    const rng = mulberry32(seed);
    const r = deepClone(currentRecipe);
    r.bpm = Math.round(Math.max(68, Math.min(182, r.bpm + (rng() * 24 - 12))) * 10) / 10;
    r.key_root_midi = Math.max(34, Math.min(52, r.key_root_midi + Math.floor(rng() * 7) - 3));
    const changes = [];
    ["808_sub", "melody_lead", "drums", "atmos_vocal", "master"].forEach(bus => {{
      const obj = bus === "master" ? r.master : r.stems[bus];
      obj.fx_chain = obj.fx_chain || [];
      if (rng() < 0.48 && obj.fx_chain.length < 5) {{
        const fxType = FX_KEYS[Math.floor(rng() * FX_KEYS.length)];
        const pos = Math.floor(rng() * (obj.fx_chain.length + 1));
        obj.fx_chain.splice(pos, 0, {{ type: fxType, enabled: true, params: deepClone(FX_META[fxType].defaults) }});
        changes.push(`+${{bus}}[${{pos}}]:${{fxType}}`);
      }} else if (obj.fx_chain.length >= 2 && rng() < 0.5) {{
        const i = Math.floor(rng() * obj.fx_chain.length);
        const j = (i + 1) % obj.fx_chain.length;
        [obj.fx_chain[i], obj.fx_chain[j]] = [obj.fx_chain[j], obj.fx_chain[i]];
        changes.push(`~${{bus}}:swap(${{i}},${{j}})`);
      }}
    }});
    r.id = `${{r.id.split("_mut_")[0]}}_mut_${{String(Math.abs(seed) % 10000).padStart(4, "0")}}`;
    r.title = `${{r.title.split(" (Mutated")[0]}} (Mutated #${{Math.abs(seed) % 1000}})`;
    currentRecipe = r;
    $("seedInput").value = seed + 1;
    logEvent(`🧬 Mutated (seed=${{seed}}) -> ${{r.bpm}} BPM, ${{midiName(r.key_root_midi)}} | ${{changes.join(", ") || "param drift"}}`);
    renderDAG();
    if (isPlaying) rebuildAudioGraph();
  }}

  function crossoverWithB() {{
    const seed = parseInt($("seedInput").value || "20261227", 10);
    const rng = mulberry32(seed);
    const a = deepClone(currentRecipe);
    const b = deepClone(PRESETS_24[$("crossBSelect").value]);
    const alpha = 0.35 + rng() * 0.3;
    const stems = {{}};
    const picks = ["A", "B", rng() < 0.5 ? "A" : "B", rng() < 0.5 ? "B" : "A"];
    ["808_sub", "melody_lead", "drums", "atmos_vocal"].forEach((s, i) => {{
      const src = picks[i] === "A" ? a.stems[s] : b.stems[s];
      const oth = picks[i] === "A" ? b.stems[s] : a.stems[s];
      const st = deepClone(src);
      if (oth.fx_chain && oth.fx_chain.length && st.fx_chain.length < 4) {{
        const pickFx = deepClone(oth.fx_chain[Math.floor(rng() * oth.fx_chain.length)]);
        if (!st.fx_chain.some(x => x.type === pickFx.type)) st.fx_chain.push(pickFx);
      }}
      stems[s] = st;
    }});
    currentRecipe = {{
      id: `xover_${{a.id.slice(0, 10)}}_x_${{b.id.slice(0, 10)}}`,
      title: `Genetic Fusion: ${{a.title.split("—")[0].trim()}} × ${{b.title.split("—")[0].trim()}}`,
      genre: "hybrid_genetic_fusion",
      mood: `${{a.mood}}_x_${{b.mood}}`,
      bpm: Math.round((a.bpm * alpha + b.bpm * (1 - alpha)) * 10) / 10,
      swing: Math.round((a.swing * alpha + b.swing * (1 - alpha)) * 1000) / 1000,
      key_root_midi: rng() < 0.5 ? a.key_root_midi : b.key_root_midi,
      scale_intervals: rng() < 0.5 ? a.scale_intervals : b.scale_intervals,
      stems,
      master: deepClone(a.master),
    }};
    $("seedInput").value = seed + 1;
    logEvent(`⚡ Crossover (seed=${{seed}}): ${{a.id}} × ${{b.id}} -> ${{currentRecipe.bpm}} BPM`);
    renderDAG();
    if (isPlaying) rebuildAudioGraph();
  }}

  // -------------------------------------------------------------------------
  // Real-Time Oscilloscope + Spectrum Visualizer Loop
  // -------------------------------------------------------------------------
  const scopeCanvas = $("scopeCanvas");
  const sCtx = scopeCanvas.getContext("2d");
  function drawScope() {{
    const w = scopeCanvas.width, h = scopeCanvas.height;
    sCtx.fillStyle = "#060910";
    sCtx.fillRect(0, 0, w, h);

    // Subtle grid
    sCtx.strokeStyle = "rgba(120,160,255,0.09)";
    sCtx.beginPath(); sCtx.moveTo(0, h / 2); sCtx.lineTo(w, h / 2); sCtx.stroke();

    if (masterAnalyser && isPlaying) {{
      const freq = new Uint8Array(masterAnalyser.frequencyBinCount);
      const wave = new Uint8Array(masterAnalyser.frequencyBinCount);
      masterAnalyser.getByteFrequencyData(freq);
      masterAnalyser.getByteTimeDomainData(wave);

      // Spectrum bars
      const bars = 48;
      const bw = w / bars;
      for (let i = 0; i < bars; i++) {{
        const v = freq[i] / 255;
        const bh = v * (h - 10);
        sCtx.fillStyle = `hsla(${{175 + i * 3.5}}, 92%, 58%, 0.45)`;
        sCtx.fillRect(i * bw + 1, h - bh, bw - 2, bh);
      }}
      // Waveform line
      sCtx.strokeStyle = "#22e6d6";
      sCtx.lineWidth = 2;
      sCtx.beginPath();
      for (let i = 0; i < wave.length; i++) {{
        const x = (i / (wave.length - 1)) * w;
        const y = (wave[i] / 255) * h;
        if (i === 0) sCtx.moveTo(x, y); else sCtx.lineTo(x, y);
      }}
      sCtx.stroke();
      meterLevels.master = Math.min(1, freq.reduce((a, b) => a + b, 0) / (freq.length * 140));
    }} else {{
      // Idle preview wave
      const t = performance.now() * 0.002;
      sCtx.strokeStyle = "rgba(34, 230, 214, 0.42)";
      sCtx.lineWidth = 1.6;
      sCtx.beginPath();
      for (let x = 0; x < w; x += 3) {{
        const y = h / 2 + Math.sin(x * 0.03 + t) * 14 * Math.sin(x * 0.007 + t * 0.5);
        if (x === 0) sCtx.moveTo(x, y); else sCtx.lineTo(x, y);
      }}
      sCtx.stroke();
    }}

    // Decay stem meters smoothly
    Object.keys(meterLevels).forEach(k => {{
      meterLevels[k] *= 0.90;
      const el = document.getElementById(`meter_${{k}}`);
      if (el) el.style.width = `${{Math.round(meterLevels[k] * 100)}}%`;
    }});
    requestAnimationFrame(drawScope);
  }}

  // -------------------------------------------------------------------------
  // Event Wiring & Global QA API
  // -------------------------------------------------------------------------
  $("playBtn").onclick = () => (isPlaying ? stopAudio() : startAudio());
  $("presetSelect").onchange = e => {{
    currentRecipe = deepClone(PRESETS_24[e.target.value]);
    logEvent(`Loaded preset: ${{currentRecipe.title}} (${{currentRecipe.bpm}} BPM)`);
    renderDAG();
    if (isPlaying) rebuildAudioGraph();
  }};
  $("prevPresetBtn").onclick = () => {{
    const idx = (presetKeys.indexOf($("presetSelect").value) - 1 + presetKeys.length) % presetKeys.length;
    $("presetSelect").value = presetKeys[idx];
    $("presetSelect").dispatchEvent(new Event("change"));
  }};
  $("nextPresetBtn").onclick = () => {{
    const idx = (presetKeys.indexOf($("presetSelect").value) + 1) % presetKeys.length;
    $("presetSelect").value = presetKeys[idx];
    $("presetSelect").dispatchEvent(new Event("change"));
  }};
  $("bpmSlider").oninput = e => {{
    currentRecipe.bpm = Number(e.target.value);
    $("bpmVal").textContent = currentRecipe.bpm.toFixed(1);
  }};
  $("keySlider").oninput = e => {{
    currentRecipe.key_root_midi = Number(e.target.value);
    $("keyVal").textContent = midiName(currentRecipe.key_root_midi);
  }};
  $("volSlider").oninput = e => {{
    $("volVal").textContent = `${{e.target.value}}%`;
    if (busRuntime.master) busRuntime.master.gain.gain.value = (Number(e.target.value) / 100) * 0.85;
  }};
  $("mutateBtn").onclick = mutateCurrent;
  $("randSeedBtn").onclick = () => {{ $("seedInput").value = Math.floor(Math.random() * 900000 + 100000); }};
  $("crossoverBtn").onclick = crossoverWithB;

  // JSON Modal
  $("jsonBtn").onclick = () => {{
    $("jsonArea").value = JSON.stringify(currentRecipe, null, 2);
    $("jsonStatus").textContent = "";
    $("jsonModal").classList.add("open");
  }};
  $("closeJsonBtn").onclick = () => $("jsonModal").classList.remove("open");
  $("copyJsonBtn").onclick = () => {{
    navigator.clipboard?.writeText($("jsonArea").value).catch(() => {{}});
    $("jsonStatus").textContent = "Copied JSON to clipboard!";
  }};
  $("downloadJsonBtn").onclick = () => {{
    const blob = new Blob([$("jsonArea").value], {{ type: "application/json" }});
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${{currentRecipe.id || "dag_recipe"}}.json`;
    a.click();
    $("jsonStatus").textContent = `Downloaded ${{a.download}}`;
  }};
  $("applyJsonBtn").onclick = () => {{
    try {{
      const parsed = JSON.parse($("jsonArea").value);
      if (!parsed.stems || !parsed.master) throw new Error("Missing stems/master keys");
      currentRecipe = parsed;
      renderDAG();
      if (isPlaying) rebuildAudioGraph();
      $("jsonStatus").textContent = "Imported & applied recipe!";
      logEvent(`Imported custom JSON recipe: ${{currentRecipe.title || currentRecipe.id}}`);
    }} catch (err) {{
      $("jsonStatus").textContent = `Invalid JSON: ${{err.message}}`;
    }}
  }};

  // Expose deterministic inspection API for automated QA
  window.composerStudio = {{
    presetCount: () => presetKeys.length,
    fxCount: () => FX_KEYS.length,
    getRecipe: () => deepClone(currentRecipe),
    loadPreset: id => {{ $("presetSelect").value = id; $("presetSelect").dispatchEvent(new Event("change")); }},
    mutate: mutateCurrent,
    crossover: crossoverWithB,
  }};

  initSelectors();
  renderDAG();
  drawScope();
  logEvent(`Ready! Loaded ${{presetKeys.length}} presets × ${{FX_KEYS.length}} pluggable insert-between-layer DSP FX sublayers.`);
}})();
</script>
</body>
</html>
"""
    out = ROOT / "Composer_Studio.html"
    out.write_text(html)
    print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
    return out


if __name__ == "__main__":
    build()

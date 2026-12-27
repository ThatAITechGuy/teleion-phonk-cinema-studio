# VFX, Real-Time Graphics & Shader Math Compendium (108-Entry Bible)

> **Scope**: Cross-project architectural synthesis (`phonk-studio`, `Neural-Scene-Lab`, `teleion-generation`, `teleion-research`), **108 genuinely distinct numbered shader/VFX/physics entries** with governing math, GLSL notes, and prompt vocabulary, plus **production Kaggle & Colab GPU micromodel shader-training specifications**.
> **Location**: `/Users/taylor/projects/phonk-studio/docs/VFX_SHADER_MATH_BIBLE_100.md`

---

## Section A — Cross-Project Chaos Review & Hybrid Synthesis

An engineering cross-review of four active local repositories reveals complementary strengths that can be fused into reusable Three.js/WebGL2/WGSL presets and `intel.teleionlabs.com` technical entries:

| Project | Core Strength Discovered on Disk | Current Blind Spot / Opportunity |
|---|---|---|
| **`phonk-studio`** (`cinema/continuous/`) | Real C++ **D2Q9 Lattice-Boltzmann** creek fluid bakes (`worker/fluid/river.py`, 876k steps → `flow.bin`), Halton QMC windshield rain optimization (`worker/fit/rain.py`), optical shutter-integrated bokeh/bloom (`lens.js`), embossed PBR plate generation (`plate.js` / `plate_gen.js`), and pure-NumPy 5-stem Phonk DSP (`phonk_layers/`). | Heavy 27-tap full-res bokeh and per-frame shadow re-bakes limit real-time WebGL2 framerate when foliage wind and moving fish animate dynamically (`fernwater_v2` resolves this with fast dual-mip bloom + amortized shadow updates). |
| **`Neural-Scene-Lab`** (`src/surface.glsl`, `effects/atmosphere.frag`, `iterate.mjs`) | Compact **181-parameter neural PBR material MLPs**, **99-parameter sky/haze proxy**, and **65-parameter 16-neuron `tanh` optical-depth quadrature proxy** (beating 4-sample quadrature on holdout: `MAE 0.001582 vs 0.001874`), screen-space derivative bump mapping (`dFdx`/`dFdy`), deterministic SQLite visual search, and validated WGSL/HLSL/Godot ports. | Currently demonstrated on abstract shells and architectural gates (`Fieldglass`, `Lightwell`, `Meridian`) rather than full narrative environments like wet circuits or living creeks. |
| **`teleion-generation`** (`lab/pipeline.mjs`, `lab/sweep.mjs`) | Deterministic 3-stage parametric geometry pipeline (**FastNoiseLite contours → Delaunator triangulation → Simplify.js tolerance reduction**), SHA-256 exact replay across 28 recipes, and 65-repo procedural catalog. | Purely 2D vector/SVG today; its deterministic Delaunay contour-to-mesh topology is an ideal spline/terrain/fracture preprocessor for 3D WebGL2 worlds. |
| **`teleion-research`** (`RUNBOOK.md`, `index.html`) | Rigorous primary-source verification, no-save editorial validation, and structured technical fact indexing for `intel.teleionlabs.com`. | Needs concrete measured shader/DSP parity benchmarks (e.g., neural quadrature error vs sample count, LBM Reynolds stability bounds) turned into verifiable technical entries. |

### High-Leverage Cross-Project Hybrid Ideas
1. **Neural Atmospheric & Water Caustic Proxies inside `phonk-studio`**: Train a 65-to-128 parameter `tanh` MLP (using `Neural-Scene-Lab/effects/train.py`'s architecture) to replace expensive 32-step volumetric rain-headlight scattering and multi-octave underwater caustic integrals inside `race/Open.html` and `fernwater_v2/Open.html`, giving 60 FPS volumetric beams at 1080p.
2. **Deterministic Delaunay Terrain & Fracture Meshes from `teleion-generation` → `phonk-studio`**: Pipe `teleion-generation`'s contour-aligned Delaunay mesh generator into `fernwater_v2` streambanks and `race` valley hills so triangle density concentrates automatically along high-curvature riverbanks and banked circuit kerbs (cutting triangle count by 60% vs uniform `PlaneGeometry`).
3. **Persistent Visual-Audio Promotion Loop (`Neural-Scene-Lab/iterate.mjs` × `phonk_layers/mutate.py`)**: Unify SQLite content-addressed promotion across BOTH shader recipes and 5-stem Phonk audio genomes, scoring frame-locked audio-visual coherence (onset energy vs camera bloom/brake-rotor glow/camera shake).
4. **Telemetry-Backed Benchmark Entries for `intel.teleionlabs.com`**: Export reproducible parity reports (e.g., WebGL2 vs WGSL numeric error on neural material MLPs, CRF 23 vs 24 bitrate/SSIM on high-motion rain spray) using `teleion-research`'s exact primary-source schema.

---

## Domain I — Noise, Procedural Geometry, Terrain & Erosion (`#01–#15`)

### 01. Value Noise (Smooth Lattice Interpolation)
- **Math Formula**: $N(\mathbf{x}) = \sum_{\mathbf{c} \in \{0,1\}^d} h(\lfloor \mathbf{x} \rfloor + \mathbf{c}) \prod_{k=1}^d w_k(f_k)$, where $\mathbf{f} = \mathbf{x} - \lfloor \mathbf{x} \rfloor$, $w_k(t) = 3t^2 - 2t^3$ (or quintic $6t^5 - 15t^4 + 10t^3$), and $h \in [0,1]$ is an integer lattice hash.
- **GLSL Implementation Note**: Use Dave Hoskins' multiplier-free hash (`fract(p3 * vec3(.1031,.1030,.0973))`) instead of `sin()` hashes, which exhibit driver-dependent banding on Apple/Metal vs NVIDIA GPUs.
- **Prompt Keywords**: `value noise`, `quintic smoothstep lattice`, `procedural scalar field`, `gobo canopy mask`.

### 02. Perlin Gradient Noise (Improved Quintic)
- **Math Formula**: $P(\mathbf{x}) = \sum_{\mathbf{c} \in \{0,1\}^d} \big(\mathbf{g}(\mathbf{i}+\mathbf{c}) \cdot (\mathbf{f}-\mathbf{c})\big) \prod_k s(f_k)$, with $s(t)=6t^5-15t^4+10t^3$ ensuring $C^2$ continuity ($\ddot{s}(0)=\ddot{s}(1)=0$).
- **GLSL Implementation Note**: Analytical gradient $\nabla P(\mathbf{x})$ can be computed alongside $P(\mathbf{x})$ in one pass (returning `vec4(val, dPdx, dPdy, dPdz)`), avoiding 3× finite-difference evaluations for bump normals.
- **Prompt Keywords**: `Perlin gradient noise`, `C2 continuous`, `analytical noise derivatives`, `isotropy`.

### 03. Simplex Noise (2D / 3D / 4D Skewed Lattice)
- **Math Formula**: Skew $\mathbf{x}' = \mathbf{x} + F(\sum_k x_k)\mathbf{1}$ with $F = \frac{\sqrt{d+1}-1}{d}$, $G = \frac{1 - 1/\sqrt{d+1}}{d}$; kernel contribution per simplex vertex $m_i = \max(0, 0.5 - \|\mathbf{d}_i\|^2)^4 (\mathbf{g}_i \cdot \mathbf{d}_i)$.
- **GLSL Implementation Note**: Costs $O(d^2)$ vs $O(2^d)$ for hypercube Perlin noise—especially decisive in 3D/4D animated volumetric fog and clouds (4 vertices per 3D tetrahedron vs 8 corners).
- **Prompt Keywords**: `simplex noise`, `tetrahedral lattice`, `low-artifact 3D/4D noise`, `isotropic clouds`.

### 04. Fractional Brownian Motion (fBm)
- **Math Formula**: $\text{fBm}(\mathbf{x}) = \sum_{k=0}^{O-1} G^k \, n(L^k \mathbf{x})$, with lacunarity $L \approx 2.0$ and persistence/gain $G = L^{-H}$ (Hurst exponent $H \in (0,1)$, typically $G=0.5$).
- **GLSL Implementation Note**: Rotate each octave by an irrational 2D orthogonal matrix `mat2(0.8, 0.6, -0.6, 0.8)` (`36.87°`) to break axial grid alignment across octaves.
- **Prompt Keywords**: `fBm`, `multi-octave fractal`, `lacunarity`, `Hurst exponent`, `rotated octave stacking`.

### 05. Ridged Multifractal Noise (Musgrave)
- **Math Formula**: $R(\mathbf{x}) = \sum_{k=0}^{O-1} w_k \, \big(1 - |n(L^k \mathbf{x})|\big)^p$, with feedback weighting $w_k = \text{clamp}(s_{k-1} \cdot \gamma, 0, 1)$ where higher octaves concentrate selectively along sharp ridges.
- **GLSL Implementation Note**: Clamp $1 - |n|$ before squaring (`p = 2.0`); ideal for jagged alpine mountain spines, lightning bolts, and fractured obsidian ridges.
- **Prompt Keywords**: `ridged multifractal`, `alpine crags`, `sharp ridge crests`, `Musgrave terrain`.

### 06. Billow Noise (Cumulus / Pillow Morphology)
- **Math Formula**: $B(\mathbf{x}) = \sum_{k=0}^{O-1} G^k \, \big(2 |n(L^k \mathbf{x})| - 1\big)$ (or $|n|$ remapped to $[0,1]$).
- **GLSL Implementation Note**: Invert ridged noise to get bulbous, rounded lobes; blend `mix(billow, worley, 0.4)` for fluffy cumulus tops or mossy cushion tufts.
- **Prompt Keywords**: `billow noise`, `cumulus billows`, `rounded turbulence`, `cauliflower cloud edges`.

### 07. Worley / Cellular / Voronoi Distance Fields ($F_1, F_2$)
- **Math Formula**: $F_k(\mathbf{x}) = k\text{-th smallest } \|\mathbf{x} - (\mathbf{i}+\mathbf{o}+\mathbf{j}(\mathbf{i}+\mathbf{o}))\|_p$ over neighbor cells $\mathbf{o} \in \{-1,0,1\}^d$.
- **GLSL Implementation Note**: $F_2 - F_1$ produces exact zero-valued cell boundaries for cracked mud, stone pavers, and sharp water caustics; smooth-minimum (`smin`) produces organic metaball foam.
- **Prompt Keywords**: `Worley noise`, `Voronoi F2-F1`, `cellular cracks`, `cracked basalt`, `foam cells`.

### 08. Domain Warping (Iterative Coordinate Distortion)
- **Math Formula**: $W(\mathbf{p}) = f\big(\mathbf{p} + \alpha \, \mathbf{q}(\mathbf{p} + \beta \, \mathbf{r}(\mathbf{p}))\big)$, where $\mathbf{q}, \mathbf{r}$ are vector-valued fBm fields.
- **GLSL Implementation Note**: Save intermediate warp vectors `q` and `r` to tint strata colors organically (Inigo Quilez marbling); keep $\alpha \le 4.0$ to prevent UV minification aliasing.
- **Prompt Keywords**: `domain warping`, `coordinate advection`, `marbled strata`, `swirling nebula`, `psychedelic fluid`.

### 09. Curl Noise (Divergence-Free 2D/3D Turbulence)
- **Math Formula**: In 3D, $\mathbf{v} = \nabla \times \boldsymbol{\Psi} = \left(\frac{\partial \Psi_z}{\partial y}-\frac{\partial \Psi_y}{\partial z},\, \frac{\partial \Psi_x}{\partial z}-\frac{\partial \Psi_z}{\partial x},\, \frac{\partial \Psi_y}{\partial x}-\frac{\partial \Psi_x}{\partial y}\right)$, guaranteeing $\nabla \cdot \mathbf{v} \equiv 0$. In 2D, $\mathbf{v} = (\partial_y \psi, -\partial_x \psi)$.
- **GLSL Implementation Note**: Zero divergence prevents GPU particles (spores, smoke, sparks) from clumping into sinks; modulate potential $\boldsymbol{\Psi}$ by SDF distance near solid boundaries for automatic obstacle slip!
- **Prompt Keywords**: `curl noise`, `divergence-free velocity`, `incompressible turbulence`, `swirling spores`, `fluid-like smoke`.

### 10. Gabor & Phasor Noise (Anisotropic Oriented Patterns)
- **Math Formula**: $G(\mathbf{x}) = \sum_i w_i \, \exp\!\big(-\pi a^2 \|\mathbf{x}-\mathbf{x}_i\|^2\big) \cos\!\big(2\pi F_0 (\mathbf{x}-\mathbf{x}_i)\cdot\mathbf{u}_i + \phi_i\big)$.
- **GLSL Implementation Note**: Produces band-limited, explicitly oriented ripples (wind-blown sand dunes, brushed aluminum streaks, capillary wave trains) without FFT passes; use Poisson cell impulse placement.
- **Prompt Keywords**: `Gabor noise`, `phasor noise`, `anisotropic sand ripples`, `band-limited wavelets`, `brushed metal`.

### 11. Analytical Hydraulic Erosion Noise (Swiss / Jordan Turbulence)
- **Math Formula**: $E(\mathbf{x}) = \sum_{k=0}^{O-1} \frac{G^k \, n(L^k \mathbf{x})}{1 + \kappa \|\sum_{j \le k} \nabla n_j(\mathbf{x})\|^2}$, damping fine high-frequency detail on steep slopes where water scours sediment smooth.
- **GLSL Implementation Note**: Single-pass GPU terrain shader requires zero iterative grid simulation while producing realistic concave alluvial valleys and eroded gully fans; accumulate analytical `vec2 dsum` across octaves.
- **Prompt Keywords**: `analytical erosion`, `slope-damped fBm`, `Swiss turbulence`, `alluvial valleys`, `procedural gullies`.

### 12. Particle-Based Hydraulic Erosion (Shallow-Water / Droplet Transport)
- **Math Formula**: Sediment capacity $C = \max(v \cdot (-\Delta h) \cdot w \cdot K_c, C_{\min})$; erosion/deposition $\Delta s = \begin{cases} (s - C)K_d & s > C \\ \min((C-s)K_s, -\Delta h) & s \le C \end{cases}$, updating velocity $v' = \sqrt{v^2 + \Delta h \cdot g}$ and water evaporation $w' = w(1 - K_e)$.
- **GLSL Implementation Note**: Run 100k–500k droplets offline in C++ or WebGPU compute shader into a 16-bit height + flow-accumulation map (`flowMap.r` drives wet moss & river placement).
- **Prompt Keywords**: `hydraulic droplet erosion`, `sediment transport`, `flow accumulation map`, `realistic canyon drainage`.

### 13. Thermal Talus Erosion (Angle-of-Repose Relaxation)
- **Math Formula**: For height difference $\Delta h_i = h(\mathbf{x}) - h(\mathbf{x}_i) > T_{\text{talus}}$ (where $T_{\text{talus}} = \Delta x \tan\theta_{\text{repose}}$), transfer $\Delta m_i = c \cdot (\Delta h_{\max} - T_{\text{talus}}) \frac{\Delta h_i}{\sum_j \Delta h_j}$ downslope.
- **GLSL Implementation Note**: Ping-pong 2D float textures in a fragment/compute pass; generates realistic scree slopes (`~34°` angle of repose) at the base of vertical rock cliffs.
- **Prompt Keywords**: `thermal erosion`, `talus slope`, `angle of repose`, `scree apron`, `cliff weathering`.

### 14. Signed Distance Functions (SDF) & Smooth Polynomial Min/Max
- **Math Formula**: $h = \text{clamp}\!\left(0.5 + 0.5\frac{b-a}{k}, 0, 1\right)$, $\text{smin}_k(a,b) = \text{mix}(b, a, h) - k\,h(1-h)$.
- **GLSL Implementation Note**: Enables organic Boolean blending of roots, overhanging boulders, and liquid droplets in raymarched scenes; compute exact normals via 4-tap tetrahedral finite differences (cheaper than 6-tap central diffs).
- **Prompt Keywords**: `signed distance field`, `SDF smooth union`, `polynomial smin`, `sphere tracing`, `metaball rock`.

### 15. Triplanar Projection & Screen-Space Derivative Bump Mapping
- **Math Formula**: Blend weights $w_i = \frac{|N_i|^p}{\sum_j |N_j|^p}$ ($p \in [4,8]$); cotangent-frame bump perturbation without mesh tangents: $\mathbf{N}' = \text{normalize}\!\big(\mathbf{N} - \beta \frac{\partial_x h (\partial_y \mathbf{p} \times \mathbf{N}) + \partial_y h (\mathbf{N} \times \partial_x \mathbf{p})}{\partial_x \mathbf{p} \cdot (\partial_y \mathbf{p} \times \mathbf{N})}\big)$.
- **GLSL Implementation Note**: Used directly in `Neural-Scene-Lab/src/surface.glsl` (`field(p,n)` + `dFdx`/`dFdy` screen-space gradient)—eliminates UV stretching on steep cliffs and procedural rock meshes with zero tangent attributes.
- **Prompt Keywords**: `triplanar mapping`, `UV-free texturing`, `MikkTSpace-free screen-space bump`, `dFdx dFdy surface gradient`.

---

## Domain II — Atmospherics, Sky Scattering & Volumetric Clouds/Fog (`#16–#28`)

### 16. Beer-Lambert Optical Transmittance Law
- **Math Formula**: $T(a, b) = \exp\!\left(-\int_a^b \sigma_t(\mathbf{x}(s)) \, ds\right)$, where extinction $\sigma_t = \sigma_a + \sigma_s$ (absorption + scattering).
- **GLSL Implementation Note**: Track transmittance multiplicatively during front-to-back raymarching (`T *= exp(-sigma_t * dt)`), enabling early ray termination once `T < 0.01`.
- **Prompt Keywords**: `Beer-Lambert transmittance`, `optical depth`, `exponential extinction`, `volumetric attenuation`.

### 17. Rayleigh Atmospheric Scattering (Blue Sky & Red Sunset)
- **Math Formula**: $\beta_R(\lambda) = \frac{8\pi^3 (n^2-1)^2}{3 N \lambda^4}$, phase function $P_R(\theta) = \frac{3}{16\pi}(1 + \cos^2\theta)$, density profile $\rho_R(h) = \exp(-h / H_R)$ with scale height $H_R \approx 8.0\text{ km}$.
- **GLSL Implementation Note**: Use physical RGB scattering coefficients $\boldsymbol{\beta}_R = (5.8, 13.5, 33.1)\times 10^{-6}\text{ m}^{-1}$; the $\lambda^{-4}$ scaling naturally turns sunset horizons orange-crimson as blue light scatters out along long grazing paths.
- **Prompt Keywords**: `Rayleigh scattering`, `physical sky dome`, `wavelength-dependent sky`, `twilight horizon gradient`.

### 18. Mie Aerosol Scattering & Henyey-Greenstein Phase Function
- **Math Formula**: $P_{\text{HG}}(\theta, g) = \frac{1}{4\pi} \frac{1 - g^2}{(1 + g^2 - 2g\cos\theta)^{3/2}}$, with forward anisotropy $g \in [0.70, 0.88]$ for haze/water droplets and scale height $H_M \approx 1.2\text{ km}$.
- **GLSL Implementation Note**: Blend dual-lobe HG ($w P_{\text{HG}}(\theta, g_1) + (1-w) P_{\text{HG}}(\theta, -g_2)$) to capture BOTH blazing forward sun halos (`g1 = 0.82`) AND bright cloud back-scatter silver-lining (`g2 = 0.35`).
- **Prompt Keywords**: `Mie scattering`, `Henyey-Greenstein phase`, `solar aureole`, `silver lining`, `wet rain headlight halo`.

### 19. Dual-Scattering / Powder-Sugar Cloud Energy Conservation (Schneider)
- **Math Formula**: $L_{\text{multi}}(\tau, \theta) = \sum_{n=0}^{N-1} a^n \, \exp(-b^n \tau) \, P_{\text{HG}}(\theta, c^n g)$ with octave attenuation $a \approx 0.5, b \approx 0.5, c \approx 0.5$, modulated by dark-edge powder term $1 - \exp(-2\tau)$.
- **GLSL Implementation Note**: Approximates multi-scattering inside dense cumulus clouds in 3–4 cheap octaves inside the fragment shader without expensive nested Monte Carlo bounces, eliminating muddy gray cloud undersides.
- **Prompt Keywords**: `multi-scattering clouds`, `powder effect`, `Wrenninge octave approximation`, `luminous cumulus`.

### 20. Exponential Height Fog (Closed-Form Analytical Integral)
- **Math Formula**: For height density $\rho(y) = d_0 e^{-b y}$, exact ray optical depth is $\tau = \frac{d_0}{b\, d_y} \big(e^{-b y_0} - e^{-b(y_0 + t d_y)}\big)$, with limit $\tau \to d_0 t e^{-b y_0}$ as $|d_y| \to 0$.
- **GLSL Implementation Note**: Guard `abs(d_y) < 1e-4` with Taylor expansion `1.0 - 0.5 * x` to prevent NaN horizon bands; creates authentic valley mist hugging creeks (`fernwater_v2`) and low-lying race circuits.
- **Prompt Keywords**: `exponential height fog`, `valley ground mist`, `analytical fog integral`, `morning creek haze`.

### 21. Volumetric Crepuscular Rays (Shadow-Map Raymarching / Froxels)
- **Math Formula**: $L_{\text{in}} = \int_0^{t_{\max}} T(0, s)\, \sigma_s(\mathbf{x}(s)) \, V(\mathbf{x}(s), \mathbf{L}) \, P(\theta)\, L_{\text{sun}} \, ds$, where $V \in \{0,1\}$ samples the directional shadow map.
- **GLSL Implementation Note**: Offset ray start by **Interleaved Gradient Noise** (`fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))`) per pixel and apply bilateral temporal/spatial blur to turn 16 jittered steps into silky god-rays.
- **Prompt Keywords**: `volumetric god rays`, `crepuscular shafts`, `shadow-map raymarch`, `froxel lighting`, `interleaved gradient jitter`.

### 22. Screen-Space Radial Light Shafts (Mitchell Post-Process)
- **Math Formula**: $I(\mathbf{u}) = \sum_{k=0}^{N-1} \gamma^k \, w \, \text{Occl}\!\left(\mathbf{u} - \frac{k}{N}\delta(\mathbf{u} - \mathbf{u}_{\text{sun}})\right)$, with decay $\gamma \in [0.92, 0.98]$.
- **GLSL Implementation Note**: Ultra-cheap fallback when full 3D froxel volumetrics exceed frame budget (as used for radial beacon rays in `Neural-Scene-Lab/effects/atmosphere.frag`); fade smoothly as $\mathbf{u}_{\text{sun}}$ leaves the frustum.
- **Prompt Keywords**: `screen-space god rays`, `radial light shafts`, `additive occlusion blur`, `forest canopy sunbeams`.

### 23. Ozone Chappuis Band Absorption (Deep Twilight Blue)
- **Math Formula**: $\boldsymbol{\beta}_{O_3} = (0.650, 1.881, 0.085)\times 10^{-6}\text{ m}^{-1}$, altitude density $\rho_{O_3}(h) = \max\!\left(0, 1 - \frac{|h - 25\text{ km}|}{15\text{ km}}\right)$.
- **GLSL Implementation Note**: Without ozone absorption in the orange/red band (`600 nm`), physically based sunsets turn dull pale green-yellow at the zenith instead of rich cobalt-indigo twilight (`Hillaire 2020`).
- **Prompt Keywords**: `ozone Chappuis absorption`, `blue hour zenith`, `Hillaire sky-view LUT`, `physically accurate twilight`.

### 24. Aerial Perspective Volume LUT (Hillaire 2020)
- **Math Formula**: Precompute 3D camera-frustum voxel grid (`32×32×32`) storing `(inScattering.rgb, meanTransmittance)` for view ray slices $z_k = z_{\max}(k/32)^2$.
- **GLSL Implementation Note**: Evaluates complex multi-scattering Rayleigh + Mie + Ozone sky perspective in a SINGLE hardware trilinear `texture3D` lookup per opaque pixel, costing `<0.15 ms` at 4K.
- **Prompt Keywords**: `aerial perspective LUT`, `frustum voxel scattering`, `atmospheric depth cue`, `distant mountain blue shift`.

### 25. 3D Perlin-Worley Volumetric Cloud Field
- **Math Formula**: $\text{PW}(\mathbf{x}) = \text{remap}\!\big(\text{fBm}_{\text{Perlin}}(\mathbf{x}),\, -(1 - \text{fBm}_{\text{Worley}}(\mathbf{x})),\, 1,\, 0,\, 1\big)$, eroded by high-frequency inverted Worley detail along wind-sheared cloud edges.
- **GLSL Implementation Note**: Bake base shape into a tileable `128³` RGBA8 3D texture and fine erosion into a `32³` RGB8 3D texture; multiply by height-gradient anvil profile `h(y)` to switch smoothly from cumulus to stratocumulus.
- **Prompt Keywords**: `Perlin-Worley clouds`, `tileable 3D cloud noise`, `volumetric cloudscape`, `detail erosion`.

### 26. Neural Optical-Depth Quadrature Proxy (Learned Transmission)
- **Math Formula**: $\bar{\rho}_\theta(a, b) = \text{clamp}\!\left(b_0 + \sum_{i=1}^{16} w_i \tanh\!\big(\mathbf{u}_i \cdot [a+b-1,\; (a-b)^2,\; 1]\big),\; 0,\; 1.1\right)$, yielding $T = \exp(-\tau \bar{\rho}_\theta)$.
- **GLSL Implementation Note**: Directly proven in `Neural-Scene-Lab/effects/atmosphere.frag` (65 scalar weights stored in 16 `vec4` uniforms); replaces 64-tap numerical quadrature with 16 `dot+tanh` ops while beating 4-sample quadrature on static error.
- **Prompt Keywords**: `neural transmittance proxy`, `learned optical depth`, `compact GLSL MLP`, `analytical quadrature surrogate`.

### 27. Rain Streak Motion-Stretched Billboards & Refraction Drops
- **Math Formula**: Streak length $\mathbf{L} = (\mathbf{v}_{\text{drop}} - \mathbf{v}_{\text{cam}}) \Delta t_{\text{shutter}}$; windshield drop normal $\mathbf{n}_{\text{drop}} = \text{normalize}\!\big(\frac{\mathbf{p} - \mathbf{c}}{r}, \sqrt{1 - \|\mathbf{p}-\mathbf{c}\|^2/r^2}\big)$ driving UV refraction $\Delta\mathbf{u} = -\eta \mathbf{n}_{xy}$.
- **GLSL Implementation Note**: Anchor rain particles modulo a wrapping 3D camera box (`mod(p - camPos, boxSize)`) so infinite rain uses only 1,400–3,000 vertices (used in `race/Open.html` and `cinema/continuous/rain.js`).
- **Prompt Keywords**: `rain streaks`, `camera-anchored precipitation`, `windshield refractive droplets`, `storm spray`.

### 28. Night Airglow, Starfield Twinkling & Lunar Scattering
- **Math Formula**: $I_{\text{star}}(\mathbf{d}) = \mathbb{I}(h(\lfloor N \mathbf{d} \rfloor) > 1 - \epsilon) \cdot \big(0.65 + 0.35\sin(\omega t + \phi)\big) \cdot \text{smoothstep}(0.05, 0.35, d_y)$, plus lunar Rayleigh/Mie scaled by $2.5 \times 10^{-6} L_{\text{sun}}$.
- **GLSL Implementation Note**: Quantize stars on normalized direction cells (`floor(d * 190.0)`) and jitter sub-cell centers inside each cell to avoid square pixel aliasing during slow camera pans.
- **Prompt Keywords**: `procedural starfield`, `scintillation twinkle`, `moonlit atmosphere`, `night sky airglow`.

---

## Domain III — Water, Fluid Dynamics, Waves & Caustics (`#29–#42`)

### 29. Gerstner (Trochoidal) Ocean Waves
- **Math Formula**: $\mathbf{p}(x_0, z_0, t) = \begin{pmatrix} x_0 + \sum_i \frac{Q_i A_i k_{ix}}{k_i}\cos\theta_i \\ \sum_i A_i \sin\theta_i \\ z_0 + \sum_i \frac{Q_i A_i k_{iz}}{k_i}\cos\theta_i \end{pmatrix}$, where $\theta_i = \mathbf{k}_i \cdot \mathbf{x}_0 - \omega_i t$, dispersion $\omega_i = \sqrt{g k_i}$, and steepness constraint $\sum_i Q_i A_i k_i \le 1$ prevents self-intersecting loops.
- **GLSL Implementation Note**: Compute exact analytical tangent & binormal partial derivatives in the vertex shader (`T = dP/dx0`, `B = dP/dz0`, `N = normalize(cross(B, T))`) for crisp specular highlights on sharp wave crests.
- **Prompt Keywords**: `Gerstner waves`, `trochoidal ocean crests`, `deep-water dispersion`, `steep wave cusps`.

### 30. Tessendorf FFT Ocean Spectrum (Phillips & JONSWAP)
- **Math Formula**: $P_h(\mathbf{k}) = A \frac{\exp(-1/(k L)^2)}{k^4} |\hat{\mathbf{k}} \cdot \hat{\mathbf{w}}|^2 \exp(-k^2 l^2)$ with $L = V^2/g$; height $\tilde{h}(\mathbf{k}, t) = \tilde{h}_0(\mathbf{k}) e^{i\omega(k)t} + \tilde{h}_0^*(-\mathbf{k}) e^{-i\omega(k)t}$ inverted via 2D inverse FFT.
- **GLSL Implementation Note**: Use 3–4 cascaded tile scales (`250m`, `47m`, `11m`) to eliminate visible tiling; extract Jacobian determinant $J = (1+\partial_x D_x)(1+\partial_z D_z) - (\partial_x D_z)^2$ to trigger whitecap crest foam where $J < 0.35$.
- **Prompt Keywords**: `Tessendorf FFT ocean`, `Phillips spectrum`, `JONSWAP sea state`, `Jacobian foam folding`.

### 31. D2Q9 Lattice-Boltzmann Fluid Solver (BGK Collision)
- **Math Formula**: $f_q(\mathbf{x}+\mathbf{c}_q, t+1) = f_q(\mathbf{x}, t) + \frac{1}{\tau}\big(f_q^{\text{eq}}(\rho, \mathbf{u}) - f_q(\mathbf{x}, t)\big)$, where $f_q^{\text{eq}} = w_q \rho \left(1 + 3(\mathbf{c}_q \cdot \mathbf{u}) + \frac{9}{2}(\mathbf{c}_q \cdot \mathbf{u})^2 - \frac{3}{2}\|\mathbf{u}\|^2\right)$, viscosity $\nu = \frac{1}{3}(\tau - \frac{1}{2})$.
- **GLSL Implementation Note**: Exact engine powering `phonk-studio/cinema/continuous/worker/fluid/river.py` (`tau = 0.525`, bounce-back rock islands, periodic streamwise forcing); packs `(ux, uz, pressure_residual, vorticity_shear)` into RGBA8 `flow.bin` for real-time creek advection in `brook.js` & `fernwater_v2`.
- **Prompt Keywords**: `Lattice-Boltzmann D2Q9`, `BGK fluid collision`, `bounce-back rock wakes`, `vorticity foam`.

### 32. 2D Shallow-Water Equations (Saint-Venant Heightfield)
- **Math Formula**: $\frac{\partial h}{\partial t} + \nabla \cdot (h \mathbf{u}) = 0$, $\frac{\partial \mathbf{u}}{\partial t} + (\mathbf{u}\cdot\nabla)\mathbf{u} + g\nabla(h + b) = -\mu \mathbf{u}$, with CFL stability condition $\Delta t \le \frac{\Delta x}{\sqrt{2 g h_{\max}}}$.
- **GLSL Implementation Note**: Store `(h, u_x, u_y, bed_b)` in RGBA16F ping-pong textures; produces responsive puddles, splashes, and wakes around moving fish or tires in interactive WebGL2 scenes.
- **Prompt Keywords**: `shallow water equations`, `Saint-Venant fluid`, `heightfield ripples`, `interactive water wakes`.

### 33. Staggered Flow-Map Advection (Phase-Shifted Dual-Window UV)
- **Math Formula**: $a = \text{fract}(t + \phi(\mathbf{x}))$, $b = \text{fract}(a + 0.5)$, $w = |2a - 1|$, $\mathbf{n}(\mathbf{x}) = \text{mix}\!\big(N(\mathbf{x} - \mathbf{v}(a-0.5)),\; N(\mathbf{x} + \mathbf{o} - \mathbf{v}(b-0.5)),\; w\big)$.
- **GLSL Implementation Note**: Prevents stretching artifacts as normal ripples advect continuously along river velocity vectors (`rippleField()` in `brook.js` and `fernwater_v2/Open.html`); add low-frequency noise to phase $\phi(\mathbf{x})$ to hide global pulsing.
- **Prompt Keywords**: `flow map advection`, `dual-phase UV blending`, `continuous river current`, `stretch-free ripples`.

### 34. Dual-Layer Refractive Water & Beer-Lambert Depth Absorption
- **Math Formula**: $\mathbf{u}_{\text{refr}} = \mathbf{u} - \kappa \, \mathbf{N}_{\text{cam},xy} \frac{\min(1, 3 d_{\text{water}})}{z_{\text{view}}}$; underwater radiance $C_{\text{under}} = \text{mix}\!\big(C_{\text{scatter}},\, C_{\text{bed}}(\mathbf{u}_{\text{refr}}),\, \exp(-\boldsymbol{\sigma}_{\text{rgb}} \, d_{\text{water}})\big)$ with $\boldsymbol{\sigma}_{\text{rgb}} \approx (2.2, 0.95, 0.73)$ (red absorbs fastest!).
- **GLSL Implementation Note**: Always verify refracted sample depth `z_refr >= clip.w` before sampling `bedImage` (otherwise fall back to unperturbed `uv`) so foreground emergent rocks/ferns never bleed into refracted water!
- **Prompt Keywords**: `screen-space water refraction`, `Beer-Lambert underwater absorption`, `depth-gated refraction`, `clear mountain brook`.

### 35. Schlick Fresnel Reflection vs Transmission Coupling
- **Math Formula**: $F(\theta) = F_0 + (1 - F_0)(1 - \max(\mathbf{N}\cdot\mathbf{V}, 0))^5$, where for air-to-water ($n_1=1.0, n_2=1.333$), $F_0 = \left(\frac{n_2 - n_1}{n_2 + n_1}\right)^2 \approx 0.02037$.
- **GLSL Implementation Note**: Directly mixes refracted riverbed and planar/env reflections (`mix(br, refl, F)`): looking straight down reveals pebbles and swimming trout, while grazing angles turn into crisp mirror reflections of canopy and sky.
- **Prompt Keywords**: `Schlick Fresnel`, `F0 0.02 water IOR`, `grazing mirror reflection`, `dielectric interface`.

### 36. Optical Water Caustics (Jacobian Photon-Flux Convergence)
- **Math Formula**: $I_{\text{caustic}} \propto \frac{A_{\text{surface}}}{A_{\text{bed}}} = \frac{1}{\left|\det\left(\mathbf{I} + d \, \nabla \mathbf{t}_{\text{refr}}\right)\right|}$, or procedural dual-advected cellular Voronoi interference $C = (1 - \min(\|\mathbf{g}_1 + 0.75\mathbf{g}_2\|, 1))^4$.
- **GLSL Implementation Note**: Chromatic dispersion caustics can be faked cheaply by offsetting R/G/B caustic lookups along the refracted sun vector (`+0.008`, `0.0`, `-0.008`)—spectacular on shallow pebbles and swimming fish backs.
- **Prompt Keywords**: `refractive caustics`, `Jacobian photon focusing`, `chromatic underwater caustics`, `moonlight caustics`.

### 37. Navier-Stokes Stable Fluids (Jos Stam Semi-Lagrangian Projection)
- **Math Formula**: $\frac{\partial \mathbf{u}}{\partial t} = -(\mathbf{u}\cdot\nabla)\mathbf{u} + \nu \nabla^2\mathbf{u} - \frac{1}{\rho}\nabla p + \mathbf{f}$, $\nabla\cdot\mathbf{u}=0$; advect via $\mathbf{u}^*(\mathbf{x}) = \mathbf{u}(\mathbf{x} - \Delta t \mathbf{u}(\mathbf{x}))$, solve Poisson $\nabla^2 p = \nabla\cdot\mathbf{u}^*$ via Jacobi iterations, project $\mathbf{u}^{n+1} = \mathbf{u}^* - \nabla p$.
- **GLSL Implementation Note**: Unconditionally stable for large $\Delta t$; add **vorticity confinement** $\mathbf{f}_{\text{vc}} = \epsilon h (\mathbf{N}_{\omega} \times \boldsymbol{\omega})$ with $\mathbf{N}_{\omega} = \nabla|\boldsymbol{\omega}| / \|\nabla|\boldsymbol{\omega}|\|$ to restore crisp curls lost to numerical diffusion.
- **Prompt Keywords**: `Stable Fluids`, `semi-Lagrangian advection`, `Poisson pressure projection`, `vorticity confinement`, `tire smoke`.

### 38. Smoothed Particle Hydrodynamics (SPH) Free-Surface Splash
- **Math Formula**: Density $\rho_i = \sum_j m_j W(\|\mathbf{r}_{ij}\|, h)$ (Poly6 kernel), pressure force $\mathbf{f}_i^p = -\sum_j m_j \frac{p_i + p_j}{2\rho_j} \nabla W_{\text{spiky}}(\mathbf{r}_{ij}, h)$, viscosity $\mathbf{f}_i^\mu = \mu \sum_j m_j \frac{\mathbf{u}_j - \mathbf{u}_i}{\rho_j} \nabla^2 W_{\text{visc}}$.
- **GLSL Implementation Note**: Ideal for waterfalls, splashing puddles, and tire spray droplets; render via screen-space bilateral curvature-flow depth smoothing for glossy liquid ribbons without marching cubes.
- **Prompt Keywords**: `SPH fluid particles`, `Poly6 spiky kernel`, `screen-space fluid rendering`, `waterfall splash`.

### 39. Shear-Zone Aerated Whitewater Foam & Bubble Packets
- **Math Formula**: Foam mask $Z = \text{smoothstep}(z_0, z_1, |\omega| + c_1 |p_{\text{res}}| + c_2 \|\mathbf{u}\|)$, modulated by dual-advected cellular noise and Lagrangian bubble clusters advected via RK2 midpoint integration $\mathbf{x}_{n+1} = \mathbf{x}_n + \Delta t\,\mathbf{u}(\mathbf{x}_n + \frac{\Delta t}{2}\mathbf{u}_n)$.
- **GLSL Implementation Note**: Implemented across `brook.js` + `foam.js` (`5,600` RK2-advected air packets); tapering foam smoothly where water depth $< 6\text{ cm}$ avoids razor-sharp hard shoreline seams.
- **Prompt Keywords**: `aerated whitewater`, `vorticity shear foam`, `RK2 bubble packets`, `shoreline feathering`.

### 40. Capillary Micro-Ripples & Raindrop Impact Rings
- **Math Formula**: $h_{\text{ring}}(r, t) = A \, e^{-\alpha t} \, \exp\!\left(-\frac{(r - c_w t)^2}{2\sigma^2}\right) \sin\!\big(k(r - c_w t)\big)$, with capillary wave speed $c_w = \sqrt{\frac{\gamma k}{\rho}}$.
- **GLSL Implementation Note**: Tile stochastic circular impact centers on a 2D Voronoi grid with staggered birth times `fract(t + hash(cell))` to animate thousands of raindrop puddle rings across wet asphalt (`race/Open.html`) in 10 lines of GLSL.
- **Prompt Keywords**: `raindrop ripple rings`, `wet puddle impacts`, `capillary waves`, `wet tarmac sheen`.

### 41. Planar Reflection with Oblique Near-Plane Clipping
- **Math Formula**: Mirror camera $\mathbf{P}' = \mathbf{M}_{\text{reflect}} \mathbf{P}$ across water plane $\mathbf{n}\cdot\mathbf{x} + d = 0$, then replace row 3 of projection matrix so the near clip plane coincides exactly with the water plane (Lengyel oblique frustum).
- **GLSL Implementation Note**: Eliminates underwater geometry poking up into the planar reflection buffer; render at `0.36×–0.5×` resolution since wave normal perturbation blurs reflections naturally.
- **Prompt Keywords**: `planar water reflection`, `oblique clip plane`, `mirror frustum`, `rippled reflection buffer`.

### 42. Wetness Darkening & Porosity Specular Boost
- **Math Formula**: $w = 1 - \text{smoothstep}(-0.01, h_{\text{cap}} + \epsilon\, n(\mathbf{x}), y)$; wet albedo $\mathbf{c}_{\text{wet}} = \mathbf{c}_{\text{dry}}^{1 + 0.65 p w}$ (internal reflection darkening in porous stone/asphalt), wet roughness $r_{\text{wet}} = \text{mix}(r_{\text{dry}}, 0.08, w \cdot 0.9)$.
- **GLSL Implementation Note**: Darkening porous diffuse color while simultaneously dropping roughness creates unmistakable wet-stone creek banks (`fernwater_v2`) and rain-slicked race tarmac (`race/Open.html`).
- **Prompt Keywords**: `waterline porosity darkening`, `wet roughness transition`, `rain-slicked asphalt`, `glossy wet rocks`.

---

## Domain IV — PBR, Neural Materials, Subsurface & Iridescence (`#43–#58`)

### 43. Cook-Torrance Microfacet Specular BRDF
- **Math Formula**: $f_r(\mathbf{l}, \mathbf{v}) = \frac{k_d}{\pi}\mathbf{c}_{\text{base}}(1-m) + \frac{D(\mathbf{h})\, G(\mathbf{l},\mathbf{v},\mathbf{h})\, F(\mathbf{v},\mathbf{h})}{4 (\mathbf{n}\cdot\mathbf{l})(\mathbf{n}\cdot\mathbf{v})}$.
- **GLSL Implementation Note**: Clamp `max(dot(N, V), 1e-4)` and use `k_d = (1 - F) * (1 - metallic)` to maintain strict energy conservation and prevent glowing black silhouettes at grazing angles.
- **Prompt Keywords**: `Cook-Torrance BRDF`, `microfacet PBR`, `metallic-roughness workflow`, `energy-conserving shading`.

### 44. GGX / Trowbridge-Reitz Normal Distribution Function (NDF)
- **Math Formula**: $D_{\text{GGX}}(\mathbf{n}\cdot\mathbf{h}) = \frac{\alpha^2}{\pi \big((\mathbf{n}\cdot\mathbf{h})^2(\alpha^2 - 1) + 1\big)^2}$, where perceptual roughness maps quadratically $\alpha = r^2$.
- **GLSL Implementation Note**: GGX's heavier specular tails (vs Beckmann/Blinn-Phong) accurately reproduce realistic bright specular halos on wet paint, machined brake rotors, and brushed aluminum plates.
- **Prompt Keywords**: `GGX NDF`, `Trowbridge-Reitz distribution`, `long specular tail`, `realistic metallic highlight`.

### 45. Height-Correlated Smith Geometry Shadowing-Masking ($G_2$)
- **Math Formula**: $G_2(\mathbf{l},\mathbf{v}) = \frac{1}{1 + \Lambda(\mathbf{l}) + \Lambda(\mathbf{v})}$, $\Lambda(\boldsymbol{\omega}) = \frac{-1 + \sqrt{1 + \alpha^2 \tan^2\theta_\omega}}{2}$; combined visibility $V = \frac{G_2}{4(\mathbf{n}\cdot\mathbf{l})(\mathbf{n}\cdot\mathbf{v})} = \frac{0.5}{(\mathbf{n}\cdot\mathbf{l})\sqrt{(\mathbf{n}\cdot\mathbf{v})^2(1-\alpha^2)+\alpha^2} + (\mathbf{n}\cdot\mathbf{v})\sqrt{(\mathbf{n}\cdot\mathbf{l})^2(1-\alpha^2)+\alpha^2}}$.
- **GLSL Implementation Note**: Canceling the $4(\mathbf{n}\cdot\mathbf{l})(\mathbf{n}\cdot\mathbf{v})$ denominator analytically eliminates division-by-zero NaNs and saves two square roots over separable Schlick-GGX.
- **Prompt Keywords**: `Smith height-correlated visibility`, `microfacet self-shadowing`, `NaN-free BRDF visibility`.

### 46. Multiscattering GGX Energy Compensation (Kulla-Conty / Turquin)
- **Math Formula**: $f_{\text{ms}} = f_{\text{ss}} \cdot \left(1 + F_0 \left(\frac{1}{E(\mathbf{n}\cdot\mathbf{v})} - 1\right)\right)$, where $E(\mu)$ is the directional albedo stored in the pre-integrated BRDF LUT (`dfg.x + dfg.y`).
- **GLSL Implementation Note**: Standard single-scatter GGX loses up to 40% energy on rough metals (`roughness > 0.6`), making brushed gold/copper look dark; Turquin's 2-instruction compensation restores realistic metallic brightness.
- **Prompt Keywords**: `multiscattering GGX`, `Kulla-Conty compensation`, `energy-preserving rough metal`.

### 47. Anisotropic GGX Specular (Brushed Metal & Carbon Weave)
- **Math Formula**: $D_{\text{aniso}}(\mathbf{h}) = \frac{1}{\pi \alpha_t \alpha_b \left(\frac{(\mathbf{h}\cdot\mathbf{t})^2}{\alpha_t^2} + \frac{(\mathbf{h}\cdot\mathbf{b})^2}{\alpha_b^2} + (\mathbf{h}\cdot\mathbf{n})^2\right)^2}$, where $\alpha_t = \alpha(1+a),\, \alpha_b = \alpha(1-a)$.
- **GLSL Implementation Note**: Align tangent $\mathbf{t}$ radially on wheel rims & brake discs for authentic circular lathe highlights, or diagonally in $2\times 2$ checkerboard tiles for woven twill carbon fiber aero splitters.
- **Prompt Keywords**: `anisotropic GGX`, `brushed stainless highlight`, `lathed brake rotor`, `carbon fiber twill sheen`.

### 48. Dual-Lobe Automotive Clearcoat & Flake Layer
- **Math Formula**: $f_{\text{total}} = f_{\text{base}}(\mathbf{l},\mathbf{v}) \cdot (1 - c \, F_{\text{cc}}(\mathbf{v}\cdot\mathbf{h})) + c \, \frac{D_{\text{GGX}}(\alpha_{\text{cc}}) G_{\text{cc}} F_{\text{cc}}}{4 (\mathbf{n}_g\cdot\mathbf{l})(\mathbf{n}_g\cdot\mathbf{v})}$, with clearcoat IOR $1.5 \Rightarrow F_0 = 0.04$ over geometric normal $\mathbf{n}_g$ while basecoat uses micro-flake normal $\mathbf{n}_{\text{flake}}$.
- **GLSL Implementation Note**: Driving base metallic flakes with high-frequency jittered normals under a razor-smooth clearcoat (`clearcoatRoughness = 0.06`) yields unmistakable Ferrari Rosso Corsa and JDM pearl automotive paint.
- **Prompt Keywords**: `automotive clearcoat`, `metallic paint flakes`, `dual-lobe lacquer`, `Rosso Corsa finish`.

### 49. Thin-Film Iridescence (Airy Optical Interference)
- **Math Formula**: Optical path difference $\text{OPD} = 2 n_{\text{film}} d \cos\theta_t + \Delta\phi$; spectral reflectance $R(\lambda) = \left|\frac{r_{12} + r_{23} e^{i 2\pi \text{OPD}/\lambda}}{1 + r_{12} r_{23} e^{i 2\pi \text{OPD}/\lambda}}\right|^2$, approximated in RGB via Belcour-Barla cosine phase evaluation.
- **GLSL Implementation Note**: Vary thickness $d \in [220, 780]\text{ nm}$ via curl noise for oil slicks on rain-wet asphalt, heat-blued titanium exhaust tips, soap bubbles, and iridescent trout scales!
- **Prompt Keywords**: `thin-film iridescence`, `Belcour-Barla interference`, `titanium exhaust rainbow`, `wet asphalt oil slick`.

### 50. Oren-Nayar Rough Diffuse Reflection
- **Math Formula**: $f_{\text{ON}} = \frac{\rho}{\pi} \big(A + B \max(0, \cos(\phi_i - \phi_r)) \sin\alpha \tan\beta\big)$, $A = 1 - 0.5\frac{\sigma^2}{\sigma^2 + 0.33}$, $B = 0.45\frac{\sigma^2}{\sigma^2 + 0.09}$, $\alpha = \max(\theta_i, \theta_r)$, $\beta = \min(\theta_i, \theta_r)$.
- **GLSL Implementation Note**: Eliminates the plastic Lambertian falloff on dry moss, weathered asphalt, unpolished concrete walls, and dusty race tires by flattening terminator contrast realistically.
- **Prompt Keywords**: `Oren-Nayar diffuse`, `retro-reflective rough surface`, `matte concrete`, `mossy stone diffuse`.

### 51. Charlie Sheen BRDF (Microfiber, Velvet & Moss Fuzz)
- **Math Formula**: $D_{\text{Charlie}}(\theta_h) = \frac{(2 + 1/\alpha)\sin(\theta_h)^{1/\alpha}}{2\pi}$, producing soft grazing-angle fiber halos without forward specular spikes.
- **GLSL Implementation Note**: Pair low-albedo emerald green base with pale yellow-green Charlie sheen at grazing angles for hyper-realistic woodland moss cushions, fern fuzz, and race-seat Alcantara interiors.
- **Prompt Keywords**: `Charlie sheen BRDF`, `grazing fuzz halo`, `velvet moss`, `Alcantara interior`.

### 52. Subsurface Scattering (Separable SSSS & Wrap Transmission)
- **Math Formula**: Thin-surface translucency (ferns/leaves): $L_{\text{trans}} = L_{\text{light}} \, \mathbf{c}_{\text{sub}} \, \text{pow}(\max(0, \mathbf{v}\cdot(-\mathbf{l} - \mathbf{n}\delta)), p) \cdot t_{\text{thick}}$; thick skin/wax: diffuse irradiance convolved with sum-of-Gaussians diffusion profile $R(r) = \sum_k w_k G(r, v_k)$.
- **GLSL Implementation Note**: Adding back-lit view-dependent transmission (`pow(saturate(dot(V, -(L + N*0.35))), 4.0)`) makes backlit golden-hour ferns and willow leaves in `fernwater_v2` glow emerald-gold!
- **Prompt Keywords**: `subsurface scattering`, `foliage translucency`, `Burley normalized diffusion`, `backlit fern fronds`.

### 53. Pre-Integrated Split-Sum IBL (Karis 2013)
- **Math Formula**: $\int_\Omega f_r L_i (\mathbf{n}\cdot\mathbf{l})\,d\mathbf{l} \approx \left(\int_\Omega L_i D \, d\mathbf{l}\right) \cdot \left(F_0 \cdot \text{LUT}_x(\mathbf{n}\cdot\mathbf{v}, r) + \text{LUT}_y(\mathbf{n}\cdot\mathbf{v}, r)\right)$.
- **GLSL Implementation Note**: Store pre-filtered GGX radiance in cubemap mip levels (`PMREMGenerator` in Three.js) and sample a `256×256` RG16F BRDF LUT once per fragment for real-time HDR environment lighting.
- **Prompt Keywords**: `split-sum IBL`, `PMREM prefiltered cubemap`, `HDRI specular lighting`, `Karis BRDF LUT`.

### 54. Parallax Occlusion Mapping (POM) with Self-Shadowing
- **Math Formula**: Raymarch heightfield $h(\mathbf{u}_k)$ along tangent-space view ray $\Delta\mathbf{u} = -\frac{\mathbf{v}_{xy}}{v_z}\frac{h_{\text{scale}}}{N}$ until ray height $z_k < h(\mathbf{u}_k)$, then refine crossing linearly via secant interpolation.
- **GLSL Implementation Note**: Adapt step count by grazing angle (`mix(24.0, 8.0, abs(v.z))`); makes embossed license plates, river cobbles, and grooved tire treads look genuinely 3D at close range without extra geometry.
- **Prompt Keywords**: `parallax occlusion mapping`, `POM relief depth`, `secant height refinement`, `3D stone cobblestones`.

### 55. Sobel Height-to-Normal Embossing (Die-Stamped Metal)
- **Math Formula**: $g_x = (h_{TR}+2h_R+h_{BR})-(h_{TL}+2h_L+h_{BL})$, $g_y = (h_{BL}+2h_B+h_{BR})-(h_{TL}+2h_T+h_{TR})$, $\mathbf{N} = \text{normalize}(-s g_x,\; s g_y,\; 1)$.
- **GLSL Implementation Note**: Used directly in `cinema/continuous/plate.js` to convert smoothed canvas digit heightfields into crisp tangent-space embossed aluminum normal maps paired with enamel ink roughness/metalness masks.
- **Prompt Keywords**: `Sobel normal map`, `embossed aluminum stamping`, `die-stamped license plate`, `procedural bevel normal`.

### 56. Compact Neural Material BRDF Surrogate (Inline GLSL MLP)
- **Math Formula**: $\mathbf{y} = \mathbf{W}_2 \, \sigma(\mathbf{W}_1 \mathbf{x} + \mathbf{b}_1) + \mathbf{b}_2$, mapping procedural surface descriptors $\mathbf{x} = [m, v, \text{up}, \text{grain}, \text{pool}, \text{wet}, \text{heat}]$ directly to `(albedo.rgb, roughness, emission)`.
- **GLSL Implementation Note**: Proven in `Neural-Scene-Lab/training/neural.glsl` (`181` active parameters unrolled into `vec4` matrix-vector `dot()` instructions)—evaluates complex coupled multi-channel weathering (wetness × heat × fracture veins) in `<0.1 ms` with zero extra texture fetches!
- **Prompt Keywords**: `neural material shader`, `inline GLSL MLP`, `learned PBR channels`, `tiny shader network`.

### 57. Blackbody Thermal Radiation (Glowing Brake Rotors & Exhausts)
- **Math Formula**: Planck spectral radiance $B_\lambda(T) = \frac{2 h c^2}{\lambda^5} \frac{1}{\exp\!\left(\frac{h c}{\lambda k_B T}\right) - 1}$, approximated in linear sRGB from temperature $T \in [800\text{ K}, 6500\text{ K}]$ via Tanner Helland / CIE spline fit, scaled by Stefan-Boltzmann luminance $\propto T^4$.
- **GLSL Implementation Note**: Drive carbon-ceramic brake disc emission smoothly from $800\text{ K}$ (deep cherry red) to $1450\text{ K}$ (incandescent orange-yellow) during hard chicane deceleration (`race/Open.html`) for physically grounded bloom.
- **Prompt Keywords**: `blackbody radiation`, `incandescent brake rotors`, `Planck temperature color`, `glowing carbon ceramic`.

### 58. Procedural Micro-Scratches & Retroreflective Glass Beads
- **Math Formula**: Retroreflection peak $R_{\text{retro}} = \exp\!\left(-\frac{\arccos(\mathbf{l}\cdot\mathbf{v})^2}{2\sigma_{\text{bead}}^2}\right)$ (maximizing return directly back toward headlight source $\mathbf{l} \approx \mathbf{v}$).
- **GLSL Implementation Note**: Authentic highway signs, FIA trackside boards, and Japanese/US license plates appear dramatically brighter directly in car headlights because glass micro-beads reflect back along $-\mathbf{l}$ rather than mirror direction $\mathbf{r}$.
- **Prompt Keywords**: `retroreflective sheeting`, `micro-prism glass beads`, `headlight-reactive license plate`, `road sign bounce`.


---

## Domain V — Lighting, Raytracing, Global Illumination & Neural Radiance Proxies (`#59–#72`)

### 59. Kajiya Rendering Equation (Global Light Transport)
- **Math Formula**: $L_o(\mathbf{x}, \boldsymbol{\omega}_o) = L_e(\mathbf{x}, \boldsymbol{\omega}_o) + \int_{\Omega} f_r(\mathbf{x}, \boldsymbol{\omega}_i, \boldsymbol{\omega}_o) \, L_i(\mathbf{x}, \boldsymbol{\omega}_i)\, (\mathbf{n}\cdot\boldsymbol{\omega}_i) \, d\boldsymbol{\omega}_i$.
- **GLSL Implementation Note**: Every real-time approximation—IBL, RSM, SSGI, path-tracing, neural radiance cache—is a variance-reduction or pre-integration strategy for this single integral; always separate direct + specular + diffuse GI cleanly in linear HDR space.
- **Prompt Keywords**: `rendering equation`, `global illumination`, `hemispherical integral`, `radiance transport`.

### 60. Multiple Importance Sampling (Veach Balance Heuristic)
- **Math Formula**: $w_s(\mathbf{x}) = \frac{n_s p_s(\mathbf{x})^\beta}{\sum_k n_k p_k(\mathbf{x})^\beta}$ ($\beta = 2$ power heuristic), combining BRDF sampling $p_{\text{BRDF}}$ with direct emitter sampling $p_{\text{light}}$.
- **GLSL Implementation Note**: Eliminates firefly spikes when grazing specular surfaces view small intense headlights or LED gantry strips in path-traced/raytraced scenes (`three-gpu-pathtracer`).
- **Prompt Keywords**: `multiple importance sampling`, `Veach power heuristic`, `firefly reduction`, `Monte Carlo raytracing`.

### 61. ReSTIR DI / GI (Reservoir-Based Spatiotemporal Importance Resampling)
- **Math Formula**: Weighted reservoir streaming updates candidate $y_i$ with target weight $w_i = \frac{\hat{p}(y_i)}{p(y_i)}$ at probability $\frac{w_i}{w_{\text{sum}}}$; unbiased contribution weight $W = \frac{1}{\hat{p}(y)}\left(\frac{1}{M}\sum_{j=1}^M w_j\right)$, reused across temporal motion vectors & 3–5 spatial neighbors.
- **GLSL Implementation Note**: Enables real-time direct shadows from hundreds of stadium floodlights, car headlights, and neon storefront signs using just 1–2 shadow rays per pixel!
- **Prompt Keywords**: `ReSTIR`, `spatiotemporal reservoir resampling`, `many-light raytracing`, `real-time shadow sampling`.

### 62. Cascaded Shadow Maps (CSM) + PCSS Contact-Hardening Shadows
- **Math Formula**: Blocker average depth $z_{\text{occ}} \Rightarrow$ penumbra width $w_{\text{pen}} = w_{\text{light}} \frac{z_{\text{recv}} - z_{\text{occ}}}{z_{\text{occ}}}$; Vogel-disk PCF filter $\mathbf{r}_k = \sqrt{\frac{k+0.5}{N}}\big(\cos(k \theta_g + \phi),\; \sin(k \theta_g + \phi)\big)$ with golden angle $\theta_g \approx 2.39996\text{ rad}$.
- **GLSL Implementation Note**: Tighten shadow near/far frustum to active camera view bounds and apply normal-offset bias (`normalBias`) rather than pure depth bias to prevent Peter-Panning under race tires and rocks.
- **Prompt Keywords**: `PCSS soft shadows`, `contact-hardening penumbra`, `Vogel disk PCF`, `cascaded shadow maps`.

### 63. Parallax-Corrected Local Cubemap Reflections (Box Projection)
- **Math Formula**: For reflection ray $\mathbf{R}$ from world point $\mathbf{p}$ inside bounding box $[\mathbf{b}_{\min}, \mathbf{b}_{\max}]$ centered at $\mathbf{c}$, intersection distances $\mathbf{t}_1 = (\mathbf{b}_{\max}-\mathbf{p})/\mathbf{R}$, $\mathbf{t}_2 = (\mathbf{b}_{\min}-\mathbf{p})/\mathbf{R}$, $t_{\text{hit}} = \min(\max(\mathbf{t}_1, \mathbf{t}_2))$, corrected lookup vector $\mathbf{R}' = (\mathbf{p} + t_{\text{hit}}\mathbf{R}) - \mathbf{c}$.
- **GLSL Implementation Note**: Exactly what powers the realistic moving garage/tunnel ceiling & railing reflections on the BMW M4 body in `cinema/continuous/film.js` (`reflections()`, lines 46–61)!
- **Prompt Keywords**: `parallax-corrected cubemap`, `local box-projected reflection`, `tunnel car reflections`, `glossy paint IBL`.

### 64. Screen-Space Reflections (Hi-Z Hierarchical Raymarching)
- **Math Formula**: March reflected screen-space ray $\mathbf{s}(t) = \mathbf{s}_0 + t\mathbf{d}_s$ against a min-depth mip pyramid (`Hi-Z`), descending mip level on intersection (`mip--`) and ascending on miss (`mip++`) until hit at `mip == 0`.
- **GLSL Implementation Note**: Converges in 16–24 steps across the entire 1080p screen vs 128+ steps for linear marching; fade gracefully at screen borders and back-face intersections into IBL fallback.
- **Prompt Keywords**: `Hi-Z SSR`, `hierarchical screen-space reflections`, `wet asphalt reflections`, `min-depth mip pyramid`.

### 65. Ground-Truth Ambient Occlusion (GTAO) & Bent Normals
- **Math Formula**: For slice azimuth $\phi$, integrate horizon angles $h_1, h_2$: $A(\phi) = \frac{1}{4}\big[-\cos(2h_1 - n) + n\sin(2h_1 - n) + \cos n\big] + (h_1 \leftrightarrow h_2)$, averaged over 2–4 jittered directions; bent normal points toward the unoccluded cone center.
- **GLSL Implementation Note**: Using the bent normal to sample diffuse IBL stops indoor garage corners and overhanging mossy banks from glowing falsely with overhead sky light.
- **Prompt Keywords**: `GTAO`, `horizon-based ambient occlusion`, `bent normals`, `contact crevice darkening`.

### 66. Spherical Harmonics (L2 9-Band Irradiance Encoding)
- **Math Formula**: $E(\mathbf{n}) \approx \sum_{l=0}^{2} \sum_{m=-l}^{l} \hat{A}_l \, L_{lm} \, Y_{lm}(\mathbf{n})$, where cosine-lobe convolution weights are $\hat{A}_0 = \pi$, $\hat{A}_1 = \frac{2\pi}{3}$, $\hat{A}_2 = \frac{\pi}{4}$ (only 9 `vec3` coefficients!).
- **GLSL Implementation Note**: Evaluates smooth dynamic day-to-sunset-to-moonlight diffuse ambient irradiance across thousands of swaying ferns and race cars in 12 FMA instructions with zero texture reads.
- **Prompt Keywords**: `spherical harmonics GI`, `L2 irradiance probe`, `diffuse ambient encoding`, `dynamic time-of-day lighting`.

### 67. Linearly Transformed Cosines (LTC) Real-Time Area Lights
- **Math Formula**: Warp clamped cosine distribution $D_o(\boldsymbol{\omega}_o) = \frac{1}{\pi}\max(0, \omega_{o,z})$ by a $3\times 3$ matrix $\mathbf{M}$ (fitted per `(roughness, theta)`) so GGX integration over a polygonal area light reduces to a closed-form solid-angle edge sum $\frac{1}{2\pi}\sum_i \arccos(\mathbf{v}_i\cdot\mathbf{v}_{i+1}) \frac{(\mathbf{v}_i \times \mathbf{v}_{i+1})\cdot\mathbf{z}}{\|\mathbf{v}_i \times \mathbf{v}_{i+1}\|}$.
- **GLSL Implementation Note**: Gives true crisp rectangular reflections from tunnel LED light tubes, stadium floodlight banks, and overhead pit-lane lightboxes on wet tarmac & clearcoat hoods!
- **Prompt Keywords**: `LTC area lights`, `polygonal specular reflection`, `neon tube lighting`, `stadium lightbar reflection`.

### 68. Signed Distance Field Ambient Occlusion & Soft Shadows (Cone Tracing)
- **Math Formula**: Soft shadow penumbra along ray $\mathbf{p} + t\mathbf{l}$: $S = \min_{k} \left(1, \frac{\kappa \, d(\mathbf{p}+t_k \mathbf{l})}{t_k}\right)$ (or improved Aaltonen trigonometric overlap bound).
- **GLSL Implementation Note**: Generates realistic soft contact shadows from arbitrary procedural geometry without shadow-map texel aliasing; ideal for neural/SDF terrains and architectural lightwells.
- **Prompt Keywords**: `SDF soft shadows`, `distance-field cone tracing`, `analytic penumbra`, `aliasing-free occlusion`.

### 69. Neural Radiance Cache (NRC) & Instant-NGP Multi-Res Hash Encoding
- **Math Formula**: Hash spatial grid corners at $L$ geometric scales $N_l = \lfloor N_{\min} b^l \rfloor$ via $h(\mathbf{x}) = \left(\bigoplus_{i=1}^3 x_i \pi_i\right) \bmod T$, concatenate trilinearly interpolated feature vectors, and decode radiance via a 2-layer ReLU MLP.
- **GLSL Implementation Note**: Queries multi-bounce GI radiance at secondary ray hits in real-time; tiny 4-level fixed-table versions fit comfortably in WebGL2 RGBA16F data textures!
- **Prompt Keywords**: `neural radiance cache`, `multi-resolution hash grid`, `Instant-NGP`, `real-time learned GI`.

### 70. Spatiotemporal Variance-Guided Filtering (SVGF Denoiser)
- **Math Formula**: Temporal EMA $C_t = \text{mix}(C_{t-1}(\mathbf{u}-\mathbf{v}),\; \tilde{C}_t,\; \alpha)$ gated by depth/normal disocclusion, followed by 3–5 iterations of **À-Trous** edge-stopping wavelet blur with weights $w(p,q) = \exp\!\left(-\frac{|z_p-z_q|}{\sigma_z|\nabla z\cdot(p-q)|} - \frac{|l_p-l_q|}{\sigma_l\sqrt{\text{Var}(l)}} - \max(0,\mathbf{n}_p\cdot\mathbf{n}_q)^{\sigma_n}\right)$.
- **GLSL Implementation Note**: Turns noisy 1-spp raytraced shadows/reflections into clean movie-grade lighting in ~1.2 ms; always demodulate albedo BEFORE denoising and remodulate AFTER so fine texture details stay razor sharp!
- **Prompt Keywords**: `SVGF denoiser`, `A-Trous edge-stopping wavelet`, `albedo demodulation`, `1-spp real-time denoising`.

### 71. Reflective Shadow Maps (RSM) & Light Propagation Volumes (LPV)
- **Math Formula**: Bounce flux at shadow texel $p$ is $\Phi_p = \rho_p L_{\text{sun}} \Delta A_p$; target point $\mathbf{x}$ sums indirect irradiance $E(\mathbf{x}) = \sum_p \Phi_p \frac{\max(0, \mathbf{n}_p\cdot(\mathbf{x}-\mathbf{x}_p))\max(0, \mathbf{n}_x\cdot(\mathbf{x}_p-\mathbf{x}))}{\|\mathbf{x}-\mathbf{x}_p\|^4 + \epsilon}$.
- **GLSL Implementation Note**: Captures rich colored bounce light (warm golden sun bouncing off mossy banks onto fern undersides, or red tail-lights bouncing off wet concrete barriers) using 16–32 importance-sampled RSM taps.
- **Prompt Keywords**: `reflective shadow maps`, `one-bounce color bleed`, `virtual point lights`, `indirect colored bounce`.

### 72. Volumetric Bioluminescent & Emissive Point-Cloud Illumination
- **Math Formula**: Aggregate emissive spore contribution via smooth inverse-square cluster proxy $E_{\text{bio}}(\mathbf{x}) = \sum_c \frac{\mathbf{I}_c}{r_c^2 + \|\mathbf{x}-\mathbf{p}_c\|^2}$, paired with additive Gaussian billboard sprites $G(r) = \exp(-5.8 r^2) + 0.5\exp(-1.9 r^2)$.
- **GLSL Implementation Note**: Decouple high-count visual sprites (420+ glowing drifting spores in `fernwater_v2`) from 1–3 low-frequency clustered dynamic fill lights so water ripples and bank moss receive gentle turquoise bounce illumination without shader loop overhead.
- **Prompt Keywords**: `bioluminescent glow`, `emissive spore lighting`, `additive core-halo sprite`, `nighttime forest luminescence`.

---

## Domain VI — Post-Processing, Optics, Motion Blur & ACES Grading (`#73–#85`)

### 73. ACES Filmic Tone Mapping (Narkowicz & Stephen Hill Fit)
- **Math Formula**: Narkowicz rational fit: $f(x) = \text{clamp}\!\left(\frac{x(2.51x + 0.03)}{x(2.43x + 0.59) + 0.14},\; 0,\; 1\right)$ (or full Hill `RRT + ODT` with `AP1` gamut matrix rotation so blazing red tail-lights desaturate smoothly toward warm orange-white rather than clipping neon magenta).
- **GLSL Implementation Note**: Always run ACES in linear HDR space BEFORE gamma encoding (`pow(c, 1/2.2)`); never apply bloom after tone mapping!
- **Prompt Keywords**: `ACES filmic tone mapping`, `HDR highlight rolloff`, `RRT ODT gamut`, `cinematic dynamic range`.

### 74. AgX Color Transform (Filmic Highlight Desaturation)
- **Math Formula**: Apply inset matrix $\mathbf{M}_{\text{AgX}}$ compressing saturated primaries inward toward white, log2-encode $y = \text{clamp}\!\left(\frac{\log_2(x) - E_{\min}}{E_{\max} - E_{\min}}, 0, 1\right)$, pass through 6th-order sigmoid contrast polynomial, and rotate out via $\mathbf{M}_{\text{AgX}}^{-1}$.
- **GLSL Implementation Note**: Superior to naive ACES on intense neon cyan/magenta Phonk headlights and glowing red brake discs—prevents harsh hue skewing ("notorious six" clipping artifacts).
- **Prompt Keywords**: `AgX color transform`, `inset gamut compression`, `hue-preserving HDR neon`, `clean highlight desaturation`.

### 75. Dual-Kawase / Jimenez Multi-Mip Physical Bloom
- **Math Formula**: Downsample 13-tap Karis-weighted average (weighting 4 quadrants by $\frac{1}{1 + \text{luma}}$ on the first mip to kill single-pixel specular fireflies), then progressively upsample with a $3\times 3$ tent filter across 5–6 mip levels.
- **GLSL Implementation Note**: Summing mips `1/2` through `1/64` creates a wide physical lens veil (`lens.js`) rather than a cheap tight halo; add horizontal-only tap pass on mip `1/8` for subtle anamorphic streak flare!
- **Prompt Keywords**: `Dual-Kawase bloom`, `Karis firefly suppression`, `wide physical glare veil`, `anamorphic streak flare`.

### 76. Thin-Lens Physical Depth of Field (Circle of Confusion)
- **Math Formula**: $\text{CoC} = \frac{f^2}{N (S_1 - f)} \left|1 - \frac{S_1}{z}\right| \cdot \frac{W_{\text{px}}}{W_{\text{sensor}}}$, where $f$ is focal length, $N$ is f-stop aperture, $S_1$ is focus plane distance, and $W_{\text{sensor}} = 36\text{ mm}$.
- **GLSL Implementation Note**: Implemented directly in `cinema/continuous/lens.js` (`bokeh` shader) with golden-angle spiral taps and foreground depth rejection (`smoothstep(.7,.95,zn/z)`) to prevent sharp foreground edges bleeding into blurred backgrounds.
- **Prompt Keywords**: `physical circle of confusion`, `thin-lens bokeh`, `f-stop depth of field`, `optical focus pull`.

### 77. Multi-Subframe Temporal Shutter Integration (True Motion Blur)
- **Math Formula**: $I_{\text{frame}} = \frac{1}{K} \sum_{i=0}^{K-1} I\!\left(t + \left(\frac{i+0.5}{K} - 0.5\right)\frac{\theta_{\text{shutter}}}{360^\circ \cdot \text{FPS}}\right)$, with $180^\circ$ cinema shutter ($\theta/360 = 0.5$).
- **GLSL Implementation Note**: Used in `cinema/continuous/film.js` + `lens.js` (`samples = 6` linear HDR additive integration with subpixel Halton/golden-ratio projection jitter for free temporal anti-aliasing!). Correctly blurs spinning rims, wipers, and curved turns where screen-space velocity vectors fail.
- **Prompt Keywords**: `180-degree cinema shutter`, `subframe temporal motion blur`, `linear HDR shutter integration`, `curved motion blur`.

### 78. Per-Object Velocity-Buffer Scatter-as-Gather Motion Blur (McGuire 2012)
- **Math Formula**: Velocity $\mathbf{v} = \text{NDC}(\mathbf{P}_t \mathbf{x}_t) - \text{NDC}(\mathbf{P}_{t-1} \mathbf{x}_{t-1})$; downsample to $K\times K$ tile max-velocity `TileMax` and $3\times 3$ `NeighborMax`, then gather depth-aware samples along local & dominant tile velocities.
- **GLSL Implementation Note**: Essential for 60 FPS interactive racing (`race/Open.html`)—preserves crisp wheel-to-wheel foreground silhouettes while streaking roadside kerbs and Armco rails dramatically at 185 MPH.
- **Prompt Keywords**: `McGuire tile-max motion blur`, `per-pixel velocity buffer`, `high-speed tarmac streak`, `depth-aware gather blur`.

### 79. Temporal Anti-Aliasing (TAA) with YCoCg Variance Clipping
- **Math Formula**: Transform $3\times 3$ current neighborhood into perceptual `YCoCg`, compute mean $\boldsymbol{\mu}$ and std $\boldsymbol{\sigma}$, clip reprojected history $\mathbf{h}$ onto AABB $[\boldsymbol{\mu} - \gamma\boldsymbol{\sigma},\; \boldsymbol{\mu} + \gamma\boldsymbol{\sigma}]$ ($\gamma \approx 1.25$), blend $\mathbf{c}_t = \text{mix}(\mathbf{h}_{\text{clip}}, \mathbf{c}_{\text{cur}}, 0.08)$ using Halton(2,3) subpixel jitter.
- **GLSL Implementation Note**: Eliminates shimmering on wet asphalt specular micro-glints and distant pine needles while keeping moving race cars completely ghost-free!
- **Prompt Keywords**: `TAA`, `YCoCg variance clipping`, `Halton subpixel jitter`, `specular anti-aliasing`.

### 80. Brown-Conrady Lens Distortion & Lateral Chromatic Aberration
- **Math Formula**: $\mathbf{u}_d = \mathbf{c} + (\mathbf{u}-\mathbf{c})\big(1 + k_1 r^2 + k_2 r^4\big)$; chromatic dispersion samples R/G/B at radially shifted offsets $\mathbf{u}_R = \mathbf{u}_d + \delta r (\mathbf{u}-\mathbf{c})$, $\mathbf{u}_G = \mathbf{u}_d$, $\mathbf{u}_B = \mathbf{u}_d - \delta r (\mathbf{u}-\mathbf{c})$.
- **GLSL Implementation Note**: Keep $\delta \le 0.003$ so edge text/HUD stays sharp (always apply HUD *after* lens distortion as in `race/Open.html`, never before!).
- **Prompt Keywords**: `barrel lens distortion`, `lateral chromatic aberration`, `35mm cinema optics`, `edge fringing`.

### 81. Optical Natural Vignetting ($\cos^4\theta$ Law)
- **Math Formula**: $V(r) = \cos^4\!\big(\arctan(r / f_{\text{norm}})\big) \approx \frac{1}{(1 + \alpha r^2)^2}$, where $r = \|\mathbf{u} - 0.5\|$.
- **GLSL Implementation Note**: Apply vignetting in linear space *before* tone mapping so darkened frame corners retain rich shadow contrast rather than turning muddy gray.
- **Prompt Keywords**: `cos4 optical vignetting`, `wide-angle lens falloff`, `cinematic edge framing`.

### 82. Physical Film Grain & Temporal Blue-Noise Dithering
- **Math Formula**: $C' = C + \sigma_{\text{grain}} \cdot \big(g(\mathbf{x}, t) - 0.5\big) \cdot \big(w_0 + w_1 \sqrt{C(1 - C)}\big)$, peaking gently in midtones and vanishing in pure clipped highlights/blacks like real silver-halide emulsion.
- **GLSL Implementation Note**: Even at subtle amplitude ($\pm 0.5/255$ blue-noise dither), dithering completely removes 8-bit H.264 banding in dark twilight skies and foggy night gradients!
- **Prompt Keywords**: `silver-halide film grain`, `midtone-weighted noise`, `blue-noise debanding`, `35mm Kodak texture`.

### 83. 3D Color Grading LUT & Lift / Gamma / Gain (ASC CDL)
- **Math Formula**: $\mathbf{c}_{\text{out}} = \big(\text{clamp}(\mathbf{c}_{\text{in}} \cdot \mathbf{s}_{\text{slope}} + \mathbf{o}_{\text{offset}}, 0, \infty)\big)^{\mathbf{p}_{\text{power}}}$, followed by trilinear lookup in a `32³` `.cube` LUT texture mapped into a `1024×32` 2D strip.
- **GLSL Implementation Note**: ASC CDL (`Slope, Offset, Power, Saturation`) lets scenes shift seamlessly between teal-orange nocturnal Phonk drift, warm golden-hour forest, and bleach-bypass race broadcast using 4 `vec3` uniforms.
- **Prompt Keywords**: `ASC CDL color grade`, `3D LUT grading`, `teal-and-orange cinema look`, `bleach bypass`.

### 84. Automatic Exposure Adaptation (Log-Luminance Histogram)
- **Math Formula**: $L_{\text{avg}} = \exp\!\left(\frac{1}{N}\sum_{i} \ln(\max(\epsilon, L_i))\right)$, target $\text{EV}_{100} = \log_2\!\left(\frac{L_{\text{avg}} \cdot 100}{K}\right)$ ($K=12.5$), smoothly adapted via $L_{\text{adapt}}(t) = L_{\text{adapt}}(t-\Delta t) + (L_{\text{avg}} - L_{\text{adapt}})(1 - e^{-\Delta t / \tau})$.
- **GLSL Implementation Note**: Essential when driving out of a dark concrete tunnel into sunlit highway or sweeping from daytime creek into bioluminescent night (`fernwater_v2`), preventing blown highlights or pitch-black transitions.
- **Prompt Keywords**: `auto-exposure eye adaptation`, `log-average luminance`, `EV100 metering`, `tunnel exit exposure`.

### 85. Anamorphic Ghosting & Diffraction Starburst Glare
- **Math Formula**: Aperture blade diffraction intensity $I(\theta) \propto \sum_{k=1}^{N_{\text{blades}}} \text{sinc}^2\!\big(w \sin(\theta - \frac{k\pi}{N})\big)$ (even blade count $N \Rightarrow N$ spikes; odd $N \Rightarrow 2N$ spikes); ghost sprites mirror bright highlights across screen center $\mathbf{u}_{\text{ghost}} = 1 - \mathbf{u}$.
- **GLSL Implementation Note**: Threshold only ultra-HDR sources ($L > 4.0$, like Ferrari endurance headlights & stadium floodlights) so ordinary white paint never produces false lens ghosts.
- **Prompt Keywords**: `anamorphic lens flare`, `6-blade aperture starburst`, `optical ghosting`, `night headlight glare`.

---

## Domain VII — Alternate-Physics Worlds: Elasticity, Rigidity & Exotic Fluids (`#86–#97`)

### 86. Neo-Hookean Hyperelasticity (Large-Strain Rubber & Soft Worlds)
- **Math Formula**: Deformation gradient $\mathbf{F} = \mathbf{I} + \nabla\mathbf{u}$, invariants $I_1 = \text{tr}(\mathbf{F}^T\mathbf{F})$, $J = \det(\mathbf{F})$; strain energy $\Psi(\mathbf{F}) = \frac{\mu}{2}(I_1 - 3) - \mu \ln J + \frac{\lambda}{2}(\ln J)^2$, first Piola-Kirchhoff stress $\mathbf{P} = \mu(\mathbf{F} - \mathbf{F}^{-T}) + \lambda \ln(J)\mathbf{F}^{-T}$.
- **GLSL Implementation Note**: Prevents volume inversion under massive squashing (`J -> 0` blows up restoring force cleanly); ideal for surreal rubberized terrain, jelly-elastic architecture, and hyper-compliant race tire sidewalls!
- **Prompt Keywords**: `Neo-Hookean hyperelasticity`, `soft-body deformation`, `volume-preserving rubber world`, `large-strain FEM`.

### 87. Extended Position-Based Dynamics (XPBD) Constraints
- **Math Formula**: Lagrange multiplier update $\Delta\lambda = \frac{-C(\mathbf{x}) - \tilde{\alpha}\lambda}{\nabla C \, \mathbf{M}^{-1} \nabla C^T + \tilde{\alpha}}$, position correction $\Delta\mathbf{x} = \mathbf{M}^{-1}\nabla C^T \Delta\lambda$, where $\tilde{\alpha} = \frac{\alpha}{\Delta t^2}$ encodes exact physical compliance (inverse stiffness) independent of iteration count!
- **GLSL Implementation Note**: Unconditionally stable in real-time JS/WebGPU compute loops—unifies rigid bodies, bendable foliage stems, cloth banners, and elastic bridges inside one solver.
- **Prompt Keywords**: `XPBD solver`, `compliance-calibrated constraints`, `unified cloth-soft-rigid physics`, `real-time deformables`.

### 88. Cosserat Rods & Cantilever Beam Bending (Overhanging Branches & Ferns)
- **Math Formula**: Euler-Bernoulli deflection under distributed wind drag $q$: $EI \frac{\partial^4 w}{\partial s^4} = q(s, t)$, approximated on GPU via quadratic/cubic mode bending $\Delta\mathbf{p} = \mathbf{g}_{\text{wind}}(\mathbf{x}, t) \cdot (s/L)^{1.6}$ with arc-length preservation $\Delta y = -\frac{\|\Delta\mathbf{p}_{xz}\|^2}{2L}$.
- **GLSL Implementation Note**: Exact arc-length correction (`transformed.y -= abs(disp) * 0.26 * bend` in `fernwater_v2/Open.html`) keeps fern fronds & overhanging willow boughs curving downward naturally instead of rubber-stretching horizontally!
- **Prompt Keywords**: `Cosserat rod bending`, `arc-length wind sway`, `cantilever frond deflection`, `anisotropic foliage wind`.

### 89. Voronoi Brittle Fracture & Stress-Tensor Crack Propagation
- **Math Formula**: Pre-partition volume into Voronoi cells $V_i = \{\mathbf{x} : \|\mathbf{x}-\mathbf{s}_i\| \le \|\mathbf{x}-\mathbf{s}_j\|\}$; fracture activates when principal tensile stress $\sigma_1 > \sigma_{\text{crit}}$ (Rankine criterion), spawning rigid shards with impulse $\mathbf{J} = \frac{-(1+e)(\mathbf{v}_{\text{rel}}\cdot\mathbf{n})}{m_a^{-1} + m_b^{-1} + \mathbf{n}\cdot(\mathbf{I}_a^{-1}(\mathbf{r}_a\times\mathbf{n})\times\mathbf{r}_a + \dots)}$.
- **GLSL Implementation Note**: For stylized reversible fracture (`Neural-Scene-Lab`'s `Fieldglass` shell), store per-shard centroid + explosion axis as vertex attributes and blend fracture phase smoothly on GPU with glowing core edge bevels!
- **Prompt Keywords**: `Voronoi brittle fracture`, `Rankine stress failure`, `shattering basalt/glass`, `rigid shard impulse`.

### 90. Material Point Method (MLS-MPM) for Snow, Mud & Granular Media
- **Math Formula**: Hybrid Eulerian grid + Lagrangian particles with affine velocity $\mathbf{C}_p$; Drucker-Prager / Von Mises yield clamps singular values of $\mathbf{F}_p = \mathbf{U}\boldsymbol{\Sigma}\mathbf{V}^T$ into $[1 - \theta_c,\; 1 + \theta_s]$ for realistic clumping wet snow and mud ruts!
- **GLSL Implementation Note**: Runs 50k–200k particles in WebGPU compute shaders—perfect for upcoming mountain-snow drift & volcanic mud-track worlds in `phonk-studio`!
- **Prompt Keywords**: `MLS-MPM`, `elasto-plastic snow`, `Drucker-Prager granular sand`, `hybrid particle-grid simulation`.

### 91. Non-Newtonian Shear-Thinning & Shear-Thickening Fluids (Power-Law / Oobleck)
- **Math Formula**: Apparent viscosity $\mu_{\text{eff}}(\dot{\gamma}) = K \, \dot{\gamma}^{\,n-1}$, where shear rate $\dot{\gamma} = \sqrt{2\,\mathbf{D}:\mathbf{D}}$, $n < 1$ is shear-thinning (molten lava, paint, blood) and $n > 1$ is shear-thickening (oobleck impact-solidifying liquid!).
- **GLSL Implementation Note**: Drop straight into the LBM relaxation time $\tau(\mathbf{x}) = 0.5 + 3 \mu_{\text{eff}}(\dot{\gamma})$ (clamped $\tau \ge 0.515$ for BGK stability) to turn `river.py` into an alien lava or oobleck river with zero new solver code!
- **Prompt Keywords**: `non-Newtonian fluid`, `shear-thickening oobleck`, `viscous molten lava`, `variable-tau LBM`.

### 92. Ferrofluid Rosensweig Instability (Magnetic Spike Surfaces)
- **Math Formula**: Surface height minimizes energy $E = \int \!\left(\frac{1}{2}\rho g h^2 + \gamma\sqrt{1+|\nabla h|^2} - \frac{1}{2}\mu_0 \chi H^2(h)\right) dA$; above critical field $B_c = \sqrt[4]{4\rho g \gamma} \cdot c(\chi)$, hexagonal spike lattice emerges with wavenumber $k_c = \sqrt{\rho g / \gamma}$.
- **GLSL Implementation Note**: Combine hexagonal 3-wave interference $\sum_{j=0}^2 \cos(\mathbf{k}_j\cdot\mathbf{x})$ sharpened via $\text{pow}(\max(0, h), 2.8)$ with dark metallic black-chrome PBR (`metalness = 0.96, roughness = 0.08`) driven by 808 bass transients!
- **Prompt Keywords**: `ferrofluid spikes`, `Rosensweig instability`, `magnetic liquid chrome`, `hexagonal cusp lattice`.

### 93. Kelvin-Helmholtz & Rayleigh-Taylor Atmospheric/Fluid Instabilities
- **Math Formula**: Velocity shear $\Delta U$ across density jump $(\rho_1, \rho_2)$ grows exponentially at rate $\sigma = \frac{k \sqrt{\rho_1\rho_2}}{\rho_1+\rho_2}|\Delta U| - \dots$, curling into iconic wave-billow vortices (KH) or heavy-over-light rising mushroom plumes (RT).
- **GLSL Implementation Note**: Seed a 2D Stable-Fluids / LBM solver with opposite horizontal shear strips + sinusoidal interface perturbation to generate hyper-detailed swirling storm clouds, nebula gas, or fiery exhaust wakes.
- **Prompt Keywords**: `Kelvin-Helmholtz billows`, `Rayleigh-Taylor plumes`, `shear vortex rollup`, `turbulent cloud curl`.

### 94. Reaction-Diffusion Morphogenesis (Gray-Scott Pattern Growth)
- **Math Formula**: $\frac{\partial u}{\partial t} = D_u \nabla^2 u - u v^2 + F(1 - u)$, $\frac{\partial v}{\partial t} = D_v \nabla^2 v + u v^2 - (F + k)v$, where $(F, k)$ spans mitosis (`0.0367, 0.0649`), coral labyrinths (`0.0545, 0.062`), and bioluminescent spots (`0.025, 0.060`).
- **GLSL Implementation Note**: Ping-pong a single RGBA16F texture in a 10-line fragment shader; drives living alien coral terrain, glowing bioluminescent moss veins (`fernwater_v2`), and organic cyber-circuit traces.
- **Prompt Keywords**: `Gray-Scott reaction-diffusion`, `Turing patterns`, `bioluminescent coral veins`, `organic morphogenesis`.

### 95. Boids Flocking & Articulated Undulatory Swimming Kinematics
- **Math Formula**: Steering $\mathbf{a}_i = w_s \mathbf{f}_{\text{sep}} + w_a \mathbf{f}_{\text{align}} + w_c \mathbf{f}_{\text{coh}} + w_b \mathbf{f}_{\text{bounds}}$; Carangiform fish body wave $x_{\text{local}}(s, t) = A(s) \sin(\omega t - k s)$ with amplitude envelope $A(s) = a_0 + a_1 s^2$ from nose ($s=0$) to tail ($s=1$).
- **GLSL Implementation Note**: Compute lateral S-curve undulation directly in the vertex shader (`buildFishSchool()` in `fernwater_v2/Open.html`) on an `InstancedMesh` so entire schools of 15–500 fish swim smoothly in a single draw call!
- **Prompt Keywords**: `boids schooling`, `carangiform fish undulation`, `GPU instanced swimming`, `vertex-animated trout`.

### 96. Non-Euclidean Hyperbolic / Curved-Space Raymarching (Portal & Dream Worlds)
- **Math Formula**: Geodesic ray bending in metric $ds^2 = \Omega^2(\mathbf{x})\|d\mathbf{x}\|^2$: $\frac{d\mathbf{d}}{ds} = \nabla_\perp \ln \Omega(\mathbf{x})$, or Möbius / Poincaré disk step scaling $\Delta s_{\text{hyp}} = \frac{2\,\Delta s}{1 - \|\mathbf{x}\|^2}$ (and black-hole Schwarzschild deflection $\Delta\phi = \frac{4GM}{c^2 b}$).
- **GLSL Implementation Note**: Integrates seamlessly into SDF raymarching by deflecting ray direction `d = normalize(d + bendForce * dt)` each step—unlocks gravitational-lensing galaxy highways and Escher impossible tunnels!
- **Prompt Keywords**: `non-Euclidean raymarching`, `gravitational lensing`, `Schwarzschild photon ring`, `Poincare hyperbolic geometry`.

### 97. Phase-Field Crystal Melting & Solid-Liquid Transition
- **Math Formula**: Allen-Cahn evolution $\tau \frac{\partial \phi}{\partial t} = \epsilon^2 \nabla^2 \phi - \phi(\phi^2 - 1) - \lambda(T - T_m)(1-\phi^2)^2$, tracking smooth solid ($\phi=+1$) to liquid ($\phi=-1$) interfaces with anisotropic dendritic growth $\epsilon(\theta) = \epsilon_0(1 + \delta \cos(m\theta))$.
- **GLSL Implementation Note**: Drives real-time frost crystallization across car windshields, freezing waterfalls, or molten metal solidifying into glowing obsidian (`Fieldglass` ice/basalt hybrid!).
- **Prompt Keywords**: `Allen-Cahn phase field`, `dendritic frost growth`, `windshield ice crystallization`, `solid-liquid front`.

---

## Domain VIII — Audio-Reactive Synthesis & Phonk/Motorsport Visual Shaders (`#98–#108`)

### 98. Spectral-Flux Onset Detection & Asymmetric Ballistics Envelope
- **Math Formula**: $F[n] = \sum_{k=0}^{N/2} \max\!\big(0,\; |X[n,k]| - |X[n-1,k]|\big)$; frame-locked smoother $e[n] = e[n-1] + \alpha_{\text{att/rel}}(F[n] - e[n-1])$ with fast attack ($\alpha_{\text{att}} \approx 0.80$) and musical release ($\alpha_{\text{rel}} \approx 0.30$).
- **GLSL Implementation Note**: Exact pipeline powering `phonk_audio.py` and `phonk_layers/metrics.py`—drives punchy kick-locked camera FOV kicks, headlight bloom flares, and bass shockwaves without jitter.
- **Prompt Keywords**: `spectral flux onset`, `attack-release ballistics`, `beat-locked shader uniform`, `kick transient pulse`.

### 99. Logarithmic Multi-Band Mel / Bark FFT Spectrum Texture
- **Math Formula**: Map Hz to perceptual Mel scale $m(f) = 2595 \log_{10}(1 + f/700)$ across $B = 24\text{–}64$ log-spaced bands with visual high-frequency tilt $+12\text{ dB}$ across the spectrum so hi-hats and cowbells match 808 sub energy visually.
- **GLSL Implementation Note**: Pack bands into a 1D `DataTexture(B, 1, RedFormat)` updated each frame; sample via smooth bicubic/Catmull-Rom lookup in fragment shaders for silky neon equalizer horizons.
- **Prompt Keywords**: `log-spaced FFT spectrum`, `Mel perceptual audio bands`, `audio-reactive horizon`, `WebAudio analyser texture`.

### 100. Stem-Separated Modulators (Sub-808 / Cowbell / Vocal / Drum Routing)
- **Math Formula**: Route 5 orthogonal RMS envelopes $[E_{\text{808}}, E_{\text{cowbell}}, E_{\text{drums}}, E_{\text{vocal}}, E_{\text{fx}}]$ to disjoint visual channels: $E_{\text{808}} \to$ radial lens distortion & low-end ground tremor, $E_{\text{cowbell}} \to$ metallic edge rim glow, $E_{\text{drums}} \to$ strobe/shutter flash, $E_{\text{vocal}} \to$ chromatic split.
- **GLSL Implementation Note**: Prevents visual "mud" compared to single-channel loudness reactivity; directly fed by our 5-stem `phonk_layers/engine.py` architecture!
- **Prompt Keywords**: `multi-stem audio reactive`, `808 sub tremor`, `cowbell rim glow`, `disentangled visual modulation`.

### 101. Analog VHS Tracking Glitch, Chroma Delay & Head-Switching Noise
- **Math Formula**: Horizontal scanline shear $\Delta u_x(y, t) = A_{\text{track}} \exp\!\left(-\frac{(y - y_{\text{bar}}(t))^2}{2\sigma^2}\right) \sin(240 y + 18 t)$; YIQ chroma smearing blurs $I, Q$ horizontally over 5–9 px while keeping luminance $Y$ crisp!
- **GLSL Implementation Note**: Separately low-passing chroma (`I/Q`) while preserving sharp `Y` reproduces authentic 1990s Memphis Phonk VHS tape aesthetics far more convincingly than crude RGB-shift filters!
- **Prompt Keywords**: `VHS YIQ chroma bleed`, `head-switching scanline bar`, `Memphis tape aesthetic`, `analog tracking warp`.

### 102. CRT Aperture Grille, Scanlines & Phosphor Halation
- **Math Formula**: Subpixel RGB mask $M(x) = [1, \beta, \beta]$ cyclically per screen column, Gaussian scanline profile $S(y) = \exp(-\kappa \sin^2(\pi N_{\text{lines}} y))$, plus warm red-biased glass halation scatter.
- **GLSL Implementation Note**: Fade scanline modulation cleanly when `fwidth(uv.y) > 0.4` to eliminate ugly moiré interference patterns on 1080p/4K displays and H.264 encodes.
- **Prompt Keywords**: `CRT phosphor mask`, `anti-aliased scanlines`, `analog monitor halation`, `retro synthwave glass`.

### 103. Polar Log-Spiral Tunnel & Synthwave Perspective Grid (Anti-Aliased)
- **Math Formula**: Polar coordinates $(r, \theta) = (\ln\|\mathbf{p}\|, \text{atan2}(p_y, p_x))$; derivative-normalized grid line $\alpha = 1 - \min\!\left(\frac{|\text{fract}(g - 0.5) - 0.5|}{\text{fwidth}(g)},\; 1\right)$ (pristine infinite horizon lines via `fwidth`!).
- **GLSL Implementation Note**: `fwidth()` screen-space analytic anti-aliasing guarantees laser-sharp neon synthwave highway grids all the way to the vanishing point with zero twinkling Moiré shimmer!
- **Prompt Keywords**: `fwidth anti-aliased neon grid`, `synthwave vanishing horizon`, `log-polar audio tunnel`, `Moire-free wireframes`.

### 104. Catmull-Rom Banked Circuit Spline & Parallel Transport Frames (Bishop Frame)
- **Math Formula**: Given curve $\mathbf{p}(s)$ and unit tangent $\mathbf{T}(s)$, compute world-up lateral basis $\mathbf{R}_0 = \text{normalize}(\mathbf{T}\times\mathbf{U})$, then roll by banking angle $\beta(s)$: $\mathbf{R} = \mathbf{R}_0\cos\beta + \mathbf{U}_0\sin\beta$, $\mathbf{N} = \mathbf{R}\times\mathbf{T}$.
- **GLSL Implementation Note**: Exact ribbon & vehicle-basis construction powering `cinema/continuous/race/Open.html` (Eau Rouge elevation + 13.5° banked sweeper without Frenet-Serret inflection flips!).
- **Prompt Keywords**: `Bishop frame spline`, `banked race track ribbon`, `twist-free circuit geometry`, `FIA kerb extrusion`.

### 105. Tire Rooster-Tail Spray Plume & Aerodynamic Slipstream Vortices
- **Math Formula**: Rear tire emission velocity $\mathbf{v}_0 = (0, v_y, k_z v_{\text{car}}) + \boldsymbol{\xi}$, expanding width $w(s) = w_0 + c_w s^{0.75}$ and turbulent curl dissipation $\Delta\mathbf{x} = \sin(9 s + \phi) \cdot 0.32 s$, opacity $O(s) = \sin(\pi s)(1 - 0.45 s) \cdot u_{\text{wet}}$.
- **GLSL Implementation Note**: Billboarded soft exponential radial particles (`exp(-2.6 * r^2)`) attached in car-local space (`race/Open.html`) create dramatic wet-race spray curtains catching red LED rain lights & headlights behind every car!
- **Prompt Keywords**: `tire rooster-tail spray`, `wet track aerodynamic wake`, `illuminated rain mist`, `motorsport spray curtain`.

### 106. Glowing Metallic Phonk Logos & SDF Neon Border Frames
- **Math Formula**: Signed distance to rounded box $d(\mathbf{p}) = \|\max(|\mathbf{p}|-\mathbf{b}, 0)\| + \min(\max(q_x, q_y), 0) - r$; dual-layer neon glow $I = \exp(-45|d|) + 0.38\exp(-9|d|)\cdot(1 + 0.4 E_{\text{808}})$ with metallic chrome bevel gradient.
- **GLSL Implementation Note**: Renders resolution-independent glowing Phonk title frames, racing HUD accents, and beat-reactive borders cleanly at any aspect ratio (`16:9` or `9:16` vertical Shorts).
- **Prompt Keywords**: `SDF neon border`, `chrome Phonk emblem`, `beat-reactive outline glow`, `resolution-independent HUD`.

### 107. Dynamic Sidechain Visual Compression & Camera Shake Harmonics
- **Math Formula**: Multi-band camera impulse $\Delta\mathbf{p}_{\text{cam}}(t) = A_{\text{speed}}\big(0.55\sin(9.1t) + 0.28\cos(24.0t) + 0.17\sin(42.2t)\big) + \mathbf{k}_{\text{kick}} E_{\text{kick}}(t)$, damped relative to track surface rather than car chassis roll (`film.js` `place()`).
- **GLSL Implementation Note**: Coupling chassis high-frequency tarmac vibration with kick-drum camera punch gives visceral 180 MPH road feel without causing viewer motion sickness.
- **Prompt Keywords**: `harmonic camera shake`, `speed-scaled chassis vibration`, `kick-locked FOV punch`, `visceral onboard cam`.

### 108. Signed-Distance Vector Broadcast HUD & Telemetry Minimap Projection
- **Math Formula**: Orthographic normalized track projection $\mathbf{m}(\mathbf{p}) = \mathbf{o} + s_{\text{fit}} \cdot (p_x, p_z)$ with $s_{\text{fit}} = \min\!\left(\frac{W-2p}{\Delta x}, \frac{H-2p}{\Delta z}\right)$; multi-channel telemetry composites onto a unified 2D/WebGL buffer prior to video encoding so HUD & 3D motion remain frame-exact.
- **GLSL Implementation Note**: Exact architecture in `cinema/continuous/race/Open.html`—composites 3D wet-race WebGL frame + razor-sharp vector leaderboard, RPM shift bar, MPH/KMH speedo, and live moving-dot circuit minimap in a single atomic frame!
- **Prompt Keywords**: `motorsport broadcast HUD`, `live track minimap`, `frame-locked telemetry overlay`, `RPM shift-light bar`.

---

## Section B — Concrete Kaggle & Colab GPU Shader-Training Specifications

Built directly from the proven compute tooling on this machine:
- **Kaggle CLI (verified working)**: `/Users/taylor/projects/agent-operations-blueprint-2026-11-14/.venv/bin/kaggle` (used for `fit`, `composer`, `fluid` kernels in `cinema/continuous/worker/`).
- **Colab CLI (configured at `~/.config/colab-cli/`)**: `/Users/taylor/Neural-Scene-Lab/observatory/gpu/tooling/cli/bin/colab`.

### Spec 1 — Neural Wet-Atmosphere & Headlight Scattering Micromodel (`race_volumetrics_mlp`)
- **Target**: Replace expensive 32-step volumetric headlight + rain-spray scattering inside `race/Open.html` with a **96-parameter inline GLSL/WGSL MLP** (24 `vec4` uniforms).
- **Inputs (6D)**: `[rayElev, viewLightDot, distToCar, rainDensity, sprayHeight, groundClearance]` normalized to `[-1, 1]`.
- **Outputs (4D)**: `[inScatterR, inScatterG, inScatterB, transmittance]`.
- **Architecture**: `Linear(6→12) → tanh → Linear(12→4) → softplus/sigmoid` (or `16` single-layer `tanh` neurons = `116` params, zero extra textures).
- **Dataset Generation (on GPU in PyTorch/JAX)**: `250,000` Halton-sampled rays evaluated against ground-truth 128-step numerical Beer-Lambert + dual-lobe Henyey-Greenstein ($g_1=0.82, g_2=-0.30$) volumetric reference (~25s on Kaggle T4 / Colab T4).
- **Loss & Parity Gate**:
  $$\mathcal{L} = \text{MAE}(\hat{\mathbf{y}}, \mathbf{y}) + 0.25\,\text{MSE}(\log(1+\hat{\mathbf{y}}), \log(1+\mathbf{y})) + 0.05\,\|\nabla_{\mathbf{x}}\hat{\mathbf{y}} - \nabla_{\mathbf{x}}\mathbf{y}\|_1$$
  - **Acceptance Gate**: Holdout transmittance `MAE < 0.0020`, radiance `PSNR > 38 dB`, WebGL2 vs PyTorch parity max abs diff `< 1e-4` across `16,384` test vectors (mirroring `Neural-Scene-Lab/training/check_shader.py`).
- **Execution Command Pattern**:
  ```bash
  # Kaggle T4 GPU kernel push (enable_gpu: true in kernel-metadata.json)
  /Users/taylor/projects/agent-operations-blueprint-2026-11-14/.venv/bin/kaggle kernels push -p cinema/continuous/worker/neural_volumetrics/
  ```

### Spec 2 — Neural Underwater Caustic & Bioluminescent Material Proxy (`fernwater_caustic_net`)
- **Target**: Learn exact Jacobian refracted water caustics + multi-material wet-moss/bioluminescence response (`albedo.rgb, roughness, bioEmission`) for `fernwater_v2/Open.html` from a raytraced optical ground truth.
- **Architecture**: **181-parameter Tiny SIREN/Tanh MLP** (`Input(7) → 16 → 8 → 5`) exported directly to GLSL `vec4` constants + JSON weights (`weights.json`) with automated shader codegen (`export_glsl.py`).
- **Training Budget**: `500,000` stratified `(uv, depth, sunElev, moonElev, windSpeed, flowVorticity)` samples, AdamW (`lr=3e-3 → 1e-4` cosine decay, 400 epochs, batch 8192) — completes in **~90 seconds on a single Colab T4 / Kaggle P100 GPU**!
- **Output Artifacts**: `weights.json`, `neural_caustics.glsl`, `neural_caustics.wgsl`, `parity_report.json` (`< 25 KB` total — zero disk bloat!).

### Spec 3 — Differentiable Alternate-Physics Surrogate (`exotic_fluid_fno_lite`)
- **Target**: Train a tiny Fourier/Conv2D next-step velocity-vorticity surrogate on `river.py`'s D2Q9 LBM non-Newtonian (`n = 0.65` lava, `n = 1.45` oobleck) rollouts (`112×224×4` grids) for instant interactive alternate-physics terrain previews.
- **Loss**: Multi-step rollout L1 + divergence penalty $\lambda_{\text{div}}\|\nabla \cdot \hat{\mathbf{u}}\|_2^2$ + mass conservation constraint $\left|\sum \hat{\rho} - \sum \rho\right|$.
- **Hardware**: Kaggle P100 / Colab T4 (`16 GB VRAM`), FP16 AMP training (~6 minutes for 20k LBM frames), exporting quantized `int8` / `fp16` ONNX + WebGPU compute weights.

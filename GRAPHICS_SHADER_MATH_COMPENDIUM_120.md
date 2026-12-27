# Night Relay / Phonk Studio — 126-Term Graphics, Shader, Math, Physics, Neural-Rendering & Style Compendium

> **Verified Entry Count:** **126** deep engineering entries across **10 domains**  
> **Machine-Readable Companion:** [`GRAPHICS_SHADER_MATH_COMPENDIUM_120.json`](file://<WORKSPACE>/projects/phonk-studio/GRAPHICS_SHADER_MATH_COMPENDIUM_120.json)  
> **Covers:** Codex Recovery Prompts `S05 #04` (Cross-Project Chaos Review), `S05 #06` (Colab CLI Neural/Shader/Texture Models), `S05 #09` (Small Neural Nets & Polished Mix Overlays), and `S05 #11` (100+ Vocabulary, Detail Prompts, Techniques & Math Formulas).

---

## Table of Contents

1. [Noise, Terrain & Erosion](#1-noise-terrain-erosion) (14 entries)
2. [Fluid Dynamics & Water](#2-fluid-dynamics-water) (14 entries)
3. [Atmosphere, Volumetrics & Sky](#3-atmosphere-volumetrics-sky) (12 entries)
4. [PBR Materials & Microfacet BRDF](#4-pbr-materials-microfacet-brdf) (14 entries)
5. [Ray Tracing & Global Illumination](#5-ray-tracing-global-illumination) (12 entries)
6. [Camera Optics & Color Grading](#6-camera-optics-color-grading) (12 entries)
7. [Foliage & Alternate Physics](#7-foliage-alternate-physics) (12 entries)
8. [Neural Rendering & Models-as-Shaders](#8-neural-rendering-models-as-shaders) (14 entries)
9. [Video-Game & Cinema Visual Styles](#9-video-game-cinema-visual-styles) (12 entries)
10. [Audio-Reactive & Motorsport Craft](#10-audio-reactive-motorsport-craft) (10 entries)
11. [Colab CLI & Kaggle Neural-Texture / Raytracing-as-Model Blueprints](#11-colab-cli--kaggle-neural-texture--raytracing-as-model-blueprints)
12. [Cross-Project Unification Map](#12-cross-project-unification-map)
13. [Verified 1-Command Launchers (Interstate, Fernwater V2, Music Engine, Racing)](#13-verified-1-command-launchers)

---

## 1. Noise, Terrain & Erosion

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **1** | **Value Noise** | `n(p) = bilerp(h(floor(p)), s(fract(p))), s(t)=3t^2-2t^3` | Hash lattice corners with fract(sin(dot(p,k))*c); cheapest organic mask. | *smooth organic value-noise moss patches, soft non-periodic variation* | glen_v2.js canopy gobo dappling & rock moisture masks |
| **2** | **Perlin Gradient Noise** | `n(p) = sum_i w_i * dot(g_i, p - c_i), fade(t)=6t^5-15t^4+10t^3` | C2-continuous quintic interpolation eliminates grid derivative artifacts. | *natural rolling hill contours, smooth continuous gradient noise* | Alpine & valley terrain heightfields |
| **3** | **Simplex Noise** | `n(p) = sum_{v in simplex} max(0, 0.5 - \|d_v\|^2)^4 * dot(g_v, d_v)` | O(n^2) vs O(2^n) Perlin scaling; zero axis-aligned directional bias in 3D/4D. | *isotropic 3D procedural marble, clouds, and animated wind fields* | glen_v2.js wind gusts & volumetric fog turbulence |
| **4** | **Fractional Brownian Motion (fBm)** | `fBm(p) = sum_{k=0}^{N-1} a^k * n(f^k * p), lacunarity f~2.0, gain a~0.5` | Rotate each octave by mat2(0.8,-0.6,0.6,0.8) to break lattice correlation. | *multi-scale rocky detail, realistic multi-octave mountain ridges* | Riverbank pebble roughness & mountain silhouettes |
| **5** | **Ridged Multifractal Noise** | `R(p) = sum_k w_k * (1 - \|n(f^k p)\|)^2, w_k = clamp(prev * gain, 0, 1)` | Sharp inverted creases weighted by lower octaves create alpine arêtes. | *razor-sharp alpine mountain ridges, dramatic eroded cliff spines* | Mountain snow pass & Alpine waterfall cliff walls |
| **6** | **Worley / Voronoi Cellular Noise** | `F1(p) = min_i \|\|p - x_i\|\|, F2 - F1 = cell border distance` | 3x3 (2D) or 3x3x3 (3D) jittered grid lookup; F2-F1 yields crisp cracks & caustics. | *Voronoi caustic light webs, cracked basalt plates, organic cellular foam* | brook_v2.js underwater caustics & ceramic fracture worlds |
| **7** | **Domain Warping** | `W(p) = fBm(p + k1 * fBm(p + k2 * fBm(p)))` | Two-stage coordinate advection produces painterly marble, nebula & foam swirls. | *domain-warped nebula filaments, swirling creek foam eddies, marbled liquid* | Deep-space galaxy nebulae & aerated stream wakes |
| **8** | **Hydraulic Erosion (Particle / Shallow Water)** | `dc = k_s * (c_eq - c), c_eq = max(slope, s_min) * v * w * K_c` | Simulate raindrop inertia, sediment capacity, erosion brush & alluvial deposition. | *hydraulically eroded river gullies, braided alluvial pebble fans* | Offline streambed & alpine waterfall canyon generation |
| **9** | **Thermal Talus Erosion** | `dh = c * (slope - tan(alpha_talus)) for slope > tan(alpha_talus)` | Relaxes cliffs exceeding angle of repose (~35-42 deg) into natural scree slopes. | *weathered scree slopes, natural talus rockfall aprons at cliff bases* | Alpine canyon & volcanic caldera slopes |
| **10** | **Curl Noise (Divergence-Free Flow)** | `v(p) = nabla x psi(p) = (dpsi_z/dy - dpsi_y/dz, dpsi_x/dz - dpsi_z/dx, dpsi_y/dx - dpsi_x/dy)` | Guarantees div(v)=0 so advected spores, smoke & embers never clump unnaturally. | *incompressible swirling embers, silk-smooth firefly & smoke turbulence* | Volcanic flames, bioluminescent spore drift, tire smoke |
| **11** | **Blue Noise (Void-and-Cluster Dithering)** | `PSD(f) -> 0 as f -> 0; energy concentrated at high spatial frequencies` | Sample 64x64 tiled blue-noise texture to eliminate raymarching & banding artifacts. | *film-clean stochastic dithering, zero banding in dark night skies* | Night sky gradient & volumetric raymarch jitter |
| **12** | **Gabor Noise (Anisotropic Procedural)** | `G(p) = sum_i w_i * exp(-pi*a^2*\|p-p_i\|^2) * cos(2*pi*F_0*(p-p_i)*dir_i)` | Exact spectral bandwidth & orientation control for sand ripples & brushed wood. | *wind-sculpted desert ripples, anisotropic brushed aluminum grain* | Brushed metallic license plates & riverbed sandbars |
| **13** | **Billow Noise** | `B(p) = sum_k a^k * \|2 * n(f^k p) - 1\|` | Rounded puffy lobes ideal for cumulus clouds and rounded moss cushions. | *billowing sunlit cumulus cloud tops, soft velvety forest moss* | Daytime sky clouds & mossy bank cushions |
| **14** | **Signed Distance Field (SDF) Smooth Union** | `smin(a,b,k) = min(a,b) - h^3*k/6, h = max(k-\|a-b\|,0)/k` | C2-smooth boolean blending of boulders, organic coral, and liquid droplets. | *organically fused wet creek boulders, liquid-metal metaball droplets* | Raymarched volcanic lava & ferrofluid worlds |

## 2. Fluid Dynamics & Water

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **15** | **Gerstner Trochoidal Waves** | `P(x,t) = (x - Q*A*D*sin(k*D.x - w*t), A*cos(k*D.x - w*t)), w=sqrt(g*k)` | Sharp wave crests and wide troughs via horizontal + vertical vertex displacement. | *sharp curling ocean swells, sunlit trochoidal tropical lagoon waves* | Tropical lagoon & open-ocean Hour Editions |
| **16** | **Tessendorf FFT Ocean Spectrum (Phillips)** | `P_h(k) = A * exp(-1/(k*L)^2) / k^4 * \|k_hat . w_hat\|^2, L = V^2/g` | Inverse 2D FFT synthesizes thousands of coherent capillary & gravity waves per frame. | *photorealistic deep-sea swells, wind-driven whitecap wave spectra* | Deep ocean & storm coast cinema scenes |
| **17** | **D2Q9 Lattice-Boltzmann Method (LBM)** | `f_i(x+c_i*dt, t+dt) = f_i(x,t) - (f_i - f_i^eq)/tau, tau = 3*nu + 0.5` | 9 discrete velocity directions on 2D grid; naturally resolves wakes around rocks. | *physically simulated eddy currents splitting around submerged creek rocks* | brook.cpp / river.py / Willow Run & Fernwater V2 water flow |
| **18** | **Navier-Stokes Incompressible Fluid** | `du/dt + (u.nabla)u = -nabla(p)/rho + nu*nabla^2(u) + f, nabla.u = 0` | Semi-Lagrangian advection + Jacobi/Multigrid pressure Poisson projection. | *realistic swirling water vortices, turbulent smoke plumes, pouring fluid* | Colab/Kaggle fluid bakes & smoke trails |
| **19** | **FLIP / PIC Hybrid Particle-Grid Fluids** | `v_p^{n+1} = (1-alpha)*v_grid + alpha*(v_p^n + v_grid - v_grid_old)` | Blends 95% FLIP (low-dissipation splashes) with 5% PIC (numerical stability). | *crashing alpine waterfall spray, high-energy breaking creek splashes* | Alpine waterfall & rain tire roostertails |
| **20** | **Schlick Fresnel Approximation** | `F(theta) = F0 + (1 - F0)*(1 - cos(theta))^5, F0_water = 0.02037` | Water is transparent looking straight down and mirror-reflective at grazing angles. | *grazing-angle mirror water reflections transitioning into crystal-clear riverbeds* | brook_v2.js & wet rain-slick tarmac reflections |
| **21** | **Beer-Lambert Depth Absorption** | `T(d) = exp(-sigma_a * d), sigma_a(RGB) ~ (1.85, 0.82, 0.64) m^-1` | Red wavelengths attenuate fastest underwater, shifting deeper pools emerald/turquoise. | *physically attenuated turquoise depth gradient, crystal shallows to deep jade* | brook_v2.js creek clarity & abyssal ocean shader |
| **22** | **Refracted Underwater Caustics (Jacobian)** | `I_caustic = I_0 * \|det(dP_bed / dP_surface)\|^-1` | Dual-layer advected cellular refraction focusing sunlight onto submerged pebbles & fish. | *shimmering dancing sun caustics rippling across river stones and brook trout* | brook_v2.js midday creek & tropical reef floors |
| **23** | **Flow-Map Staggered Phase Advection** | `C = mix(T(uv - v*p0), T(uv - v*p1), \|2*p0 - 1\|), p1 = fract(p0 + 0.5)` | Two 180-deg out-of-phase UV stretches eliminate texture distortion buildup forever. | *seamless perpetual flowing stream ripples around boulders with zero loop pop* | brook.js & brook_v2.js micro-ripple field |
| **24** | **Capillary Wave Dispersion** | `w^2 = g*k + (gamma/rho)*k^3, gamma_water = 0.0728 N/m` | Short (<1.7cm) surface-tension ripples travel faster than gravity-only waves. | *fine glittering surface-tension ripples and raindrop concentric ring interference* | Windshield rain & calm forest pool edges |
| **25** | **Snell's Law Screen-Space Refraction** | `n1 * sin(theta1) = n2 * sin(theta2), eta_air_water = 1.0 / 1.333` | Offset bedImage UV by view-space water normal scaled by linearized depth; reject above-water samples. | *physically refracted submerged trout and river stones bending beneath moving ripples* | brook_v2.js underwater fish & pebble refraction |
| **26** | **Aeration & Shear-Wake Foam Accumulation** | `foam = smoothstep(t0, t1, vorticity + \|div(u)\| + k*\|u\|) * highFreqNoise` | White aerated bubbles concentrate in high-shear wakes behind boulders & waterfalls. | *lacy white aerated foam trains trailing downstream behind mossy boulders* | foam.js & brook_v2.js creek wake foam |
| **27** | **Smoothed Particle Hydrodynamics (SPH)** | `A(r) = sum_j m_j * (A_j / rho_j) * W(\|r - r_j\|, h)` | Meshless Lagrangian fluid kernel ideal for pouring viscous honey, magma, or oobleck. | *cohesive splashing droplets, viscous glowing magma rivers, meshless fluid streams* | Volcanic magma & non-Newtonian fluid presets |
| **28** | **Non-Newtonian Herschel-Bulkley Rheology** | `tau = tau_0 + K * (du/dy)^n  (n > 1 shear-thickening; n < 1 shear-thinning)` | Apparent viscosity rises sharply under high impact strain (oobleck) or drops (lava/paint). | *shear-thickening iridescent oobleck waves that solidify on bass beats* | biomes_and_physics.json non_newtonian_oobleck_river |

## 3. Atmosphere, Volumetrics & Sky

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **29** | **Rayleigh Atmospheric Scattering** | `beta_R(lambda) = (8*pi^3*(n^2-1)^2)/(3*N*lambda^4) propto lambda^-4, P_R = 3/(16*pi)*(1+cos^2(theta))` | Shorter blue wavelengths scatter 5.5x more than red -> blue midday zenith, crimson sunset. | *physically accurate golden-hour twilight horizon grading into deep cobalt zenith* | Day-night cycle skies across Fernwater V2 & Racing |
| **30** | **Mie Aerosol Scattering (Henyey-Greenstein)** | `P_HG(theta,g) = (1 - g^2) / (4*pi*(1 + g^2 - 2*g*cos(theta))^(3/2)), g ~ 0.76..0.88` | Strong forward scattering creates luminous silver halos around sun, headlights & stadium lamps. | *luminous forward-scattered headlight cones cutting through midnight rain mist* | Suzuka Rain Night headlights & Low Beam sodium lamps |
| **31** | **Beer-Powder Volumetric Cloud Shading** | `E = exp(-sigma_t * d) * (1 - exp(-2 * sigma_t * d))` | Combines Beer attenuation with sugar-powder dark-edge multi-scattering for silver cloud linings. | *towering volumetric storm clouds with glowing silver-lined sunlit edges* | High-altitude skies & alpine snow pass |
| **32** | **Crepuscular Volumetric God Rays** | `L_shaft = sum_{i=0}^{N} T_i * V_shadow(x_i) * P_HG(theta,g) * sigma_s * ds` | Raymarch along view ray sampling shadow map with blue-noise jittered start offset. | *golden volumetric sunbeams piercing mossy forest canopy mist at dawn* | Fernwater V2 dawn mist & forest glades |
| **33** | **Exponential Height Fog** | `f = 1 - exp(-b * d * (exp(-h*y0) - exp(-h*y1)) / (h*(y1-y0)))` | Concentrates dense mist down in creek valleys while keeping mountain tops crisp. | *low-lying valley ground fog hugging creek banks and raceway tarmac* | Fernwater V2 dawn fog & Spa-Ardenne mist |
| **34** | **Froxel Volumetric Lighting Grid** | `3D frustum-aligned voxel grid (160x90x64) integrating in-scattered light & transmittance` | Real-time GPU volumetric fog lit by dozens of moving streetlights and car headlights. | *real-time volumetric headlight beams and glowing sodium tunnel haze* | Next-gen night drive & rain-track racing |
| **35** | **Nishita Physical Sky Dome** | `Dual-layer Rayleigh (H_R=8km) + Mie (H_M=1.2km) + Ozone absorption optical depth` | Precompute transmittance & multi-scattering LUTs for exact 24-hour sun/moon sky color. | *physically grounded 24-hour dawn-midday-dusk-moonlight atmospheric dome* | 24-hour outdoor Hour Editions |
| **36** | **Blackbody Radiation Spectrum (Planck)** | `B(lambda,T) = (2*h*c^2/lambda^5) / (exp(h*c/(lambda*k_B*T)) - 1)` | Maps temperature (1000K cherry red -> 2500K orange -> 6500K white -> 12000K blue) for fire & brakes. | *incandescent glowing carbon brake rotors, realistic blackbody flame cores & exhaust pops* | Volcanic forge & racing brake-disc glow |
| **37** | **Aerial Perspective Desaturation** | `L_final = L_surface * T(d) + L_inscatter * (1 - T(d))` | Distant mountains shift smoothly toward horizon sky luminance, giving instant scale. | *atmospheric blue-violet mountain depth planes fading naturally into mist* | Monza/Spa distant ridges & alpine landscapes |
| **38** | **Dual-Lobe Phase Function (Clouds/Fog)** | `P(theta) = w*P_HG(theta, +0.8) + (1-w)*P_HG(theta, -0.3)` | Captures both bright forward solar glare and subtle backward glory/opposition surge. | *soft backlit mountain mist with subtle silver halo around direct sunlight* | Volumetric haze & Lightwell comparison |
| **39** | **Rain Streak Velocity-Aligned Billboards** | `L_streak = v_rel * t_shutter, v_rel = v_rain - v_cam` | Stretch camera-facing rain quads along relative velocity vector; brighten near light sources. | *diagonal wind-whipped rain streaks glittering through stadium floodlights* | Suzuka Rain Night & Rain Glass |
| **40** | **Aurora Borealis Curtain Raymarch** | `I = int sin-warped vertical ribbon(x,z) * exp(-h/H_color) * altitudeGradient(green->violet)` | Evaluates layered oxygen (557nm emerald) and nitrogen (427nm violet) emission curtains. | *shimmering emerald-and-violet aurora curtains reflecting over snowy alpine lakes* | Mountain snow night & galaxy explorer |

## 4. PBR Materials & Microfacet BRDF

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **41** | **Cook-Torrance Microfacet Specular BRDF** | `f_s(l,v) = (D(h) * G(l,v,h) * F(v,h)) / (4 * (n.l) * (n.v))` | Energy-conserving physical specular backbone of Three.js MeshStandardMaterial & MeshPhysicalMaterial. | *physically based metallic clearcoat paint, crisp specular reflections, accurate Fresnel* | All Three.js vehicles, tracks & props |
| **42** | **GGX / Trowbridge-Reitz NDF** | `D_GGX(h) = alpha^2 / (pi * ((n.h)^2 * (alpha^2 - 1) + 1)^2), alpha = roughness^2` | Long specular tail reproduces authentic glossy car clearcoat & wet asphalt halos. | *long-tail GGX specular highlights stretching down rain-soaked midnight tarmac* | Wet asphalt & metallic car bodies |
| **43** | **Height-Correlated Smith Geometry Term** | `G2(l,v) = 1 / (1 + Lambda(l) + Lambda(v)), Lambda(x) = (-1 + sqrt(1 + alpha^2*tan^2(theta)))/2` | Accounts for microfacet shadowing & masking correlation; prevents grazing-edge brightening. | *accurate grazing-angle metallic sheen without artificial white rim halos* | Embossed metallic license plates & alloy rims |
| **44** | **Dual-Lobe Automotive Clearcoat** | `f_coat = f_base * (1 - F_coat) + D_coat * G_coat * F_coat / (4*ndl*ndv)` | Low-roughness dielectric lacquer over metallic flake basecoat reproduces Ferrari/BMW paint. | *deep candy-apple Rosso Corsa automotive clearcoat over metallic base paint* | race_engine.js Ferrari/NASCAR & vehicle.js BMW M4 |
| **45** | **Anisotropic GGX (Brushed Metal / Carbon)** | `D_aniso(h) = 1 / (pi * ax * ay * ((h.t/ax)^2 + (h.b/ay)^2 + (h.n)^2)^2)` | Elongated specular highlights perpendicular to brushed aluminum or twill carbon weave. | *anisotropic brushed aluminum license plate surround, woven twill carbon-fiber wing* | plate_gen.js metallic trim & GT3 aero parts |
| **46** | **Wetness Porosity Darkening** | `albedo_wet = pow(albedo_dry, mix(1.0, 2.2, porosity*wet)); rough = mix(rough, 0.08, wet)` | Water fills surface pores, increasing internal light absorption (darker) while smoothing microfacets. | *darkened wet creekside rocks and rain-soaked asphalt turning mirror-glossy at waterlines* | glen_v2.js waterline rock shader & wet tracks |
| **47** | **Subsurface Scattering (Burley / Wrap)** | `L_sss = (k_t * max(0, dot(-L, V) + wrap)^p + wrapDiffuse) * thickness * scatterCol` | Simulates sunlight transmitting through backlit fern fronds, snow drifts, and candle wax. | *luminous backlit emerald fern fronds glowing warmly against low golden-hour sun* | Fernwater V2 foliage & mountain snow pass |
| **48** | **Thin-Film Iridescence (Airy Interference)** | `delta = 2 * n_film * d * cos(theta_t); constructive interference at delta = m * lambda` | Phase shift across nanometers-thin oxide/oil film creates rainbow soap bubbles & heat-blued titanium. | *heat-blued titanium exhaust tips, iridescent oil slicks on wet pit-lane asphalt* | Exhaust pipes, soap bubbles, ferrofluid & oobleck |
| **49** | **Sobel Height-to-Normal Tangent Map** | `N = normalize(vec3(-dH/dx * strength, -dH/dy * strength, 1.0))` | Computes crisp tangent-space embossed bevel normals directly from high-DPI Canvas heightmaps. | *crisp stamped aluminum license plate characters catching raking streetlamp highlights* | plate_gen.js embossed JP/US/EU plates |
| **50** | **Parallax Occlusion Mapping (POM)** | `Raymarch heightfield along tangent view ray + binary refinement; offset UVs & self-shadow` | True silhouette-interior depth on cobblestones, gravel pebbles & tire tread without extra triangles. | *deep tactile river pebbles and textured asphalt aggregate with self-shadowed crevices* | Riverbed gravel & close-up track tarmac |
| **51** | **Triplanar World-Space Texture Mapping** | `C = w_x*T(p.yz) + w_y*T(p.xz) + w_z*T(p.xy), w = normalize(\|N\|^sharpness)` | Eliminates UV stretching completely on steep vertical canyon cliffs and fractured terrain. | *stretch-free mossy vertical canyon cliffs and sculpted basalt overhangs* | Alpine waterfalls & volcanic cliffs |
| **52** | **Charlie Sheen BRDF (Velvet / Peach Fuzz)** | `D_charlie(h) = (2 + 1/r) * sin(theta)^(1/r) / (2*pi)` | Grazing-angle microfiber backscattering for moss fuzz, Alcantara steering wheels & snow dust. | *soft grazing-angle velvety forest moss and matte Alcantara race cockpit dash* | Cabin interiors & mossy glen boulders |
| **53** | **Burley / Disney Diffuse Retro-Reflection** | `F_D90 = 0.5 + 2 * rough * (l.h)^2; f_d = (albedo/pi)*(1+(F_D90-1)*(1-ndl)^5)*(1+(F_D90-1)*(1-ndv)^5)` | Replaces flat Lambert with realistic rough-surface retro-reflection on concrete & dry soil. | *tactile chalky dry concrete grandstands and dusty gravel traps* | Track concrete barriers & forest soil |
| **54** | **Micro-Flake Metallic Sparkle (Stochastic)** | `Voronoi cell random normal perturbation per metallic flake pixel -> glint when dot(H, N_flake) > 0.998` | Creates sparkling automotive metallic flake paint & glittering snow crystals as camera moves. | *sparkling metallic flake car clearcoat and glittering backlit fresh mountain snow* | BMW M4 / Ferrari paint & snow pass |

## 5. Ray Tracing & Global Illumination

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **55** | **Kajiya Rendering Equation** | `L_o(x,w_o) = L_e(x,w_o) + int_Omega f_r(x,w_i,w_o) * L_i(x,w_i) * (n.w_i) dw_i` | Fundamental integral of light transport solved stochastically by Monte Carlo path tracing. | *physically unbiased global illumination, multi-bounce color bleeding, soft penumbras* | Blender Cycles offline benchmarks & neural surrogates |
| **56** | **Multiple Importance Sampling (MIS Balance)** | `w_i(x) = (n_i * p_i(x)) / sum_j (n_j * p_j(x))` | Combines BRDF sampling + direct light sampling to crush path-tracing firefly variance. | *noise-free glossy reflections of small intense stadium lights and neon tubes* | Cycles & GPU path tracer renders |
| **57** | **BVH with Surface Area Heuristic (SAH)** | `Cost(A,B) = C_trav + (SA(A)/SA(P))*N_A*C_isect + (SA(B)/SA(P))*N_B*C_isect` | O(log N) ray-triangle acceleration structure minimizing expected ray-box intersections. | *real-time million-triangle raytraced automotive geometry* | Colab GPU OptiX / Cycles / custom RT kernels |
| **58** | **Parallax-Corrected Local Cubemaps** | `t = min((B_max - P)/R, (B_min - P)/R); R_corr = (P + R*t_hit) - P_probe` | Projects reflection ray onto tunnel/garage bounding box so car reflections move accurately. | *accurate moving tunnel lights gliding smoothly across curved car hood and windshield* | film.js lines 43-60 reflections() on BMW M4! |
| **59** | **Screen-Space Reflections (SSR Hi-Z)** | `Hierarchical depth-mip raymarch in screen space; fallback to env cubemap at edges` | Crisp contact-hardening reflections on wet city tarmac and glossy pit-lane puddles. | *razor-sharp wet tarmac mirror reflections stretching taillights into glowing streaks* | tarmac.js & rain-slick night circuits |
| **60** | **Planar Mirror Reflection Pass** | `Camera_mirror = reflect(Camera, WaterPlane); gl_ClipPlane rejects underwater geometry` | Exact artifact-free mirror reflection of trees, sky & glowing spores on creek surface. | *crystal-clear inverted reflection of bending ferns and fireflies on stream water* | brook_v2.js skyline mirror render target |
| **61** | **Percentage-Closer Soft Shadows (PCSS)** | `w_penumbra = (d_receiver - d_blocker) * w_light / d_blocker` | Blocker search widens shadow blur naturally with distance from caster (contact-hard shadows). | *crisp contact shadows beneath tires softening naturally into gentle ambient penumbras* | Race cars & creekside ferns |
| **62** | **Cascaded Shadow Maps (CSM)** | `Split frustum z_i = lambda*n*(f/n)^(i/N) + (1-lambda)*(n + (i/N)*(f-n))` | Allocates high texel density near camera and wider coverage down long race straights. | *artifact-free crisp shadows from bumper close-ups all the way to distant grandstands* | Long-sightline racing circuits |
| **63** | **Horizon-Based Ambient Occlusion (HBAO+)** | `AO = 1 - (1/N) * sum_theta (sin(h(theta)) - sin(t(theta))) * W(r)` | Integrates horizon elevation angles around screen-space depth buffer to ground crevices. | *rich grounded contact occlusion under diffusers, rock overhangs, and fern bases* | Post-process realism pass |
| **64** | **ReSTIR DI / GI (Reservoir Sampling)** | `Weighted Reservoir Sampling streams spatial + temporal light candidates in O(1) per pixel` | Enables real-time raytraced shadows from 10,000+ city streetlights and glowing spores. | *real-time multi-thousand-light night city illumination with soft glossy shadows* | Colab GPU neural/RT research track |
| **65** | **Spherical Harmonics Irradiance (L2, 9 coeffs)** | `E(n) = sum_{l=0}^2 sum_{m=-l}^l A_l * L_lm * Y_lm(n)` | Compresses full HDR dome diffuse ambient lighting into 9 RGB vectors evaluated in 15 ALU ops. | *smooth real-time ambient sky bounce adapting continuously across 24-hour cycles* | Fast dynamic sky GI in WebGL2 |
| **66** | **Sphere Tracing (SDF Raymarching)** | `t_{k+1} = t_k + sdf(ro + rd * t_k), terminate when \|sdf\| < eps or t > t_max` | Renders infinite procedural fractals, nebulae, and morphing liquid worlds in pure fragment GLSL. | *infinite procedural galaxy caves, surreal fractal architecture, smooth liquid sculpture* | Space galaxy & alternate-physics shaders |

## 6. Camera Optics & Color Grading

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **67** | **ACES Filmic Tone Mapping** | `f(x) = (x*(2.51*x + 0.03)) / (x*(2.43*x + 0.59) + 0.14)` | Graceful highlight roll-off & cinema-like high-intensity desaturation (headlights/flames turn creamy white). | *filmic cinema dynamic range, luminous headlights with smooth highlight roll-off* | renderer.toneMapping across all Night Relay scenes |
| **68** | **AgX Color Transform (Blender 4/5)** | `Inset matrix rotates primaries inward before sigmoid curve -> eliminates neon hue skew` | Prevents saturated red Ferrari taillights & neon cyan bioluminescence from clipping to ugly yellow. | *true-to-life rich crimson taillights and glowing cyan bioluminescence with zero hue clip* | Next-gen color pipeline upgrade |
| **69** | **180-Degree Shutter Motion Blur (Sub-Frame)** | `I(x) = (1/K) * sum_{k=0}^{K-1} Render(t + ((k+0.5)/K - 0.5) * shutter / fps)` | Temporal supersampling integrates true curved wheel rotation & rapid camera pans with zero ghosting. | *silky 180-degree cinema shutter motion blur streaking spinning wheels and passing barriers* | film.js multi-sample exposure loop & lens.js |
| **70** | **Physically Based Circle of Confusion (DoF)** | `CoC = \|f^2 / (N*(S1 - f)) * (S2 - S1) / S2\|` | Aperture f-stop (N) and focal length (f) govern shallow foreground/background bokeh discs. | *cinematic 50mm f/1.8 shallow depth of field with creamy hexagonal taillight bokeh* | lens.js develop pass & telephoto trackside cam |
| **71** | **Dual-Kawase Multi-Mip Bloom** | `Downsample chain (5-tap cross) + Upsample chain (8-tap tent) weighted by thresholded HDR luminance` | Wide energy-conserving glow around headlights, brakes & bioluminescent spores at tiny GPU cost. | *velvety atmospheric bloom halos around headlights, dashboard dials, and glowing spores* | lens.js & Fernwater V2 night bloom |
| **72** | **Anamorphic Horizontal Streak Flare** | `Directional 1D horizontal blur of HDR highlights (> 2.5) tinted cool cyan/amber` | Classic Panavision cinema horizontal blue lens streaks across night headlights. | *subtle anamorphic cyan-blue horizontal streak flares from oncoming midnight headlights* | Low Beam & night racing broadcast polish |
| **73** | **Lateral Chromatic Aberration** | `uv_c = (uv - 0.5) * (1 + k_c * r^2) + 0.5, k_R > k_G > k_B` | Subtle radially increasing RGB channel dispersion at outer lens edges (< 1.5 px). | *subtle vintage cinema glass chromatic fringing at frame periphery* | VHS / Tape Club & Interstate dashcam optics |
| **74** | **Film Halation (Red-Orange Backscatter)** | `Red-channel wide Gaussian bleed around ultra-bright specular edges (emulsion reflection)` | Signature analog 35mm Kodak Vision3 red-amber halo around neon signs and streetlights. | *authentic 35mm film halation softly glowing warm red around bright night lamps* | Analog night drives & Tape Club |
| **75** | **3D Trilinear Color Grading LUT (33^3)** | `C_out = tex3D(LUT, clamp(C_in, 0, 1) * (32/33) + 0.5/33)` | Applies arbitrary cinema colorist film stocks (Teal-Orange, Fujifilm Eterna, Bleach Bypass) in 1 tap. | *cinematic Fujifilm Eterna twilight color grade, deep slate shadows, warm amber highlights* | Post-processing look packs |
| **76** | **Photographic Film Grain (Luminance-Weighted)** | `grain = noise(uv, frame) * sigma * 4 * Y * (1 - Y)  (peaks in midtones, quiet in blacks/whites)` | Matches real silver-halide emulsion grain distribution rather than ugly uniform digital static. | *fine organic 35mm midtone film grain adding tactile photorealistic texture* | lens.js develop pass |
| **77** | **Natural Cosine-Fourth Lens Vignette** | `V(theta) = cos^4(theta) approx (1 - k * r^2)^2` | Optically authentic corner falloff guiding viewer eye toward apex/center subject. | *subtle optical telephoto corner falloff framing the racing apex cleanly* | All camera lenses |
| **78** | **White Balance Bradford Chromatic Adaptation** | `LMS_dst = diag(L_w2/L_w1, M_w2/M_w1, S_w2/S_w1) * M_Bradford * XYZ` | Shifts scene smoothly between warm 3200K sodium tunnels, 5600K daylight, and 8500K moonlight. | *calibrated cinema white balance transitioning from warm amber dusk to cool moonlit indigo* | glen_v2.js day-night WB curves |

## 7. Foliage & Alternate Physics

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **79** | **Pivot-Baked Hierarchical Wind Bending** | `dx = amp * (h/H)^p * (sin(k.p - w*t) + a2*cos(k2.p + w2*t)); dy = -0.5 * \|dx\|^2 / H` | Preserves frond arc length via vertical pullback while layering macro gusts + high-freq leaf flutter. | *natural multi-frequency forest gusts bending fern fronds without rubbery stretching* | glen_v2.js fern & creekside grass vertex shader! |
| **80** | **Extended Position-Based Dynamics (XPBD)** | `delta_lambda = (-C(x) - alpha_tilde*lambda) / (grad_C * M^-1 * grad_C^T + alpha_tilde)` | Unconditionally stable, timestep-independent unified solver for cloth, soft bodies & elastic ropes. | *physically stable fluttering race flags, soft bouncy silicone spheres, hanging cables* | biomes_and_physics.json hyper_elastic_rubber_world |
| **81** | **Neo-Hookean Hyperelasticity (FEM)** | `Psi(F) = (mu/2)*(I_1 - 3) - mu*ln(J) + (lambda/2)*(ln(J))^2, J = det(F)` | Exact nonlinear volume-preserving stress-strain law for large squishy rubber deformations. | *squash-and-stretch glossy hyper-elastic silicone worlds preserving volume under high-G bounce* | Alternate-physics elasticity worlds (S05 #10) |
| **82** | **Voronoi Brittle Rigid-Body Fracture** | `Cell_i = {x : \|x - s_i\| <= \|x - s_j\|}; split mesh when von Mises stress > sigma_yield` | Pre-fractures high-hardness ceramic/glass/stone monoliths into interlocking convex hull shards. | *crisp high-hardness porcelain & obsidian fracture shattering into razor-edged geometric shards* | biomes_and_physics.json ceramic_rigid_fracture |
| **83** | **Verlet Integration (Ropes, Chains & Foliage)** | `x_{n+1} = 2*x_n - x_{n-1} + a_n * dt^2  (symplectic energy-conserving step)` | Zero velocity storage needed; constraint relaxation trivially enforces inextensible vines & flags. | *gracefully swaying hanging moss vines and fluttering checkered race banners* | Fernwater hanging vines & track flags |
| **84** | **Pacejka Magic Formula Tire Model** | `F_y(alpha) = D * sin(C * arctan(B*alpha - E*(B*alpha - arctan(B*alpha))))` | Models peak lateral grip, progressive slip-angle saturation, and dramatic oversteer breakaway. | *authentic drift slip-angle dynamics, realistic cornering tire heat & screech threshold* | race_engine.js & Tape Club drift physics |
| **85** | **Aerodynamic Slipstream & Downforce** | `F_down = 0.5 * rho * C_L * A * v^2; C_D_draft = C_D * (1 - 0.38 * exp(-d/14m))` | Trailing car within 18m cuts drag up to 38% for slingshot Daytona/Monza drafting overtakes. | *high-speed 200 MPH NASCAR pack drafting and slingshot Monza slipstream overtakes* | race_engine.js AI drafting & overtake logic |
| **86** | **Ferrofluid Rosensweig Instability** | `h(x,y) = A * sum_{k=1}^3 cos(q_k . r) when B > B_crit (hexagonal magnetic spike lattice)` | Liquid chrome spikes erupt synchronously with sub-bass amplitude when magnetic flux exceeds threshold. | *obsidian liquid-chrome ferrofluid spikes pulsing rhythmically in hexagonal magnetic lattices* | biomes_and_physics.json ferrofluid_magnetic_dunes |
| **87** | **Spring-Damper Vehicle Suspension** | `F_susp = -k_s * (x - x_0) - c_d * v_x; roll = (m * a_lat * h_cg) / K_roll` | Drives realistic nose-dive under hard braking, squat on acceleration, and body roll through apexes. | *visible chassis squat under throttle and heavy brake-zone nose dive over apex kerbs* | race_engine.js & vehicle.js chassis motion |
| **88** | **Boids / Flocking & Schooling Fish AI** | `a = w_sep*F_separation + w_ali*F_alignment + w_coh*F_cohesion + w_flow*v_river` | Natural schooling behavior combined with sinusoidal S-curve swimming undulation along splines. | *agile brook trout darting naturally along creek currents with realistic tail-fin wag* | glen_v2.js swimming creek fish |
| **89** | **Low-Gravity Ballistic Mechanics (0.16g)** | `y(t) = y_0 + v_0y*t - 0.5*g_moon*t^2, g_moon = 1.62 m/s^2, drag -> 0` | Elongated floating suspension arcs and clean ballistic dust plumes with zero atmospheric hang. | *slow-motion lunar low-gravity drifts throwing clean parabolic regolith arcs under stark sunlight* | biomes_and_physics.json lunar_low_g_016g |
| **90** | **Material Point Method (MPM Snow & Mud)** | `Hybrid Lagrangian particles + Eulerian background grid with Drucker-Prager plasticity yield` | Captures clumping wet snow tracks, tire ruts in mud, and elastic-plastic deformation seamlessly. | *deep fresh snow tracks carved by spinning rally tires with flying powder spray* | Mountain snow pass & rally biomes |

## 8. Neural Rendering & Models-as-Shaders

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **91** | **SIREN (Sinusoidal Representation Networks)** | `phi_l(x) = sin(omega_0 * (W_l * x + b_l)), omega_0 ~ 30` | Tiny 3-layer MLP (~20 KB weights) encodes continuous infinite-res normal/albedo/SDF textures & exact derivatives! | *continuous neural procedural texture model with infinite zoom sharpness and exact analytic normals* | Colab GPU texture-as-model -> GLSL uniform MLP export |
| **92** | **Instant-NGP Multiresolution Hash Encoding** | `h(x) = (XOR_{i=1}^d x_i * pi_i) mod T; concat multi-level learned feature vectors -> tiny 2-layer MLP` | Trains neural radiance or material fields in < 30 seconds on Colab T4/L4 GPU. | *ultra-fast neural scene reconstruction & learned neural environment reflections* | Colab CLI neural field training |
| **93** | **3D Gaussian Splatting (3DGS)** | `G(x) = exp(-0.5*(x-mu)^T * Sigma^-1 * (x-mu)), Sigma = R*S*S^T*R^T; alpha-blend front-to-back` | Real-time 100+ FPS photorealistic view synthesis of real scanned creeks, tracks, and cars. | *photorealistic real-world 3D Gaussian splat creek banks & scanned hero vehicles* | Neural-Scene-Lab & WebGL2 splat integration |
| **94** | **NeRF Volumetric Rendering Integral** | `C(r) = sum_i T_i * (1 - exp(-sigma_i * delta_i)) * c_i, T_i = exp(-sum_{j<i} sigma_j*delta_j)` | Differentiable ray integration enabling neural view synthesis and learned volumetric mist. | *view-dependent neural reflections and learned volumetric haze fields* | Neural-Scene-Lab Lightwell haze surrogate |
| **95** | **Neural Material / BRDF Compression (NTC)** | `Encode 4K PBR stacks (Albedo+Normal+Rough+Height) into 2-4 bits/texel learned latent grid + tiny MLP` | Decompresses multi-channel PBR maps inside fragment shader at 8x lower VRAM footprint. | *ultra-high-resolution learned neural PBR basalt, wet asphalt, and mossy bark* | Neural-Scene-Lab Fieldglass basalt/copper/ice channels |
| **96** | **Neural Radiance Caching (NRC)** | `Online self-learning 4-layer MLP predicting multi-bounce indirect irradiance L_i(x, w, n, albedo)` | Replaces expensive 4-bounce path tracing with single-bounce + learned neural GI cache. | *real-time multi-bounce neural global illumination inside neon night tunnels* | Colab GPU raytracing-as-model pipeline |
| **97** | **Learned Shader Surrogate Distillation** | `Train compact 16-neuron residual MLP on 50K offline raytraced / LBM samples -> bake weights into GLSL mat4!` | Runs a learned neural shader directly in WebGL2 at 60 FPS with zero runtime Python dependency! | *distilled neural lighting & wet-reflection micromodel executing natively inside Three.js GLSL* | Direct bridge from Colab/Kaggle -> Three.js WebGL2 |
| **98** | **Latent Diffusion Models (LDM / SDXL / Flux)** | `z_{t-1} = (z_t - sigma_t * eps_theta(z_t, t, c)) / alpha_t; x = Decoder(z_0)` | Generates seamless 4K tileable PBR textures, album sleeves, HDR sky domes & manga panels. | *bespoke seamless PBR textures, high-contrast ink manga panels, bespoke album artwork* | Contact/Vespera cover art & Colab batch textures |
| **99** | **ControlNet Structural Conditioning** | `y_c = F(x; Theta) + Z(F(x + Z(c; Theta_z1); Theta_c); Theta_z2)  (zero-conv locked copy)` | Locks exact Three.js depth, normal & Canny edge passes while restyling frames with diffusion. | *depth-and-normal-locked diffusion restyling of 3D car drives into anime or hyperreal cinema* | Colab GPU stylized video-to-video pipeline |
| **100** | **Diffusion Transformer (DiT) Video Generation** | `Patchify spacetime latent (T,H,W,C) -> AdaLN-Zero Transformer blocks conditioned on timestep & prompt` | Global spacetime self-attention preserves temporal consistency across camera motion. | *temporally coherent generative atmospheric b-roll and seamless sky loops* | Colab/Kaggle reference style exploration |
| **101** | **Differentiable Rendering (Inverse Graphics)** | `theta* = argmin_theta L(Render_diff(mesh, mat(theta), light), I_target)` | Optimizes shader roughness, clearcoat, fog density & sun color directly against real 4K footage! | *auto-calibrated photorealistic shader parameters matched mathematically to 4K reference video* | Neural-Scene-Lab iterate.mjs + phonk-studio calibration |
| **102** | **Neural Super-Resolution & Temporal AA** | `I_hi(t) = Net(I_lo(t), MotionVectors(t), Depth(t), Warp(I_hi(t-1)))` | Renders complex scenes at 720p/1080p and reconstructs crisp 4K detail with sharp plate text. | *razor-sharp 4K upscaled rendering preserving crisp typography and fine fern blades* | Fast 4K Hour Edition upscaling on Colab GPU |
| **103** | **Self-Learning Evolutionary Material Search** | `Archive elite recipes -> mutate shader params -> score multi-frame metrics -> promote if delta > 0.01` | Deterministic SQLite-backed autonomous visual polish loop with replay hash verification. | *self-improving procedural shaders continuously converging toward cinema exposure & contrast* | Directly lifted from ~/Neural-Scene-Lab/iterate.mjs! |
| **104** | **Fourier Feature Positional Encoding** | `gamma(p) = [sin(2*pi*B*p), cos(2*pi*B*p)], B ~ N(0, sigma^2)` | Overcomes MLP spectral bias so tiny coordinate nets learn sharp high-frequency text & water ripples. | *high-frequency neural coordinate textures capturing crisp micro-detail without blur* | Colab SIREN/MLP neural texture training |

## 9. Video-Game & Cinema Visual Styles

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **105** | **Photogrammetry Hyperrealism (UE5 Nanite/Lumen)** | `Scanned 4K albedo/normal/roughness + physical sky + calibrated exposure + real lens imperfections` | Never mix cartoon elements; ground every contact with wetness, micro-debris & optical DoF. | *photogrammetry scanned mossy boulders, crisp 4K PBR foliage, raw cinema documentary lighting* | Fernwater V2, Willow Run, Low Beam, Rain Glass |
| **106** | **Cel-Shaded Anime / Initial D Touge** | `band = floor(ndl * N) / N + Sobel(depth, normal) ink edge outlines + speed-line radial overlay` | Quantized 3-step shadow ramps + crisp dark ink contours + stylized tire-smoke ribbons. | *Initial D touge cel-shaded anime drift, crisp black ink outlines, dramatic sunset shadow bands* | biomes_and_physics.json cel_shaded_anime_drift |
| **107** | **Sumi-e / High-Contrast Ink Manga Noir** | `Luminance threshold + Halftone Ben-Day screen dots + single crimson/amber accent isolation` | Stark black-and-white ink brush strokes punctuated by beat-reactive glowing energy traces. | *stark high-contrast Japanese ink manga panels with pulsing crimson kinetic speed traces* | Vespera — 1 hour.mp4 aesthetic |
| **108** | **Retro Outrun / Synthwave Horizon** | `Perspective neon grid + striped solar disc + starfield Milky Way + warm amber analog cockpit dials` | Cohesive 1980s nocturnal highway aesthetic with glowing orange dash gauges & deep indigo cosmos. | *1980s midnight synthwave interstate, glowing amber analog speedometer, Andromeda night sky* | Interstate — 1 hour.mp4 |
| **109** | **VHS Analog Camcorder / 1990s Drift Tape** | `4:3 aspect + YIQ chroma subsampling blur + head-switching noise bar + handheld gyro jitter + OSD timestamp` | Separate chroma lowpass (Y sharp, I/Q blurred horizontally) + subtle tracking wobble. | *1996 4:3 Hi8 camcorder drift track footage, subtle chroma bleed, handheld motorsport zoom* | Tape Club planned 9th Hour Edition |
| **110** | **PS1 / Retro Low-Poly Affine Aesthetic** | `Snap clip-space vertices to 320x240 integer grid + 5-bit Bayer ordered color dithering` | Deliberate retro vertex wobble and crisp 15-bit ordered Bayer dither patterns. | *nostalgic PS1 midnight ridge-racer low-poly aesthetic with crisp ordered Bayer dithering* | Dedicated retro-gaming mix series |
| **111** | **Cyberpunk Neo-Noir Wet Rain** | `High-contrast teal/cyan & magenta/sodium key lights + mirror wet streets + volumetric steam vents` | Keep dark shadows deep (no milky lift) so neon puddles and brake lights pop cleanly. | *rain-drenched Tokyo neo-noir midnight expressway, mirror-wet asphalt, crisp neon reflections* | Night Relay / Low Beam / Suzuka Rain Night |
| **112** | **Bioluminescent Avatar / Studio Ghibli Nocturne** | `Cool moonlit cyan-indigo key + delicate emerald/gold biological glow accents reflecting on water` | Subtle pulsing moss veins & drifting warm fireflies emerging only after twilight. | *enchanted moonlit forest creek with subtle bioluminescent emerald moss and drifting golden fireflies* | Fernwater V2 Night phase |
| **113** | **Early-2000s Direct Flash Street Photography** | `Hard on-axis camera flash falloff (1/d^2) + crisp specular highlights + deep black night background` | Matches authentic underground rooftop JDM car meet snapshots. | *raw 2004 digital compact direct-flash rooftop car meet photography, harsh crisp flash reflection* | Contact — 1 hour.mp4 |
| **114** | **Isometric Miniature Tilt-Shift Diorama** | `Narrow vertical focus band (linear tilt-shift blur) + orthographic/telephoto 200mm compression + saturated grade` | Makes full race tracks or alpine waterfalls look like handcrafted living tabletop dioramas. | *telephoto tilt-shift miniature diorama of a glowing midnight raceway* | Alternate camera/style series |
| **115** | **Volumetric Sci-Fi Space Opera (Elite/No Man's Sky)** | `High-contrast starfield + lit planetary atmosphere limb + cockpit glass subtle reflection + warp dust` | Deep vacuum blacks contrasted against bright sunlit planetary rings and nebula dust. | *deep-space explorer cockpit gliding past ringed amber gas giants and volumetric star nebulae* | biomes_and_physics.json deep_space_galaxy_explorer |
| **116** | **Clean Broadcast Motorsport Television** | `High-legibility geometric sans/mono HUD + live timing tower + vector minimap + dynamic TV director cuts` | Strict visual hierarchy: dark 85% translucent panels, crisp color-coded telemetry, zero screen clutter. | *F1/NASCAR live TV broadcast graphics, crisp telemetry HUD, animated track minimap, telephoto apex pan* | racing/race_studio.html & Racing_HUD_Minimap_Proof.mp4 |

## 10. Audio-Reactive & Motorsport Craft

| # | Term | Governing Math / Equation | Shader / DSP Implementation Note | High-Signal Prompt Phrase | Phonk Studio Use Case |
|---:|---|---|---|---|---|
| **117** | **EBU R128 Integrated Loudness (LUFS)** | `L_K = -0.691 + 10 * log10(sum_c G_c * z_c) after K-weighting pre-filter & -70/-10 LU gating` | Two-pass FFmpeg loudnorm hits exact -14.0 LUFS streaming target with -1.0 dBTP headroom. | *mastered streaming-ready -14 LUFS punchy stereo audio with zero clipping* | music_engine/phonk_layers.py & race_audio.py |
| **118** | **TR-808 Inharmonic Cowbell Synthesis** | `x(t) = BP_Q(sign(sin(2*pi*f*t)) + sign(sin(2*pi*1.4815*f*t))) * (a*e^(-t/t1) + b*e^(-t/t2))` | Exact 540:800 Hz (~1.4815x) square-wave ratio through resonant bandpass gives authentic drift phonk bite. | *iconic metallic Memphis TR-808 drift cowbell melody with hypnotic Phrygian hook* | music_engine/phonk_layers.py Layer 2 |
| **119** | **Split-Band Distorted 808 Sub-Bass** | `y = LP_115(sin(phi(t))) + g * BP_{105..920}(tanh(drive * sin(phi(t)) + asym_bias))` | Preserves rock-solid mono fundamental sub while saturating upper harmonics to cut on laptop speakers. | *chest-rattling distorted 808 sub-bass with smooth portamento glides and tight mono low-end* | music_engine/phonk_layers.py Layer 1 |
| **120** | **Parallel Formant Vocal-Chop Synthesis** | `y(t) = sum_{k=1}^3 BP(saw(f0), F_k, Q=5.5) * A_k, F_k = vowel formant freqs (e.g. ah: 730/1090/2440 Hz)` | Generates rhythmic chopped Memphis-style vocal chants completely copyright-free in pure DSP. | *chopped rhythmic lo-fi tape vocal-formant chants layered behind dark phonk drums* | music_engine/phonk_layers.py Layer 4 |
| **121** | **Kick-Triggered Sidechain Ducking Envelope** | `g_sc(t) = 1 - depth * exp(-(t - t_kick) / tau_rel) with 3ms click-free attack ramp` | Carves space around every kick transient while imparting infectious rhythmic pump to pads & 808s. | *tight rhythmic sidechain pump breathing in lockstep with punchy trap kicks* | music_engine/phonk_layers.py Layer 5 master bus |
| **122** | **Mid/Side Frequency-Split Stereo Widening** | `M = (L+R)/2, S = width*(L-R)/2 for f > 120 Hz; S = 0 for f <= 120 Hz (mono sub lock)` | Creates expansive immersive headphones width without phase-cancelling sub-bass on club systems. | *expansive lush wide stereo soundstage anchored by razor-tight centered sub-bass* | music_engine/phonk_layers.py Layer 5 |
| **123** | **Spectral Flux Onset & Autocorrelation BPM** | `SF(t) = sum_k max(0, \|X(t,k)\| - \|X(t-1,k)\|); BPM = 60 * fps / argmax_lag Autocorr(SF)` | Extracts tempo, kick/hat density, and sub-bass envelope directly from reference tracks. | *reference-mirrored tempo, bass drive, and drum energy synced tightly to target groove* | music_engine/analyze_reference.py |
| **124** | **Flat-Plane vs Cross-Plane V8 Firing Synthesis** | `f_fire = (RPM/60)*4; Flat-plane Ferrari emphasizes 1x/1.5x/2x/3x; Cross-plane NASCAR adds 0.75x rumble` | Continuous phase-integrated additive harmonics keyed directly to frame-accurate car RPM telemetry. | *screaming 8,850 RPM flat-plane Ferrari V8 battling rumbling American NASCAR Cup V8 thunder* | racing/race_audio.py telemetry engine synth |
| **125** | **Doppler Pitch Shift & Stereo Pass Panning** | `f_obs = f_src * c / (c + v_rel); equal-power stereo pan = (cos(theta), sin(theta))` | Passing race cars sweep pitch down and pan seamlessly across stereo speakers during overtakes. | *visceral high-speed Doppler roar sweeping left-to-right during wheel-to-wheel overtakes* | racing/race_audio.py rival car pass |
| **126** | **Speed-Sensitive Dynamic Camera FOV** | `FOV(v) = FOV_base + clamp((v_mph - v_ref) * k, 0, 14 deg)` | Subtly widens perspective FOV down high-speed straights to amplify visceral sensation of 200 MPH. | *visceral speed-widening chase and bumper cameras surging down 200 MPH straights* | racing/race_engine.js chase & bumper cameras |

---

## 11. Colab CLI & Kaggle Neural-Texture / Raytracing-as-Model Blueprints

### A. Google Colab CLI GPU Workflows (`uvx --from google-colab-cli colab`)
Verified local config: [`~/.config/colab-cli/settings.json`](file://<HOME>/.config/colab-cli/settings.json).

1. **Blueprint 1 — SIREN Neural Texture-as-Model -> Native WebGL2 GLSL (`#06` / `#09`)**
   - **Concept:** Train a compact 3-layer periodic SIREN coordinate network (`[u, v] -> [R, G, B, Nx, Ny, Roughness]`, width `32`, `omega_0 = 30`, `< 24 KB` FP16 weights) on 4K scanned moss/pebble/asphalt/car-paint patches.
   - **WebGL2 Export:** Serialize weights into `mat4` uniform arrays and evaluate `sin(omega_0 * (W * x + b))` directly in Three.js `onBeforeCompile` — infinite zoom sharpness with zero tiling seams!
   - **Colab Command:**
     ```bash
     uvx --from google-colab-cli colab run --gpu T4 scripts/train_siren_texture.py \
       --input continuous/assets/dry_river_pebbles_diff_2k.jpg --export continuous/assets/siren_pebbles.json
     ```

2. **Blueprint 2 — Learned Raytracing / Reflection Surrogate Distillation (`#06` / `#09`)**
   - **Concept:** Render 50,000 physically unbiased ground-truth tunnel/rain reflection rays in Blender Cycles or PyTorch OptiX on Colab L4/A100 (`[car_station, view_dir, normal, roughness] -> RGB irradiance`). Distill a 2-layer Fourier-encoded MLP surrogate (like `~/Neural-Scene-Lab/effects/Open.html`'s *Lightwell* haze surrogate) to replace expensive real-time CubeCamera passes in `film.js`.
   - **Colab Command:**
     ```bash
     uvx --from google-colab-cli colab run --gpu L4 scripts/distill_reflection_surrogate.py --samples 50000
     ```

3. **Blueprint 3 — Depth + Normal ControlNet Stylized Diffusion & 4K Skybox Batch (`#06` / `#09`)**
   - **Concept:** Export exact depth + surface-normal passes from Three.js `stage.html`, condition SDXL/Flux + ControlNet on Colab T4/L4 to generate cohesive anime/ink-manga/hyperreal variants and seamless 360° HDRI sky domes for all new biomes in `racing/biomes_and_physics.json`.

### B. Kaggle Private Worker Kernels (`<YOUR_KAGGLE_USER>`)
Verified CLI: [`<WORKSPACE>/projects/agent-operations-blueprint-2026-11-14/.venv/bin/kaggle`](file://<WORKSPACE>/projects/agent-operations-blueprint-2026-11-14/.venv/bin/kaggle).
- **Proven Completed Kernels:** `windscreen-coverage-study-1227-4k`, `night-suites-synthesis-1227`, `willow-current-hour-1227`.
- **Ready Next Batch Kernels:**
  1. `<YOUR_KAGGLE_USER>/fernwater-v2-wind-turbulence-field-1227`: 60-min curl-noise wind + D2Q9 flow chunks for Fernwater V2.
  2. `<YOUR_KAGGLE_USER>/phonk-60min-multilayer-stems-1227`: Batch 60-minute `drift_phonk`, `night_chillstep`, and `rain_lofi` masters via `music_engine/phonk_layers.py`.
  3. `<YOUR_KAGGLE_USER>/neural-brdf-compress-1227`: T4 PyTorch neural PBR stack compression (8x smaller textures).

---

## 12. Cross-Project Unification Map

| Workspace | Verified Local Assets & Systems | Concrete Harvest / Unification Path into Phonk Studio |
|---|---|---|
| `<WORKSPACE>/Neural-Scene-Lab` | Open.html (Fieldglass basalt/copper/ice neural channels); effects/Open.html (Lightwell learned haze surrogate); reconstruction/tidal-rotor.glb (110-mesh animated GLB); iterate.mjs + runs/history.sqlite (deterministic evolutionary shader search) | Harvest iterate.mjs proxy scoring & deterministic replay harness to auto-tune Fernwater V2 & Racing lighting recipes; reuse Lightwell haze surrogate for midnight rain mist. |
| `<WORKSPACE>/projects/teleion-generation` | lab/sweep.mjs; lab/pipeline.mjs; catalog.json (99 KB); index.html | Feed linked vector contour fields into Vespera ink-manga visualizer & phonk neon overlay geometric emblems. |
| `<WORKSPACE>/projects/generation-research-2026-12-27` | repositories.json (33 KB curated OSS generative repos); index.html; experiment.py | Reference repository shortlist for Colab CLI GPU kernels (3DGS, SIREN, ControlNet, AudioCraft/DSP). |
| `<WORKSPACE>/projects/motion-lab-2026-11-08-studio` | Blender 5.2.2 LTS + Godot 4.7.2 + Panda3D runbooks; scenes/cinema_observatory/observatory.blend; refractor-instrument.glb; gallery.html | Reuse Blender Cycles offline reference shaders & observatory lighting rigs; cross-link screening galleries. |
| `<WORKSPACE>/projects/teleion-research` | Creative-lab.html; RUNBOOK.md; discovery/; bit_search.py | Feed public technical findings & rendering studies (strictly public-safe — never private data!) into future cinema studies. |
| `<WORKSPACE>/projects/game-rendering-lexicon` | build_lexicon.py; search.py | Directly sync GRAPHICS_SHADER_MATH_COMPENDIUM_120.json into the searchable rendering lexicon index. |
| `<WORKSPACE>/projects/phonk-studio` | cinema/continuous/ (7 verified 1h MP4s + plate_gen.js + brook_v2.js + interstate.js); music_engine/ (5-layer DSP + reference analyzer); racing/ (race_studio.html + 4 tracks + narrated HUD/minimap) | Central cinema production hub uniting procedural 3D, fluid sim, neural shaders, motorsport HUD, and multi-layer audio. |

---

## 13. Verified 1-Command Launchers

> Every 60-minute render launcher enforces a built-in **`>= 25 GiB` free SSD guardrail** before starting so the MacBook Air SSD can never fill up.

```bash
# 1. Interstate — 1 hour.mp4 (retro synthwave highway + verified 3600s interstate-bed.m4a)
<WORKSPACE>/projects/phonk-studio/cinema/.venv/bin/python \
  <WORKSPACE>/projects/phonk-studio/cinema/continuous/render_interstate_hour.py --full-hour

# 2. Fernwater V2 — 1 hour.mp4 (wind-bending ferns, fish, bioluminescence, 24h day-night cycle)
<WORKSPACE>/projects/phonk-studio/cinema/.venv/bin/python \
  <WORKSPACE>/projects/phonk-studio/cinema/continuous/render_fernwater_v2_hour.py --full-hour

# 3. Multi-Layer 60-Minute Music Masters (drift_phonk | night_chillstep | rain_lofi)
<WORKSPACE>/projects/phonk-studio/cinema/.venv/bin/python \
  <WORKSPACE>/projects/phonk-studio/music_engine/render_music_hour.py --preset drift_phonk

# 4. Narrated NASCAR / Ferrari 60-Minute Championship Broadcast
<WORKSPACE>/projects/phonk-studio/cinema/.venv/bin/python \
  <WORKSPACE>/projects/phonk-studio/racing/render_race_hour.py --track championship_4track
```

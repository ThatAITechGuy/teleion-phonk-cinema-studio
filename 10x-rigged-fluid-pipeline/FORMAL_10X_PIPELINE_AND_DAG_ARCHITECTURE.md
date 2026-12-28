# Teleion 10X Formalized Multi-Engine Production Pipeline, Rigging, Motion Learning & Rain-Fluid DAG (`v3.0`)

A unified, formalized, closed-loop production architecture bridging **FLUX / Photoreal Reference Grounding**, **Blender 5.3.1 Native Metal GPU Cycles Path-Tracing & Skeletal Armature Export**, **Three.js r185 60 FPS Live Rigged WebGL2**, **5-Stage Motion/Pivot/Joint Learning**, **Physical Rain & Shallow-Water Fluid Coupling**, **6-Node Anti-Cartoon Guarding DAG**, and **Compiled Rust + HumanLang Persistent Ratcheting**.

---

## 1. The Formal 10-Node Directed Production & Guarding DAG (`D01 → D10`)

```mermaid
flowchart LR
  D01["D01 Reference Grounding<br/>Real Photo / FLUX / Setpoints"] --> D02["D02 10X Geometry<br/>Smooth Beveled CAD + Scanned glTF"]
  D02 --> D03["D03 Rigging, Pivots & Joints<br/>28-Bone Mech + 18-Bone Quadruped"]
  D01 --> D04["D04 5-Stage Motion Learner<br/>DLS/Wishbone IK + Contact + LOVO"]
  D03 --> D04
  D04 --> D05["D05 Rain & Fluid Physics<br/>Weber Crowns + Hysteresis + Wake PDE"]
  D01 --> D06["D06 10-Ch Multi-Scale LookDev<br/>Macro/Meso/Micro + Curvature + Meniscus"]
  D05 --> D06
  D02 --> D07["D07 Dual-Engine Synthesis<br/>Blender 5.3 Cycles Metal + Three.js GLB"]
  D04 --> D07
  D05 --> D07
  D06 --> D07
  D07 --> D08["D08 Multi-Critic Guarding DAG<br/>Anti-Cartoon + AP-C08/C09 + Rig/Fluid"]
  D08 --> D09["D09 Rust HumanLang Ratchet<br/>forza-ratchet + JSONL Ledger"]
  D09 --> D10["D10 Showcase & Delivery<br/>Zero-TTS MP4 + Strict Sanitizer + Pages"]

  D08 -. "Prescriptive Mutation Feedback" .-> D04
  D08 -. "Fluid Coupling Retune" .-> D05
  D08 -. "Patina / Chroma / Flatness Fix" .-> D06
  D09 -. "Contract Failure Retry" .-> D07
```

Every forward edge is verified acyclic via `dag_engine.py` (`topological_sort()`), every output artifact is SHA-256 digested, and every promotion pass is recorded in an append-only ledger (`ledger/dag_execution_ledger.jsonl`) with **automatic rollback on regression**.

---

## 2. Advanced 5-Stage Multi-Step Motion, Rigging, Pivot & Joint-Torque Learning (`D04`)

Implemented in `motion_rig_learner.py` and verified across **both** a **28-bone articulated 4×4 Recon Chassis** (`rig_spec.json`) and an **18-bone biological *Vulpes vulpes* digitigrade limb**:

1. **Stage 1 — Causal Terrain & Kinematic Ingestion (`LOVO` Split):** Evaluates controllers on nominal creek bed roughness (`1.0×`) and strictly held-out rougher cobble terrain (`1.35×`) plus Leave-One-Gait-Out (`Walk / Trot / Gallop`) quadruped trajectories — zero lookahead leakage.
2. **Stage 2 — Pivot-Invariant Analytical + Damped Least-Squares (DLS) Jacobian IK:**
   - Mechanical double-wishbones solve exact circular-arc kinematics around fixed chassis clevis pivots (`0.000 mm` pivot drift) with strict box-projection onto `dof_deg`.
   - Quadruped 3-bone digitigrade hindlimbs solve `Δq = Jᵀ (J Jᵀ + λ²I)⁻¹ e` under anatomical hip/knee/hock limits (`0.246 mm` mean LOVO paw error, `0.000 mm` bone-length drift).
3. **Stage 3 — Spring-Damper Contact & Rolling No-Slip Solver:** 6× sub-stepped quarter-chassis Hooke+viscous contact equations (`m z̈ = -k Δz - c ż`) coupled with exact rolling wheel integration (`dθ = ds / r` → `0.000 mm` tire skate, `0.000 mm` ground penetration).
4. **Stage 4 — Coupled Secondary Mechanics & World-to-Bone-Local Conjugation:**
   - Wheel bump travel → upper/lower wishbone swing → **parallelogram upright counter-rotation (`-wishbone_deg`)** keeping tires dead-vertical with zero camber drift → coaxial hydraulic damper piston stroke → chassis pitch/roll → **gyro-stabilized optical gimbal horizon lock** → damped whip antenna follow-through.
   - **Critical Blender Bone-Roll Fix (`R_local = R_rest⁻¹ R_world R_rest`):** Converts exact world-axis hinge rotations into each PoseBone's local coordinate frame before keyframing, eliminating Blender's classic bone-local `+Y` axis roll distortion when exporting rigged `.glb` animations to Three.js!
5. **Stage 5 — 8-Pass Closed-Loop Ratchet Auto-Optimizer:** Mutates `(spring_k, damper_c, ik_lambda, gyro_gain, antenna_k, antenna_c)`, verifies monotonic gain on unseen rough terrain (`Pass 1 = 89.33 → Best = 98.77`), and proves automatic rollback on an over-stiff/under-damped regression probe.

---

## 3. Physical Rain, Droplet Adhesion & Coupled Shallow-Water Fluid Layer (`D05`)

Implemented in `rain_fluid_physics.py` and shared across both Blender Cycles Metal and Three.js WebGL2:

- **Atlas-Ulbrich Raindrop Terminal Velocity:** `v_t(d) = 9.65 - 10.3 exp(-0.6 d_mm)` (`m/s`).
- **Impact Weber Splash Criterion:** `We = ρ v² d / σ` (`σ = 0.0728 N/m`); high-energy drops (`We > 80`) emit concentric 3D splash crowns on the creek surface.
- **Furmidge Contact-Angle Hysteresis on Curved Wet Clearcoat (`θ_a = 92°, θ_r = 76°`):** Retention force `F_pin = (2/π) d σ (cos θ_r - cos θ_a)` cleanly separates pinned micro-beads (`48/160`) from gravity-sliding coalesced droplets leaving glistening wet streaks (`112/160`).
- **Coupled 2D Shallow-Water Wave PDE (`128×128` → `512×512` bicubic height/foam + normal maps):** Driven directly by the 4-wheel contact trajectories from `D04` + stochastic raindrop impacts, displacing both the 51K-tri Blender Cycles creek surface and the live Three.js WebGL2 custom water shader!

---

## 4. Iterative Pass 1 → Pass 3 Visual & Quantitative Ratchet Log

- **Pass 1 (Initial Blender 5.3 Cycles Metal):** Hero 3/4 scored `90.82/100 PASS`, while mandatory 3-macro inspection caught low-subdiv opaque splash droplets (`AP-C08` fail on Macro 2), soft pillow shading without CNC EdgeSplit, overly bright raw-aluminum armor, shallow `f/2.8` bokeh blur on macros, and bone-local axis wheel tilt.
- **Pass 2 (CNC EdgeSplit + Dark Weathered Gunmetal + `subdiv=3` Glass Spray + `f/8` Macros + `82,240` Hero / `530,230` Scene Tris):** Cleared `AP-C08/AP-C09` `4/4 PASS_RICH_ORGANIC_SURFACE` (`flat_risk 0.011–0.029`, `parallel_risk 0.000`), lifted Macro 2 by `+24.15` points, and isolated the Blender bone-local `+Y` axis vs world-axis hinge bug.
- **Pass 3 (Exact World-to-Bone-Local Conjugation `R_rest⁻¹ R_world R_rest` + Multi-Frequency Patina/Mud Weathering):** Snapped all 4 mud-terrain wheels dead-vertical with pure axial roll & parallelogram double-wishbone articulation, broke up smooth armor panels into weathered field patina, and synced the exact baked rigged `.glb` directly into `studio/RiggedFluidStudio.html`.

---

## 5. One-Command Reproducible Workflow

```bash
# 1. Verify unit tests (DAG acyclicity, zero-drift IK, rollback, Furmidge/Weber/PDE physics)
uv run --with numpy --with pillow python3 -m unittest discover -s tests -v

# 2. Run D04 (5-Stage Motion/Rig Learner) + D05 (Rain/Fluid PDE) + Rig/Fluid Critic
uv run --with numpy --with pillow python3 motion_rig_learner.py --out-dir output
uv run --with numpy --with pillow python3 rain_fluid_physics.py --motion-json output/learned_rig_motion.json --out-dir output
uv run --with numpy --with pillow python3 motion_rig_fluid_critic.py --rig-spec rig_spec.json --motion-report output/motion_rig_learning_report.json --fluid-state output/rain_fluid_state.json

# 3. Run D02/D03/D06/D07 in Native Blender 5.3.1 Cycles Apple Metal GPU (Hero + 3 Macros + Rigged GLB)
blender -b --python blender_10x_rigged_fluid_cycles.py -- --mode stills --samples 48

# 4. Capture Live Three.js WebGL2 Studio + 28-Bone Skeleton Inspector + Zero-TTS Showcase MP4
uv run --with numpy --with pillow python3 studio_capture_and_showcase.py
```

# Generic Engine Adapter

Use this file for engines not covered by the specific adapters (Babylon.js, PlayCanvas, Bevy, Godot alternatives, Stride, MonoGame, LÖVE, custom Vulkan/WebGL/D3D engines) and as the algorithm reference when an adapter's API path is unclear.

## 1. Capability test

Before planning, answer these six questions about the renderer. They determine which tier each pass can reach:

1. **HDR target + post chain?** Can it render to a floating-point target, run full-screen passes, and tone-map once?
2. **Depth access?** Can post/particles sample scene depth (for cloud occlusion and soft particles)?
3. **Off-screen camera?** Can it render the scene from a second camera into a texture (for planar reflections and probes)?
4. **Instanced/indirect drawing?** Can it draw thousands of copies from GPU buffers with per-instance attributes?
5. **Vertex/pixel shaders with custom data?** Can you write custom shaders or node graphs for displacement, VAT, ripples, backlit particles?
6. **Particles/simulation?** Does it have a GPU particle system, compute, or transform feedback, and can particles collide with a ground plane?

Map the answers to tiers in `references/engine-matrix.md`. Missing a capability means a lower tier or a custom implementation, not skipping the pass silently.

## 2. Architecture to build

Keep the game's scene and add a small pipeline layer:

```text
WeatherController
  state: dry | storm | sunbreak
  params: cloudCover, cloudDensity, sunDir, sunElevation, keyColor, keyIntensity,
          ambientColor, ambientIntensity, fogDensity, wetness, puddleCoverage,
          rainRate, sprayRate, exposure, bloomThreshold, bloomStrength
  drives: sky/cloud pass, lights, wet materials, particle emission, exposure, bloom

RealisticPipeline
  passes[1..10] with enable flags, quality tier, debug capture hooks
  render(): scene -> planar reflection (if wet) -> main scene -> clouds -> particles
            -> bloom -> tonemap/output
```

- Use one state object for weather; every pass reads from it. Screenshots set the state directly; gameplay can animate it.
- Keep expensive passes behind tier flags. Debug hooks: `setAct`, `setTier`, `setCameraPreset`, `setPaused`, `captureState`.
- Capture the same camera, time, seed, and resolution for baseline and after.

## 3. Pass 1 — Lofting

**Parallel-transport frames (avoid Frenet flips):**

```text
T0 = normalize(P'(0)); pick N0 ⟂ T0; B0 = T0 × N0
for each next station i:
  axis = T(i-1) × T(i); if |axis| > eps:
     N_i = rotate(N(i-1), axis, angle(T(i-1), T(i)))
  else N_i = N(i-1)
  N_i = normalize(N_i - T_i * dot(N_i, T_i))
  B_i = T_i × N_i
ring_i(θ) = center_i + N_i * x(θ) + B_i * y(θ)
```

- Superellipse profile: `x = a·sign(cosθ)|cosθ|^(2/n)`, `y = b·sign(sinθ)|sinθ|^(2/n)`; `n=2` ellipse, `n→∞` rectangle, `n≈3–5` rounded-rectangular.
- Connect rings with two triangles per quad; duplicate seam vertices for UVs; compute normals from geometry or weighted normals; bevel/crease intentionally.
- One material per assembly, matte base (`roughness 0.55–0.85`, `metalness 0` for dielectrics, `clearcoat 0`).

## 4. Pass 2 — Clearcoat BRDF

A thin dielectric coat adds a second specular lobe above the base:

```text
base  = PBR diffuse + base specular (roughness_base, F0_base)
coat  = GGX(N, V, L, roughness_coat) * FresnelSchlick(F0_coat, V·H)
        * G(N, V, L, roughness_coat) / (4 (N·V)(N·L))
total = base * (1 - coatWeight * F_coat) + coatWeight * coat   // approximate energy-conserving layering
```

- `F0_coat ≈ 0.04` for IOR 1.5; coat is untinted; `roughness_coat 0.02–0.08` for paint/glass, `0.12–0.25` for satin leather.
- `α = roughness²`; `D_GGX = α² / (π((N·H)²(α²-1)+1)²)`.
- Environment: prefiltered radiance (PMREM/IBL) sampled by reflection vector; for the coat, sample the sharpest mip / lowest roughness. Without an environment that has bright features, clearcoat cannot show a sharp sky reflection.
- Keep base albedo unchanged; compare swatches. Do not use metalness for paint.

## 5. Pass 3 — Rigging

- **Skinning:** linear blend skinning `p' = Σ w_i (B_i * B_i^{-1} * p)`, weights normalised, ≤4 influences; dual-quaternion skinning reduces candy-wrapper collapse where available.
- **IK:** FABRIK for chains (arms/legs/spine): iterate forward reaching to target then backward to root, clamp segment lengths; CCD as a simpler alternative. Two-bone analytic IK for limbs (law of cosines) is cheaper and more stable for arms/legs. Plant targets in world/ground space.
- **Lean/hang-off:** move pelvis laterally/rotate spine from gameplay state; IK re-plants hands/feet/knee. Keep centre of mass over the support polygon (for a bike, inside the tyre contact line).
- **Cloth (XPBD/PBD):** particles at cloth vertices; distance constraints along structural/shear/bend edges; predict with gravity + wind + damping; iterate constraints (compliance `α = compliance / dt²`); collide against capsules/boxes/ground; pin seam particles; update normals. 2–4 substeps at 30–60 Hz; clamp stretch; keep vertex count low.
- **Leather folds:** simulated panels at joints, corrective blend shapes, or pose-driven wrinkle normals; the fold pattern must be a function of joint bend/compression, not a static slide.

## 6. Pass 4 — Displacement

- **Height field:** multi-octave stone bodies + cracks; store 16-bit height; derive normal `N = normalize(-dH/dx, 1, -dH/dz)` (scaled) and AO from height. Keep albedo separate.
- **Geometry:** tessellated grid/pre-displaced mesh near camera; vertex spacing ≤ half the smallest visible feature. Without tessellation, use dense chunks. POM is a fallback: march height field in the fragment shader along the view ray in tangent space and perturb UV/normal; it changes shading, not silhouette.
- **Collision:** share the height function between renderer and physics (height field/collision mesh). Contact point = visible surface within ~1 cm.
- **Ridged kerbs + shake:** real ridge geometry; at wheel contact, sample ridge height/slope, compute a speed-dependent impulse `J = k · v · slope`, filter through a spring-damper (suspension) before applying to chassis; camera response = small fraction of chassis motion. Clamp; never a looping noise clip.

## 7. Pass 5 — Instancing and variation

- **Per-instance buffer:** `mat4 transform; vec4 color; vec4 custom;` with `custom = (phase, speed, variant, lod)`; upload once; draw with indirect/instanced calls; chunk spatially for culling/LOD.
- **VAT:** bake animation frames into a texture (vertex positions or bone matrices). In the vertex shader:
  ```text
  f = fract(phase + time * speed) * (frameCount - 1)
  f0 = floor(f); f1 = min(f0 + 1, frameCount - 1); w = f - f0
  pos = mix(sampleVAT(f0, vertexID), sampleVAT(f1, vertexID), w)
  ```
- **Variation:** 8–16 outfit batches (mesh + atlas); per-instance palette tint; height scale 0.90–1.10 around foot pivot; phase uniform [0,1), speed 0.85–1.15; variant index for accessories/idle clips.
- **LOD:** near = full mesh + animation + shadow; mid = lower mesh, simplified animation, no shadow; far = impostor/billboard, frozen/cheap animation. Fade at transitions.

## 8. Pass 6 — Cloud raymarching

**Ray–slab intersection** for a horizontal cloud layer `[y0, y1]`:

```text
if abs(rd.y) < eps: no hit (or ray lies in layer)
t0 = (y0 - ro.y) / rd.y; t1 = (y1 - ro.y) / rd.y; swap if needed
tEnter = max(min(t0,t1), 0); tExit = max(t0,t1); if tExit <= tEnter: no hit
```

**Density:** `d(p) = coverageMask * heightProfile(p.y) * saturate(fbm3D(p*scale + wind*time) - threshold)`, optionally Perlin–Worley for billowy shapes. Use a tileable 3D noise texture or procedural 3D hash noise.

**Scattering:** at each primary sample, march toward the sun with `N_L` steps, accumulate `τ_sun = σ ∫ d ds`; direct light `exp(-τ_sun)`. Phase function (Henyey–Greenstein):

```text
HG(cosθ, g) = (1 - g²) / (4π (1 + g² - 2g cosθ)^(3/2))
phase = mix(HG(cosθ, -0.2), HG(cosθ, 0.7), 0.7)   // back + forward lobes
```

Front-to-back accumulation with extinction `σ`:

```text
a = 1 - exp(-d * σ * dt)
L += T * a * (sunColor * exp(-τ_sun) * phase + skyAmbient)
T *= 1 - a
if T < 0.01: break
```

- 32–64 primary steps, 6–12 light steps high tier; jitter ray start with blue noise/hash; temporal blend if history exists; half-res + depth-aware upsample.
- Composite: if scene depth < cloud sample distance, keep scene colour; otherwise blend cloud over sky/scene. Dither to hide banding.
- **Same total light:** measure frame mean/median and a mid-grey swatch before/after; tune sun/ambient/cloud optical depth so luminance stays within ±5–8%; do not change exposure to compensate.

## 9. Pass 7 — Shadows (PCSS + contact)

**CSM:** split the camera frustum (practical/log splits, 3–4 cascades); fit an orthographic light camera per cascade; snap to texel increments; blend at cascade boundaries; resolve by view depth.

**PCSS:** for receiver point `P` with shadow-map UV:

```text
blockerSum = 0; blockerCount = 0
for k samples in search radius:
   d = shadowDepth(uv + offset)
   if d < receiverDepth: blockerSum += d; blockerCount++
if blockerCount == 0: lit = 1
avgBlocker = blockerSum / blockerCount
distance = receiverDepth - avgBlocker
penumbra = clamp(distance * lightSize / avgBlocker, minRadius, maxRadius) // lightSize ~ tan(angularRadius)
lit = average over PCF taps in penumbra of (receiverDepth <= shadowDepth + bias)
```

- Sharp at `distance → 0` (contact), wider as the receiver moves away from the occluder. Combine with SSAO/contact AO/capsule shadow for the dark underside.
- Bias: small depth bias + normal/slope bias; avoid peter-panning (shadows detaching = hovering).
- Contact shadows: screen-space short ray or analytic capsule/blob under hero and contact points; keep it attached and subtle.

## 10. Pass 8 — Planar reflections + wet ground

**Planar reflection matrix:** for plane `(n, d)` (`n·p + d = 0`), reflect point `p' = p - 2(n·p + d)n`; mirror the camera position and orientation across the plane. For a horizontal road `y = h`: `p' = (x, 2h - y, z)`.

1. Render the scene from the mirrored camera into a half-res HDR target, excluding the road and particles. Use an oblique near plane (Lengyel) or layer/cull masking to avoid below-ground geometry.
2. Project the reflection onto the road: `uv = (P_reflect.xy / P_reflect.w) * 0.5 + 0.5` where `P_reflect = (M_mirror.projection * M_mirror.view) * worldPos`; handle render-target V flip.
3. Wet composite: `albedo_wet = albedo * mix(1, 0.42, wetness)`; puddle mask `m ∈ [0,1]`; roughness `mix(0.35, 0.04, m)`; ripple normal `n' = normalize(n + ripple)`; distort reflection UV by `ripple.xy * strength * distanceScale`; Fresnel `F = 0.02 + 0.98(1 - max(dot(n', V), 0))^5`; mix PBR road shading with reflection by `m * F * reflectionStrength`, blurred for damp areas. Keep reflection HDR and composite before bloom/tonemap.
4. Lamps/accents must be real emissive geometry/lights so they appear in the reflection; ripples turn their mirror images into broken streaks.
5. Fallback: SSR (ray march screen-space depth/colour, thickness test, edge fade, roughness blur) + reflection probes. SSR misses off-screen objects—use planar for the hero plane.

## 11. Pass 9 — Particles

- **Velocity-stretched billboard:** simulate `p(t) = origin + v0·t + ½g·t²` (with drag/turbulence) per particle in the vertex shader or compute. Project velocity to view space; build a quad whose long axis is the projected velocity, width perpendicular; `length = clamp(|v| * stretchK, minLen, maxLen)`, `width` small. Face the camera around the velocity axis.
- **Soft depth fade:** `fade = saturate((sceneDepth - particleDepth) / softRange)`; premultiplied alpha/additive, depth write off.
- **Backlight:** `fwd = pow(saturate(dot(V, -L)), p)` + wrap `saturate(dot(-N, L)*0.5+0.5)`; color = `sunColor * (ambient + sun * (wrap + fwd*k))`; thin/fast droplets brighter; HDR values above 1.0 only on the brightest highlights so bloom catches rims.
- **Mist:** second system with large, slow, low-alpha soft sprites near the ground; optional local fog volume; keep it local, not full-screen.
- **Sub-emitter:** on ground collision, spawn splash/mist with lower velocity and longer life. Emit rate ∝ speed × slip × wetness.

## 12. Pass 10 — Highlight-only bloom

- Render HDR (scene-referred, linear). Pre-bloom scene has sun/glints/backlit drops above 1.0, mid-tones below.
- Bright pass with soft knee:
  ```text
  lum = luminance(color)
  soft = clamp((lum - threshold + knee) / (2*knee + 1e-4), 0, 1)
  contrib = color * soft * max(lum - threshold, 0) / max(lum, 1e-4)
  ```
- Downsample through a mip chain (13-tap/Karis average to reduce fireflies), upsample with a tent filter, combine levels; `sceneHDR + bloom * strength`; then tone-map once (ACES/AgX) and encode sRGB.
- Threshold 1.0–1.5, strength 0.2–0.6, moderate radius; no global lift (`bloomBloom = 0` equivalents). Guard darks: compare pre/post histograms p1/p5 and median.
- Sunbreak state: low sun (2–10°) straight ahead, cloud gap toward the sun, warm key, wet ground kept; update shadows/reflections/backlight direction together.

## 13. Minimal tier ladder

| Tier | What to keep | What to cut |
|---|---|---|
| High | Full passes, 40k instances, 32–64 cloud steps, planar 0.5–1×, 5k–20k drops/contact | — |
| Medium | Same look, 15k–25k instances, 16–32 steps, half-res planar, 1.5k–5k drops | Temporal/full-res extras, shadow distance, cloud light steps |
| Low | Form, clearcoat, grounding, real planar/probe reflections, 5k–10k instances, 12–16 cloud steps or baked sky, 500–1.5k drops | Far shadows, cloth sim (use correctives), SSR on non-hero surfaces |

Label any partial pass explicitly (e.g., POM-only displacement, SSR-only wet road) rather than claiming completion.

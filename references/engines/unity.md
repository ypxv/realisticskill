# Unity 6 Adapter (HDRP and URP)

For Unity 6 projects (`6000.x`) using **HDRP** or **URP**. HDRP is the primary path for the full pipeline (clearcoat, tessellation, volumetric clouds, planar reflections, VFX Graph, high-end shadows). URP is the primary path for cross-platform/mobile projects and needs a few custom pieces (planar reflection, tessellation via dense meshes, raymarch via a renderer feature). Built-in Render Pipeline projects should either migrate to URP/HDRP or be treated as a generic engine with `engines/generic.md`.

Confirm versions from `ProjectSettings/ProjectVersion.txt` and `Packages/manifest.json`. Package APIs (Cinemachine 2.x vs 3.x, Entities Graphics, VFX Graph, RenderGraph) vary; verify before writing editor scripts.

## Automation boundary

- C# runtime scripts, shader files (`.shader`/`.hlsl`), `.ini`/JSON settings are text-editable. `.unity` scenes, `.mat` materials, `.asset` Volume profiles, `.shadergraph`, and `.vfx` graphs are YAML/zip-like assets: small edits can work, but complex authoring usually needs the Unity Editor.
- Preferred automation: editor scripts run in batch mode (`Unity -batchmode -projectPath <path> -executeMethod <Type.Method> -logFile -`) to build materials, Volume profiles, planar probes, and capture screenshots. If the Editor cannot run in this environment, write the code + an editor setup script and exact manual steps, mark affected passes `UNVERIFIED`, and state what was statically checked.
- For captures in Play Mode, use a small capture component that sets act/camera/tier, waits for frames, and calls `ScreenCapture.CaptureScreenshot(path)`; or run PlayMode tests via Unity Test Framework. Keep capture code out of builds or behind a define.
- Use the Package Manager manifest as the source of truth for HDRP/URP, VFX Graph, Animation Rigging, Cinemachine, Splines, and Entities Graphics. Do not add heavy dependencies casually.

## Pipeline architecture

- **HDRP:** scene settings + `Volume` profiles (Sky, Exposure, Tonemapping, Bloom, Contact Shadows, SSAO, SSR, Fog, Volumetric Clouds, Shadows) + `HDAdditionalLightData` on lights + reflection probes/planar probe. HDRP renders in HDR internally; the Volume stack handles exposure and tonemapping once.
- **URP:** `UniversalRenderPipelineAsset` + `Renderer` features (SSAO, Decals, FullScreenPassRendererFeature) + `Volume` (Bloom, Tonemapping, Exposure) + lights/shadows + reflection probes. URP is HDR-capable with HDR enabled in the asset; verify.
- Keep one final tonemapping/exposure path. Do not run a second tonemap in a custom pass after the pipeline's post-processing.

---

## Pass 1 — Lofting

- Model lofts in Blender/DCC (skin/loft/subdivision) or with ProBuilder/Splines; import with weighted normals, bevels, and clean UVs. For runtime/procedural parts, build a `Mesh` from rings swept along a spline with parallel-transport frames.
- Use one mesh per assembly; avoid overlapping shells. Enable `MeshCollider` or a simplified collider for the hero. Keep LODs (`LODGroup`) and mark the hero LOD0 as the dense one.
- HDRP/URP Lit material: base colour/map unchanged, Smoothness 0.15–0.35 (roughness 0.65–0.85), Metallic 0 for paint/leather/rubber, clearcoat disabled. No baked highlights.

**Acceptance focus:** smooth silhouette, no seams/z-fighting, matte base, palette unchanged.

## Pass 2 — Clearcoat

- **HDRP Lit:** enable **Coat Mask** (1.0), raise **Coat Smoothness** (~0.9+), keep base **Smoothness** moderate (0.4–0.6), **Metallic** 0, **Base Color** unchanged. Use a Coat Mask map only if the coat varies (e.g., worn edges). Ensure normals are correct; avoid stacking a second fake specular highlight.
- **URP:** check whether your URP Lit version exposes clear coat; if not, build a Lit Shader Graph with the Clear Coat node (or a custom layered shader) and verify it compiles for your URP version. Keep the coat untinted.
- **Lighting:** HDRP `HDRI Sky` or `Physically Based Sky`, `Sky`/`Visual Environment` Volume overrides, `Reflection Probe` near the hero, `Exposure` fixed (or locked for captures). URP skybox/HDRI + reflection probes. Add a real environment with bright features so the coat has something crisp to reflect.
- Compare paint swatches under diffuse light; adjust probe intensity/exposure, not the base colour. HDRP clearcoat with Lumen-like reflections works well; for URP, reflection probes + SSR may be needed for scene reflections on the coat.

**Acceptance focus:** sharp colourless sky reflection, base hue unchanged, no metallic look/double highlight, no glow in shadow.

## Pass 3 — Rigging

- Animator + Avatar on the hero; keep the existing rig if present. Add **Animation Rigging** (`com.unity.animation.rigging`): `RigBuilder`, `TwoBoneIKConstraint` for arms/legs, `ChainIKConstraint` for spine/coat chains, `MultiAimConstraint` for head/look, `DampedTransform` for secondary sway. Put planted targets in world/ground space; blend weights when contacts release.
- **Lean/hang-off:** drive the hips/pelvis and spine with the existing animation/controller, then let IK lock hands/feet/knee contacts. Do not rigidly rotate the whole rig.
- **Cloth/leather:** `Cloth` component on a `SkinnedMeshRenderer` for coat tails, loose leather panels, straps; set `ClothSkinningCoefficient` max distances, collision spheres/capsules, pin seams via coefficients; tune damping/solver frequency. For tight leather folds, use blendshapes/correctives driven by joint angles plus pose-specific normal maps; full cloth on tight leather is usually overkill. If a third-party cloth solution is already in the project, use it; do not add one casually.
- **Mechanical links:** `HingeJoint`/`ConfigurableJoint` for suspension/swingarm/controls where physics drives them.
- Test extremes, transitions, and cloth stability; keep cloth vertex counts bounded and disable/approx at distance.

**Acceptance focus:** planted contacts, no sliding/penetration, no joint collapse, leather/cloth folds respond, stable frame time.

## Pass 4 — Displacement

- **HDRP Tessellation:** use a Lit Tessellation material with the height map, tessellation factor, and displacement mode (enable tessellation in the HDRP asset/frame settings as required). The height field should include stones, gaps, cracks; derive normals from it. Keep the road base-colour map unchanged.
- **URP / no tessellation:** use dense chunked meshes near the camera (vertex spacing ≤1–2 cm at hero scale) + a Shader Graph vertex-displacement path (Position node + Custom Function/HLSL sampling height) or compute displacement; pre-displaced meshes for static sections. Parallax occlusion mapping is a fallback tier only.
- **Collision:** share the height field between visual mesh and collider (`MeshCollider` or custom height sampling). For URP/HDRP, avoid a visual/collider mismatch; raycast or sample the same height for wheel/foot contact.
- **Kerbs:** real ridged geometry + colliders. On contact, apply a speed-scaled suspension-filtered force/impulse to the vehicle `Rigidbody` at the contact point. Camera shake via Cinemachine Impulse (`CinemachineImpulseSource` in Cinemachine 2.x; namespace/API changed in Cinemachine 3.x—verify installed package) or a small custom camera offset. Keep it tied to ridge crossings, not a looping noise clip.
- Ensure road hue is unchanged; use height-derived AO only subtly.

**Acceptance focus:** real silhouette at grazing angle, self-shadowing stones/cracks, matching collision, ridged kerbs shake the vehicle, road hue unchanged.

## Pass 5 — Instancing

Use GPU instancing, not 40,000 GameObjects. Options by project setup:

1. **`Graphics.DrawMeshInstancedIndirect`** with a `ComputeBuffer` of instance data (matrices + per-instance `phase`, `speed`, `variant`, colour) and a shader that reads the buffer. Batch by outfit and spatial chunk; do frustum culling in a compute shader or on the CPU per chunk. A few dozen draw calls can cover 40,000 instances.
2. **`Graphics.RenderMeshIndirect`** / `BatchRendererGroup` for more advanced culling/LOD pipelines; verify the API in the installed Unity version.
3. **Entities Graphics (DOTS)** for large animated crowds: author prefabs/entities, enable GPU instancing/skinning, use LODs and culling; heavier setup, best when the project already uses DOTS.

- **Clothes/height/timing:** outfit batches (8–16 meshes/atlases), per-instance colour tint, non-uniform height scale around the foot pivot, phase/speed offsets read in the vertex shader. Animate via VAT (vertex-animation texture) or GPU skinning; avoid 40,000 `Animator`s.
- **Shadows/LOD:** near chunks cast shadows; far chunks use lower LOD/impostors and skip shadows. Use `LODGroup`/custom distance culling; watch alpha-test overdraw.
- Shader instancing macros (`#pragma multi_compile_instancing`, `UNITY_INSTANCING_BUFFER_START`, `UNITY_DEFINE_INSTANCED_PROP`, `UNITY_ACCESS_INSTANCED_PROP`) are for `DrawMeshInstanced`/standard instancing; indirect draws with a `StructuredBuffer` give more per-instance data—choose one path and keep it consistent.

**Acceptance focus:** 40,000 at high tier in budget, tens of draw calls, varied outfits/heights/phases, no clone army, bounded shadows.

## Pass 6 — Raymarching

- **HDRP Volumetric Clouds (first choice when available):** add a `Volumetric Clouds` override to the Volume, configure cloud map/density/coverage/altitude/wind, enable cloud shadows on the directional light, and use `Exposure` fixed/limited so the scene's total light matches the pre-cloud baseline. Tune ambient/sky and sun intensity; do not let auto-exposure hide a brightness shift.
- **Custom raymarch (HDRP):** a `Custom Pass` with `FullScreenCustomPass` (injection before post-process), or a full-screen material pass; sample camera depth and colour, reconstruct world rays, march the cloud slab, composite. HDRP custom pass volumes/frame settings must include the pass.
- **Custom raymarch (URP):** add a `FullScreenPassRendererFeature` with a full-screen shader (Unity 6 RenderGraph path uses `Blit.hlsl` / `Blit.RenderFullScreen` style APIs; verify for your URP version) or a `ScriptableRendererFeature` using `RecordRenderGraph` + `Blitter`. Sample `_CameraDepthTexture`/opaque colour, reconstruct ray, march, composite before post.
- **Algorithm:** 3D density field, height profile, coverage; 32–64 primary steps, 6–12 light steps; Beer–Lambert transmittance; forward/back phase mix; depth-aware composite; blue-noise jitter + temporal/dither. Half-res + upsample for medium.
- **Same total light:** capture pre-cloud frame stats at the same fixed Exposure; after enabling clouds, adjust cloud ambient/optical depth/sun intensity (not a global LUT) so mean/median luminance stays within ±5–8% and paint/ground swatches hold. HDRP auto-exposure can shift when clouds appear—lock it for comparison.
- **Low mist:** HDRP `Fog`/volumetric fog + `Density Volume`/`Local Volumetric Fog`; URP fog + custom particle mist.

**Acceptance focus:** volumetric parallax, self-shadowing, no flat clouds, no banding, luminance/palette match pre-cloud baseline.

## Pass 7 — Shadows

- **HDRP:** `Volume` overrides: `Contact Shadows` (enable, length ~0.2–1.0 m, fade), `Ambient Occlusion` (SSAO, intensity/radius), `Shadows` (max distance, cascade count, working distance), optional `Micro Shadows`; on the directional light's `HDAdditionalLightData`: angular diameter/source radius for soft PCSS penumbra, high shadow resolution, shadow near plane, contact shadow length. Use HDRP's PCSS-capable soft shadows so contact is sharp and distance softens. Keep cascades tight around the hero camera.
- **URP:** URP asset shadows (distance, cascade count, soft shadows), additional-light shadows, `Screen Space Ambient Occlusion` renderer feature, decals/contact quads for local grounding. URP soft shadows are less distance-aware than HDRP PCSS; use cascade resolution + contact AO/capsule shadows for the near-sharp/far-soft story.
- **Grounding:** contact AO under the hero, capsule/contact blob for characters if needed, correct `ShadowCastingMode`/`ReceiveShadows` flags, shadow bias tuning (prefer normal bias, avoid peter-panning).
- **Sunbreak:** moving the sun low changes shadow angles/lengths; re-check cascades, contact shadows, and shadow distance.

**Acceptance focus:** crisp attached contact, softer with distance, dark underside, no acne/peter-panning, no cascade seams, sun consistent.

## Pass 8 — Reflections (storm/wet)

- **HDRP Planar Reflection Probe** for the hero road: add a `Planar Reflection Probe` at the road plane, set its size/plane, resolution, culling mask/layers, capture settings, and update mode; ensure the HDRP asset/frame settings allow planar reflections. It renders the real scene mirrored, including the hero, trees, and emissive lamps.
- **HDRP SSR:** `Screen Space Reflection` Volume override (enabled, quality, tracing mode, screen-edge fade, smoothness) for general wet walls/floors; probes for fallback. SSR alone misses off-screen objects—use planar for the hero plane.
- **HDRP Water System** is optional for real water bodies; puddles on a road are usually a wet Lit/Shader Graph material + planar reflection/SSR.
- **URP:** there is no built-in planar reflection probe. Implement a mirror camera + `RenderTexture` (half-res, HDR) that renders the scene excluding the road/particles, and sample it in the wet road Shader Graph/custom shader with a reflection view-projection matrix; or use a planar-reflection asset if already installed. Add SSR via a renderer feature if the project has one; otherwise probes + planar.
- **Wet material:** `wetness` parameter drives albedo darkening (multiply ~0.42, preserve hue), puddle mask → smoothness (puddles ~0.85–0.95, damp ~0.55–0.75 in Unity's smoothness terms), ripple normal map/rain rings distort the reflection UV, Fresnel mix. Lamps must be real emissive geometry/lights. Avoid double tonemapping: composite in linear HDR before Volume post-processing.
- **Storm state:** drive sky, cloud coverage, sun intensity/colour, ambient, wetness, puddle mask, particles, and exposure from one weather controller (or Volume weight blend). Keep accents saturated.

**Acceptance focus:** actual scene reflected (hero/trees/lamps), ripples break the mirror, puddles vs damp differ, road darkens without hue shift, no double tonemap.

## Pass 9 — Particles

- **VFX Graph (HDRP/URP, preferred for high-tier):** GPU spawn from contact patches; set velocity cone + drag/turbulence + gravity; collision with ground (depth/plane collision); **Orient: Along Velocity** and stretch scale by speed (or use `Scale`/`Set Scale` with speed); soft particle/depth fade; sub-emitter on collision/death for ground mist. 5,000–20,000 particles per trailing contact at high tier.
- **Shuriken fallback:** Particle System with Stretched Billboard render mode, emission from contact shape, velocity over lifetime, noise/turbulence, collision (world/plane), sub-emitters for mist, renderer alignment to velocity. 1,500–5,000 per contact on medium. Use `ParticleSystemRenderer` sorting/layer settings and avoid overdraw.
- **Low mist:** slow, large, low-alpha VFX/Shuriken sprites near the ground; HDRP `Local Volumetric Fog`/`Density Volume` for a localized ground haze. Do not flood the whole scene with fog.
- **Backlighting:** make the particle material forward-scattering: compute `pow(saturate(dot(viewDir, -sunDir)), 8.0)` plus a wrap term, add sun colour, keep the dense core slightly darker, and let only the brightest rims exceed the bloom threshold. HDRP Lit translucent particles can work if they receive the directional light strongly; a custom unlit/additive forward-scatter approximation is often more controllable. Keep particle quads soft against geometry.
- **VFX Graph assets are editor-authored:** if you cannot open the Editor, provide the exact graph setup and/or an editor script and mark pass 9 `UNVERIFIED` until captured. A hand-written `.vfx` file is not a reliable path.

**Acceptance focus:** dense tails, individual stretched drops at 100%, low ground mist, backlit rim toward the light, soft depth fade, bounded overdraw.

## Pass 10 — Bloom (sunbreak)

- **HDRP Volume Bloom:** enable Bloom, threshold above diffuse white (roughly 1.0–1.5 in HDRP exposure units; tune), intensity ~0.15–0.4, scatter ~0.6–0.8, quality high, tint white. Use Convolution for a cleaner cinematic bloom where the budget allows. `Exposure`: fixed or auto with tight limits; `Tonemapping`: ACES/Neutral (one mode). Avoid heavy Lens Dirt.
- **URP Volume Bloom:** threshold high, intensity modest, scatter moderate; fixed/bracketed Exposure; ACES tonemapping.
- **Sunbreak state:** open cloud coverage toward the sun (Volumetric Clouds coverage/density or cloud map control), lower the directional light to 2–10° straight ahead, warm the key, keep wetness at 1, and update planar probe/SSR/probes and particle sun direction. Drive it from the weather controller / Volume weights, not a scene reload.
- **Darks:** lock exposure for captures; no global lift; compare pre-bloom vs post-bloom histograms (p1 ≤2/255, p5 ≤3/255, median ±5%). Inspect the bloom-only contribution (Volume debug or a temporary threshold/override) to confirm energy is local to sun/glints/backlit spray/emissives.
- Verify sun direction across shadows, planar reflection, clearcoat highlights, cloud lighting, and particle backlighting.

**Acceptance focus:** low sun ahead, only brightest glow, darks stay dark, sun consistent, highlights roll off.

---

## Verification and performance in Unity

- Build a small runtime `RealisticDebugController` (or editor capture script) exposing `SetAct("dry"|"storm"|"sunbreak")`, `SetCameraPreset(name)`, `SetTier(name)`, `SetPaused(bool)`, and `Capture(path)`. Use it in Play Mode / batch mode for repeatable evidence.
- Measure with the Profiler (CPU/GPU frame time, 1% low over ≥10 s), Frame Debugger (draw calls, batches, overdraw), and Memory Profiler. Pass 5 should show tens of draw calls, not 40,000 renderers. Record per-act frame time and active tier.
- Run existing EditMode/PlayMode tests and a gameplay smoke test. Check console for shader errors, missing pipeline features, and pink materials (a pink material means a broken shader/pipeline combination—fix before claiming done).
- HDRP and URP are separate code paths for several passes; state which pipeline was implemented and tested. If both ship, verify both or mark the untested one clearly.

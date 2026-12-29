# Unreal Engine 5 Adapter (5.4–5.7)

For UE5 projects. Confirm the engine version from the `.uproject` `EngineAssociation` and the enabled plugins. UE5's defaults already include much of the pipeline's foundation (Lumen, Nanite, Virtual Shadow Maps, Volumetric Cloud, SkyAtmosphere, Niagara); the job is usually to configure and calibrate them, not to build them from scratch.

## Version facts that affect this skill (5.4–5.7)

| Version | Change | Consequence for `/realistic` |
|---|---|---|
| 5.4+ | Nanite Tessellation workflow available; Chaos Cloth improvements. | Pass 4 can use real displacement on Nanite meshes; verify tessellation settings on mesh + material. |
| 5.7 | Substrate materials production-ready (layered slabs such as clear coat); MegaLights Beta; Nanite Foliage/Nanite Skinning; Lumen improvements; PCG enhancements. | Pass 2 can use Substrate coat slabs; pass 5 can use Nanite Foliage/Skinning where enabled. Do not require experimental features without a fallback. |

Exact asset property labels and console-variable defaults move between releases; verify in the installed editor or `Config/BaseEngine.ini`/console help.

## Automation boundary

- C++ modules, `.ini` configs, console variables, and Python editor scripts are text-editable. Blueprints, Control Rig, Niagara systems, materials (`.uasset`) and maps are binary editor assets.
- Preferred automation: C++/Python for logic and material parameter changes, `.ini`/console vars for render settings, and an editor/PIE capture via `HighResShot`/Movie Render Queue or a Python script. If the editor cannot run here, write the code + a Python setup script and exact manual steps, mark affected passes `UNVERIFIED`, and state what was statically checked.
- Blueprint-only projects: put new runtime logic in a C++ module or a Python editor script where possible; otherwise provide clear Blueprint node instructions. Do not hand-edit binary `.uasset` files.
- Capture from a fixed camera/level sequence or a debug actor exposing dry/storm/sunbreak states; lock exposure and pause/step time for repeatable frames.

## Pipeline architecture

- Deferred renderer; `PostProcessVolume` (unbound or per-area) for Exposure, Bloom, Tonemapping, AO, SSR, etc.
- Lumen for GI/reflections, Virtual Shadow Maps for shadows, Nanite for geometry; `SkyAtmosphere` + `VolumetricCloud` + `DirectionalLight` + `SkyLight` for atmosphere; `ExponentialHeightFog` with volumetric fog for low haze.
- Keep one exposure/tonemap path. Do not add a post-process material that tone-maps after the engine's tonemapper.

---

## Pass 1 — Lofting

- Model lofts in DCC (Blender/Maya/Plasticity) and import high-poly Static/Skeletal Meshes; enable **Nanite** for hero static geometry where supported (not for skeletal meshes unless using Nanite Skinning on 5.7+). Use weighted normals, bevels, and clean UVs; keep collision simple.
- Material: Base Color/map unchanged, Roughness 0.6–0.85, Metallic 0 for paint/leather/rubber, Clear Coat 0. Substrate or legacy material inputs both work; keep the base matte.
- Remove/disable placeholder primitives on the hero; keep one continuous mesh per assembly. LODs are mostly handled by Nanite for static; skeletal meshes still need LODs.

**Acceptance focus:** smooth silhouette, no seams, matte base, palette unchanged.

## Pass 2 — Clearcoat

- Legacy material: set **Clear Coat** ~1.0 and **Clear Coat Roughness** low (~0.04) on the paint material; keep **Base Color** unchanged, **Metallic** 0, base **Roughness** 0.4–0.6. Substrate (5.7+): use a base diffuse/rough slab under a thin smooth coat slab with the same base colour.
- Give the coat a real environment: `SkyLight` with `Real Time Capture` or a cubemap, `SkyAtmosphere`/HDRI sky, `Reflection Capture`/Lumen reflections. Keep `PostProcessVolume` Exposure fixed for comparisons.
- Lumen supports clear coat with dual normals, with limits: only the top layer should use low roughness; the bottom layer is treated as rough; when coat amount is 0 the reflection can still appear glossy/rough (per UE docs). Verify the look; if the coat misbehaves under Lumen, use a conventional clear coat material with Lumen reflections or fall back to a high-specular coat and document it.
- Avoid stacking an extra fake specular highlight. Compare paint swatches under diffuse light; adjust sky/exposure, not base colour.

**Acceptance focus:** sharp colourless sky reflection, base hue unchanged, no metallic look/double highlight, no glow in shadow.

## Pass 3 — Rigging

- Skeletal Mesh with a proper skeleton. Use **Control Rig** (and IK Rig where useful) for full-body IK: foot/hand IK, knee/elbow pole targets, hip/pelvis lean offsets, knee-slider/ground contact, hand-on-control contacts. Drive lean/hang-off from gameplay state; contacts are world/ground targets; blend IK when contacts release.
- **Secondary motion:** `Anim Dynamics` for straps/cables/coat tails, or a Control Rig spring chain; **Chaos Cloth** (Cloth Asset/Cloth Component) for loose leather panels/coats; pin seams and add body/seat/ground collisions. Use correctives/pose-space deformation for tight leather folds that do not need full simulation.
- Physics Asset capsules/boxes for collision; line/sphere traces to find ground/controls for IK targets. Test extremes, transitions, and left/right symmetry.
- Keep cloth/anim budget bounded; disable or simplify secondary motion on lower tiers/LODs.

**Acceptance focus:** planted contacts, no sliding/penetration, no joint collapse, leather/cloth folds respond, stable in motion.

## Pass 4 — Displacement

- **Nanite Tessellation (5.4+):** enable Nanite on the ground mesh and use a material with displacement/height driving tessellation; confirm the project/mesh/material tessellation settings for your version. Keep the road Base Color map unchanged; derive normals/AO from the height field.
- **Alternatives:** high-density Nanite meshes for near-field stones/cracks; Virtual Heightfield Mesh for large landscapes; World Position Offset on dense chunks for mid-field. WPO alone does not change collision, so pair it with matching collision/height sampling.
- **Collision:** use Nanite complex collision or a simplified collision mesh that follows the same height field. For kerbs, use real ridged Nanite meshes + collision.
- **Shake:** on wheel/foot contact with a ridge, apply a speed-scaled, suspension-filtered force/impulse to the vehicle/character physics and start a small `CameraShakeBase` via `PlayerCameraManager`/`UCameraShakeSourceComponent`. Tie it to actual ridge crossings; clamp so it cannot launch the vehicle.
- Do not rely on a normal map alone for the hero ground. Label POM/WPO-only tiers as partial.

**Acceptance focus:** real silhouette at grazing angle, self-shadowed stones/cracks, matching collision, speed-dependent kerb shake, road hue unchanged.

## Pass 5 — Instancing

- Static/props/foliage: **HISM/ISM** (`HierarchicalInstancedStaticMeshComponent` / `InstancedStaticMeshComponent`), **PCG** for scatter, per-instance custom data (`SetCustomDataValue`; material `PerInstanceCustomData` node). Batch by outfit/mesh/atlas; use clusters/chunks and `InstanceStartCullDistance`/`InstanceEndCullDistance`. Nanite + instancing handles high triangle counts; Nanite Foliage in 5.7 where enabled.
- 40,000 animated people/units: use **Mass Entity/Mass Crowd** or a GPU-driven crowd solution; do not spawn 40,000 Actors/Character Blueprints. Visible representation via ISM/HISM or a Niagara-driven crowd mesh with VAT/animation in material (WPO). Timing/height/clothes variation via per-instance custom data (phase, speed, outfit variant) and per-instance transform scale; outfit variants = separate ISM/HISM batches.
- Animation: Vertex Animation Textures or material WPO for far/mid crowds; full skeletal animation only for near units or a small hero set. If the project has a crowd plugin (e.g., Mass Crowd), use its LOD/significance settings.
- Shadows: near clusters cast shadows; far clusters do not. Profile draw calls, instance counts, and GPU time.

**Acceptance focus:** 40,000 at high tier in budget, tens of draw calls, visible outfit/height/phase variation, no clone army, bounded shadows.

## Pass 6 — Raymarching

- **Volumetric Cloud (first choice):** add a `VolumetricCloud` actor/component + `SkyAtmosphere` + `DirectionalLight` + `SkyLight`; tune cloud layer altitude/height, coverage/density via the cloud material or component parameters, tracing distance and sample-count scales, and cloud shadows on the directional light. Lock `PostProcessVolume` Exposure (manual or narrow min/max) and match mean/median luminance to the pre-cloud baseline; adjust cloud ambient/sun intensity/optical depth, not a LUT.
- **Custom raymarch:** a Post Process Material (Blendable Location: Before Tonemapping / Before Bloom) sampling `SceneTexture:SceneColor` and `SceneTexture:SceneDepth`, reconstructing world rays, marching a 3D noise cloud slab with light steps, Beer–Lambert, HG phase, and depth-aware compositing. Use `r.VolumetricCloud`/post-process quality settings to tier cost. Half-res/upsample or fewer steps on medium.
- **Low mist:** `ExponentialHeightFog` with volumetric fog enabled + `Local Fog Volume` actors near the ground/plume; keep it local and subtle.
- **Same total light:** compare frame mean/median and a mid-grey surface swatch before/after clouds at fixed Exposure. Auto-exposure can mask a brightness change—disable/lock it for the comparison. Keep white balance/palette.

**Acceptance focus:** volumetric parallax, self-shadowed bases, no flat clouds, no banding, luminance/palette match pre-cloud baseline.

## Pass 7 — Shadows

- Enable **Virtual Shadow Maps** (`r.Shadow.Virtual.Enable=1`, project default in UE5) and keep Nanite meshes casting shadows. VSM gives high-resolution near contact; set the directional light's source angle/soft source radius for penumbra growth. Verify the exact light properties in your version.
- **Contact/underside:** `PostProcessVolume` Ambient Occlusion (SSAO) radius/intensity; Distance Field AO; Lumen GI for indirect darkening; `Capsule Direct Shadow`/`Capsule Indirect Shadow` on skeletal mesh components for character contact grounding. Add a subtle local contact decal/shadow if needed.
- Tune shadow bias/slope bias only after checking contact; prefer VSM settings/source angle over large bias. Ensure hero/ground cast/receive shadows and are inside the shadow distance. For very low sun, check VSM range/quality and cascade coverage.
- **Sunbreak:** low sun lengthens shadows toward the camera; re-check contact and shadow distance after changing the light angle.

**Acceptance focus:** crisp attached contact, softer with distance, dark underside, no acne/peter-panning, no cascade/VSM artefacts, sun consistent.

## Pass 8 — Reflections (storm/wet)

- **Lumen Reflections** for general wet surfaces: `r.ReflectionMethod=1` (Lumen), Lumen reflection quality in Post Process/Project Settings; Lumen supports clear coat reflections with limits. Use `Reflection Capture`/SkyLight for fallback.
- **Planar Reflection** for the hero wet road: enable **Support global clip plane for Planar Reflections** in Project Settings → Rendering (restart required), add a `PlanarReflection` actor at the road plane, set its angle/layers/capture settings, and verify it captures the hero, trees/buildings, and lamps. Planar reflections cost an extra scene render; keep it to the hero plane and tune resolution/layers.
- **Wet material:** scalar/parameter `Wetness` drives Base Color darkening (multiply ~0.42, preserve hue), puddle mask into Roughness (puddles ~0.02–0.08, damp ~0.25–0.45), animated ripple normal, Fresnel/specular boost in puddles, and reflection blending. Lamps/accents are real emissive meshes + lights.
- **Storm state:** drive Volumetric Cloud coverage/density, DirectionalLight energy/colour, SkyLight, fog, wetness, puddle coverage, rain/spray, and exposure from one weather controller (Material Parameter Collection / Blueprint/C++ manager). Keep accent palette.
- Water plugin/Water Body for deeper water is optional; puddles on a road are typically the wet material + planar/Lumen reflections.

**Acceptance focus:** actual scene reflected (hero/trees/lamps), ripples break the mirror, puddles vs damp differ, road darkens without hue shift, no double tonemap.

## Pass 9 — Particles

- **Niagara** GPU emitters are the primary path. Spawn from each trailing contact patch; velocity cone along the trailing tangent; gravity, drag, turbulence/curl, collision with ground (Depth/Plane/Scene collision as supported); **Orient: Along Velocity** and scale/stretch by speed (sprite or ribbon); sub-emitter on collision/death for mist/splash; soft depth fade. 5,000–20,000 particles per contact at high tier; 1,500–5,000 medium.
- **Low mist:** slow, large, low-alpha Niagara sprites near the ground + a `Local Fog Volume`/volumetric fog for ground haze. Do not flood the whole level.
- **Backlighting:** use a forward-scatter material approximation driven by the sun direction (`pow(saturate(dot(viewDir, -sunDir)), 8.0)` + wrap), or Niagara's lit translucent sprite path with strong directional light; keep the dense core slightly darker and let only the brightest rims exceed the bloom threshold. Use HDR values above 1.0. Check translucency lighting mode in the material (Surface ForwardShading/Volumetric NonDirectional, etc.) so the plume actually receives the low sun.
- **Authoring boundary:** Niagara systems are editor assets. If you cannot open the editor, provide a precise emitter/module stack and a Python/editor script if feasible, and mark pass 9 `UNVERIFIED` until captured. A hand-written binary asset is not reliable.

**Acceptance focus:** dense tails, individual stretched drops at 100%, low ground mist, backlit rim toward the light, soft depth fade, bounded overdraw.

## Pass 10 — Bloom (sunbreak)

- **PostProcessVolume:** Bloom `Method` Convolution (or Standard if budget-limited), `Intensity` modest (~0.2–0.6), `Threshold` above diffuse white (tune to exposure), `Size Scale` moderate; `Exposure` locked/manual or auto with narrow min/max EV100; `Tone Curve` ACES/AgX/Neutral—one mode. Avoid heavy Lens Flares/dirt.
- **Sunbreak state:** open Volumetric Cloud coverage/density toward the sun, set the directional light pitch low (2–10°) straight ahead of the hero camera, warm it, keep wetness at 1, update SkyAtmosphere/SkyLight, planar reflection, probes, and Niagara sun direction. Drive via the weather controller/parameter collection.
- **Darks:** lock exposure for captures; no global fog/exposure lift after bloom; compare pre-bloom/post-bloom histograms (p1 ≤2/255, p5 ≤3/255, median ±5%). Inspect bloom-only output or toggle Bloom to confirm only sun/glints/backlit spray/emissives glow.
- Verify sun direction across shadows, wet reflections, clearcoat, cloud lighting, and particle backlighting.

**Acceptance focus:** low sun ahead, only brightest glow, darks stay dark, sun consistent, highlights roll off.

---

## Verification and performance in Unreal

- Use a fixed camera/Level Sequence or a debug actor for dry/storm/sunbreak captures. `HighResShot 1600x900` (with UI hidden if needed) or Movie Render Queue (fixed exposure/console vars) gives repeatable evidence. Store captures in `docs/realistic/`.
- Measure with `stat unit`, `stat gpu`, `stat scenerendering`, `ProfileGPU`, and Unreal Insights; record frame time/1% low per act and active tier. Pass 5 should show instance counts in HISM/ISM/Mass, not 40,000 actors.
- Run existing automation tests and a PIE/gameplay smoke test. Check the log for shader compile errors, missing Nanite/Lumen/VSM features, and platform fallbacks.
- Content-only/Blueprint projects may need manual editor steps; state exactly what was applied vs left as instructions. Never mark an asset-dependent pass `DONE` without a capture.

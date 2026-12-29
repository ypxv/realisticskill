# Godot 4 Adapter (4.4–4.7)

For games built in Godot 4.x (GDScript or C#). Confirm the installed version from `project.godot` (`config/features`) and the renderer from `rendering/renderer/rendering_method`. Use **Forward+** for the full pipeline: SSR, volumetric fog, SDFGI, glow, and advanced lighting are limited or absent on Mobile/Compatibility.

## Version facts that affect this skill (4.4–4.7)

| Version | Change | Consequence for `/realistic` |
|---|---|---|
| 4.5 | `BoneConstraint3D` family (`AimModifier3D`, `CopyTransformModifier3D`, `ConvertTransformModifier3D`); shader baker; SMAA. | Helpful for aiming/contact rigs; bake shaders before capture if loading stutters. |
| 4.6 | Native IK framework on `SkeletonModifier3D` (`TwoBoneIK3D`, `FABRIK3D`, `CCDIK3D`, `SplineIK3D`, `JacobianIK3D`); SSR overhaul; glow blends before tonemapping, default blend changed to Screen and defaults rebalanced; volumetric fog looks brighter; Jolt default for new projects. | Prefer the new IK nodes; re-tune `glow_*` and volumetric fog after upgrading; do not reuse old glow/fog values blindly. |
| 4.7 | `AreaLight3D` with PCSS shadows; HDR output; 3D particle scale/rotation (`use_scale_3d`, `use_rotation_3d`). | Optional richer key lights; verify HDR output settings before exposure tuning. |

Check exact property names against the installed version's docs or the editor inspector—Godot occasionally renames or moves properties between minor releases.

## Recon and automation boundary

- `.tscn`, `.tres`, `.gd`, `.gdshader`, `project.godot` are text-editable. `WorldEnvironment`/`Environment` settings are usually sub-resources in the scene or `.tres` files; editing them in text is possible, but verify the scene still loads.
- A real GPU/display is required for rendering. `--headless` uses the dummy renderer and cannot produce screenshots. Use the editor, a windowed run, or a capture harness.
- For deterministic captures, add a small harness script (or autoload) that sets act/camera/tier, waits for frames, and saves the viewport:
  ```gdscript
  await RenderingServer.frame_post_draw
  var img := get_viewport().get_texture().get_image()
  img.save_png("res://docs/realistic/act2-storm.png")
  ```
  Run with `--path <project> --resolution 1600x900` (plus any project-specific scene/args). `--write-movie` with `--fixed-fps` is an alternative for frame-accurate captures.
- Inspect existing autoloads/scripts for a weather, lighting, camera, or quality controller before adding new ones.

## Pipeline architecture

1. **WorldEnvironment / Environment**: sky, ambient, tonemapping, exposure, glow, SSR, SSAO/SSIL, volumetric fog.
2. **Scene materials**: `StandardMaterial3D`/`ORMMaterial3D`/`ShaderMaterial`; planar reflection is sampled in the wet-road shader.
3. **Lights and shadows**: `DirectionalLight3D` with PSSM + PCSS, contact shadows, SSAO.
4. **Particles/FogVolume** last in the scene; glow/tonemap happen in the environment/post stage.

- Tonemapping happens once in the Environment (`tonemap_mode`: ACES/AgX/Filmic; set `tonemap_exposure`). Do not apply a second tonemap in shaders. Keep `glow_hdr_threshold` in HDR scene-referred terms.
- Godot 4.6 changed glow defaults. After upgrading, start from the values below rather than old project values.

---

## Pass 1 — Lofting

- Prefer modeling lofts in Blender (loft/skin/subdivision) and importing glTF; for procedural parts, build an `ArrayMesh` with `SurfaceTool` or sweep profiles along a `Curve3D` (`sample_baked` + parallel-transport frames), connecting rings into quads.
- Use `SurfaceTool.generate_normals()` after indexing/welding; smooth groups for curved surfaces; real bevels or weighted normals for hard edges. `CSGPolygon3D`/`CSGShape3D` are fine for blockouts, not final hero surfaces (use `bake_static_mesh()` when done).
- `StandardMaterial3D` or `ORMMaterial3D`: `albedo_color`/`albedo_texture` unchanged, `roughness` 0.55–0.85, `metallic` 0 for paint/leather/rubber, `clearcoat_enabled = false`. Keep one material family per assembly.
- Keep imported meshes' LODs (`visibility_range_*`, `lod_bias`) intact; add a dense LOD0 only for the hero.

**Acceptance focus:** smooth silhouette, no visible seams, matte base, palette unchanged.

## Pass 2 — Clearcoat

```gdscript
var paint := StandardMaterial3D.new()
paint.albedo_texture = preload("res://materials/hero_paint_albedo.png") # unchanged
paint.roughness = 0.5
paint.metallic = 0.0
paint.clearcoat_enabled = true
paint.clearcoat = 1.0
paint.clearcoat_roughness = 0.04
# Optional: paint.clearcoat_gloss if your version exposes it; keep the coat thin.
```

- Environment sky: `PanoramaSkyMaterial` with an HDRI or a procedural `Sky` with `SkyMaterial`/shader; set `Environment.background_mode = Environment.BG_SKY`, `ambient_light_source` from sky/color, and add `ReflectionProbe` nodes near the hero. In 4.6+, reflection probes can be octahedral; check project settings.
- Keep the coat untinted and the base dielectric. Do not raise `metallic` on paint to fake gloss. For leather use lower clearcoat (0.25–0.5) and rougher coat; for glass/visor use low roughness/transmission-style material.
- After adding sky/probes, compare paint swatches in diffuse-lit areas; adjust `Environment.background_energy_multiplier`/probe intensity/exposure, not the paint albedo.

**Acceptance focus:** crisp colourless sky reflection, base hue unchanged, no double highlight, no glow in shadow.

## Pass 3 — Rigging

- Use `Skeleton3D` + `MeshInstance3D.skeleton`; for imported characters enable skinning in the import settings. Name bones by anatomy/mechanism.
- **IK contacts:** on 4.6+, add `TwoBoneIK3D` (limbs) / `FABRIK3D` / `CCDIK3D` as `SkeletonModifier3D` children of the `Skeleton3D`; set bone names, target nodes, and influence. On 4.4/4.5 use `BoneConstraint3D` helpers or legacy `SkeletonIK3D` where already present. Put planted contact targets (feet/pedals, hands/bars, knee slider/ground) in world/ground space and blend influence when contacts release.
- **Lean/hang-off:** drive pelvis translation + spine/chest rotation from cornering/action state in `_physics_process` or an `AnimationTree` blend; let IK pull the limbs to their targets. Avoid animating the whole character as one rigid lean.
- **Secondary motion:** `SpringBoneSimulator3D` (4.3+) for straps, hair, cables, coat tails; tune stiffness/damping and gravity, clamp stretch. For loose cloth panels, `SoftBody3D` with pinned points and collision bodies; keep vertex counts low and test stability (Jolt default in 4.6 may change feel—retune).
- **Leather folds:** use `SoftBody3D` panels, corrective blend shapes, or pose-driven normal maps/vertex compression at hips/knees/elbows. Ensure the fold response changes with the pose and does not slide as a static texture.
- Collision proxies: simple `StaticBody3D`/`RigidBody3D` capsules/boxes for seat, ground, and controls. Test extreme poses and left/right symmetry.

**Acceptance focus:** planted contacts, no sliding/penetration, no candy-wrapper joints, leather/cloth folds respond and collide, stable in motion.

## Pass 4 — Displacement

Godot 4 spatial shaders do **not** provide a tessellation stage. Use dense geometry near the camera:

1. **Dense chunked meshes + vertex displacement.** Build a high-density grid/chunk mesh (or use a subdivided `PlaneMesh` near the hero) with vertex spacing ≤1–2 cm at hero scale. Displace in a spatial shader:
   ```glsl
   shader_type spatial;
   uniform sampler2D height_tex : filter_linear_mipmap, repeat_enable;
   uniform float height_scale = 0.04;
   void vertex() {
       float h = texture(height_tex, UV * vec2(32.0)).r;
       VERTEX.y += (h - 0.5) * height_scale;
   }
   ```
   Derive normals from the same height field (normal map or finite differences in the shader). Keep `albedo` sampled from the original road texture, unchanged in hue. Use chunk LODs/visibility ranges so only the near field is dense.
2. **Pre-displaced meshes** for static hero sections: bake the height into vertex positions and normals offline, then ship a matching collision mesh.
3. **Parallax occlusion mapping** for mid/far road as a fallback tier; label it partial (no silhouette).
4. **Collision:** `HeightMapShape3D` (`map_data` from the same height field) or `ConcavePolygonShape3D` from the visible mesh; a `RayCast3D`/direct-space ray from the wheel/foot gives the contact height. Visual and collider must agree within ~1 cm.
5. **Ridged kerbs:** real ridged geometry (`ArrayMesh`/CSG baked) + `StaticBody3D` collision. On each ridge contact, apply a speed-scaled impulse to the vehicle `RigidBody3D` at the contact point (suspension-filtered), and a small camera response (`Camera3D` offset/shake script or an AnimationPlayer/Shake addon already in the project). Do not use a looping camera-noise animation as a substitute.

**Acceptance focus:** real stones/cracks at grazing angle, self-shadowing, matching collision, speed-dependent kerb shake, road hue unchanged.

## Pass 5 — Instancing

Use `MultiMeshInstance3D` + `MultiMesh` for static/variation crowds, foliage, debris, or units. For 40,000, split into spatial chunks (2,000–5,000) and outfit batches (8–16) so culling/LOD work per chunk.

```gdscript
var mm := MultiMesh.new()
mm.transform_format = MultiMesh.TRANSFORM_3D
mm.use_colors = true
mm.use_custom_data = true
mm.mesh = base_mesh
mm.instance_count = count
for i in count:
    mm.set_instance_transform(i, xform) # height scale around foot pivot
    mm.set_instance_color(i, palette_color)
    mm.set_instance_custom_data(i, Color(phase, speed, variant, 0.0))
multimesh_instance.multimesh = mm
```

- **Clothes:** one `MultiMesh` per outfit mesh/atlas batch; use `set_instance_color` for palette variation and `INSTANCE_CUSTOM.z` for variant/accessory selection. You cannot swap meshes per instance inside one MultiMesh.
- **Height:** non-uniform scale in the transform (0.90–1.10), pivot at feet.
- **Timing/animation:** use a `ShaderMaterial` on the MultiMesh (via `material_override`); in `vertex()` read `INSTANCE_CUSTOM` (custom data: phase, speed, variant) and `COLOR` (instance color). Animate limbs procedurally or sample a baked vertex-animation texture (VAT) using `phase + TIME * speed`; keep the base pose in `VERTEX`. For bulk updates from C#, `RenderingServer.multimesh_set_buffer` or `MultiMesh.set_buffer` avoids per-instance call overhead.
- **Chunks/LOD:** `visibility_range_begin/end`, `visibility_range_fade_mode`, `extra_cull_margin`, and a `custom_aabb` on the MultiMesh/GeometryInstance3D where needed. Only near chunks cast shadows; far chunks use a lower mesh or impostor. Watch alpha-scissor overdraw for hair/foliage.
- If units need full stateful simulation, keep the visible crowd in MultiMesh and simulate positions on the GPU/compute or in C# jobs; do not create 40,000 `Node3D`s.

**Acceptance focus:** 40,000 at high tier in budget, tens of draw calls, visible outfit/height/phase variation, no clone army, bounded shadows.

## Pass 6 — Raymarching

Two viable paths:

### A. Sky shader (clouds are sky only)

Use `shader_type sky;` on a `ShaderMaterial` assigned to the `Sky`. In `sky()`, march from the camera along `EYEDIR` through the cloud slab, light-march toward the sun (use `LIGHT0_DIRECTION`/`LIGHT0_COLOR` and verify orientation in your scene), and write `COLOR`. This is the cleanest path when clouds sit behind all geometry and you want the sky/probe to pick them up. Handle `AT_CUBEMAP_PASS`/radiance passes if your sky uses radiance maps; check the installed sky-shader built-ins.

### B. Full-screen pass (depth-aware)

For clouds in front of distant geometry or precise compositing, use a `ColorRect`/fullscreen quad with a `canvas_item` shader that samples `screen_texture` (`hint_screen_texture`) and `depth_texture` (`hint_depth_texture`). Pass the main camera's projection/view matrices as uniforms from a script (canvas shaders do not automatically expose 3D camera matrices). Reconstruct each pixel's world ray from `SCREEN_UV`, depth, inverse projection, and camera transform; march the cloud slab; composite over the scene colour. In 4.4+, a `CompositorEffect` (RenderingDevice compute) is the more native post-process route for a production pipeline.

- **Density:** 3D noise (`NoiseTexture3D`/`FastNoiseLite` baked, or procedural hash/fbm), height profile, coverage threshold, wind. Light steps accumulate optical depth; shade with Beer–Lambert + a forward/back phase mix. Jitter + temporal blend/dither to avoid banding.
- **Mist:** `FogVolume` + `FogMaterial` (density, albedo, emission, height falloff, edge fade) with `Environment.volumetric_fog_enabled = true` is excellent for low ground mist and storm haze. Remember 4.6 fog blends brighter; retune density/energy.
- **Same total light:** record the frame mean/median and a mid-grey swatch before clouds; after enabling, tune cloud/sky energy, `DirectionalLight3D.light_energy`, ambient, and `Environment.tonemap_exposure` only as needed so overall luminance stays within tolerance. Godot 4.6's glow/fog changes can shift brightness—measure, don't guess.
- Half-res/upsample or a lower step count on lower tiers.

**Acceptance focus:** volume/parallax, self-shadowed cloud bases, no flat skybox, no banding, luminance and palette match pre-cloud baseline.

## Pass 7 — Shadows

```gdscript
sun.shadow_enabled = true
sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
sun.directional_shadow_max_distance = 120.0
sun.directional_shadow_split_1 = 0.08
sun.directional_shadow_split_2 = 0.22
sun.directional_shadow_split_3 = 0.50
sun.directional_shadow_blend_splits = true
sun.directional_shadow_fade_start = 0.9
sun.shadow_bias = 0.03
sun.shadow_normal_bias = 1.5
sun.shadow_blur = 1.0
sun.light_angular_distance = 0.5 # degrees: PCSS contact-hardening (costly)
```

- Values are starting points in Godot's usual unit scale; tune bias by inspecting contact. Prefer normal bias over large depth bias to avoid peter-panning.
- `light_angular_distance > 0` enables PCSS contact-hardening shadows on the directional light: sharp near the occluder, softer farther away. It is expensive—enable only on the sun/key light, and expose a quality toggle that sets it to `0.0` on lower tiers. `OmniLight3D`/`SpotLight3D` use `light_size` similarly; `AreaLight3D` (4.7) uses PCSS shadows.
- Enable project contact shadows: **Project Settings → Rendering → Lights and Shadows → Contact Shadow** (and the per-light contact shadow setting), then verify the project.godot key names in the installed version. Contact shadows are screen-space and complement, not replace, shadow maps.
- Environment: `ssao_enabled = true`, `ssao_radius`, `ssao_intensity`, `ssao_power`, `ssao_light_affect` for underside/contact darkening; optional SSIL. `VoxelGI`/`SDFGI`/`LightmapGI` help indirect grounding.
- Add a soft contact shadow under the hero/contact points if needed (a transparent `Decal` or multiply-blended quad with a radial-gradient texture). Keep it subtle and attached.
- Shadow atlas/quality: `RenderingServer.directional_shadow_atlas_set_size(4096, true)`, `RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)` or project settings. Watch VRAM/perf.

**Acceptance focus:** crisp attached contact, softer with distance, dark underside, no acne/peter-panning, no cascade seam, sun direction consistent.

## Pass 8 — Reflections (storm/wet)

- **Environment SSR (4.6 overhauled):** `Environment.ssr_enabled = true`, `ssr_max_steps` 64–128, `ssr_fade_in`/`ssr_fade_out`, `ssr_depth_tolerance`. SSR only reflects what is on screen and is limited by roughness; use it for general wet walls/floors and as fallback.
- **Reflection probes:** add `ReflectionProbe` nodes near the hero (`update_mode = UPDATE_ALWAYS` for dynamic scenes, `size` covering the area, `box_projection` as appropriate, `enable_shadows`). Good for broad wet sheen; not a precise planar mirror of the hero.
- **Planar reflection for the hero road (SubViewport + mirrored camera):**
  1. Create a `SubViewport` at half resolution, `render_target_update_mode = UPDATE_ALWAYS`; add a second `Camera3D` (reflection camera) with the same FOV/near/far and a `cull_mask` that excludes the road and particles.
  2. Each frame, mirror the main camera across the road plane. For a horizontal plane at `y = road_y`, mirror position `(x, 2*road_y - y, z)` and mirror the basis across the plane (a common setup for `y=0` is `basis = cam.global_transform.basis.scaled(Vector3(1, -1, 1))`; verify winding/culling and flip face culling or use a clip method if faces render inside-out).
  3. The road uses a `ShaderMaterial`: pass the reflection `ViewportTexture` and the reflection camera's view-projection matrix (`mirror_cam.projection_matrix * mirror_cam.global_transform.affine_inverse()`). In `vertex()`, compute clip-space reflection coordinates from world position; in `fragment()`, divide by `w`, map to UV, and sample. Verify V orientation (render targets often need a flip); test with a colored quad first.
  4. Because Godot's `Camera3D` has no exposed oblique near plane, geometry below the road may appear in the reflection. Exclude below-ground objects via layers/cull mask, keep the road above ground, or clip in the reflection shader/CompositorEffect. Document the limitation.
  5. Keep the reflection target linear; composite in the wet-road shader before the environment's glow/tonemap. Do not double-tonemap.
- **Wet shader:** `wetness` uniform (0–1) darkens road albedo (`mix(1.0, 0.42, wetness)`, preserve hue), puddle mask (noise/vertex paint/low spots) drives roughness (`0.02–0.08` puddles, `0.25–0.45` damp), ripple normal map/rain rings distort reflection UV, Fresnel mix, reflection blur outside puddles. Lamps must be actual emissive meshes/lights so they appear in the reflection.
- **Storm state:** darken/flatten sky and sun, keep accent palette; enable rain and spray. 4.6 volumetric fog/glow changes may require retuning storm brightness.
- If a planar reflection addon (e.g., PlanarReflector) is already installed, use it; do not add a GDExtension dependency for a one-off skill run unless the user approves.

**Acceptance focus:** real scene reflected (hero, trees, lamps), ripples break the mirror, puddles vs damp asphalt differ, wet road darkens without hue shift, no double tonemap.

## Pass 9 — Particles

- Use `GPUParticles3D` with `amount` 5,000–20,000 per trailing contact at high tier, `lifetime` 0.6–1.8, `local_coords = false`, `randomness` > 0, `visibility_aabb` sized to the plume. `draw_pass_1` is a `QuadMesh`/custom mesh.
- **Process:** `ParticleProcessMaterial`: `emission_shape` (box/sphere/ring at the contact patch), `direction`, `spread`, `initial_velocity_min/max` scaled with speed, `gravity`, `damping_min/max`, `scale_min/max`, `scale_curve`, `color_ramp`, `turbulence_enabled` + noise strength/scale for curl, and collision mode. 3D collision uses `GPUParticlesCollisionBox3D`/`Sphere3D`/`HeightField3D`/`SDF3D` (particles do not collide with `PhysicsBody3D` directly). Use `sub_emitter` + `sub_emitter_mode = SUB_EMITTER_AT_COLLISION` to spawn ground splash/mist.
- **Stretch:** set `GPUParticles3D.transform_align = TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY` (or `Y_TO_VELOCITY`) and orient the quad so its long axis is Y; this aligns particles with velocity. For speed-dependent stretch and full control, write a custom `shader_type particles` process shader that sets `TRANSFORM`/`CUSTOM` from `VELOCITY`, and a spatial shader for the draw pass. Godot 4.7 adds `use_scale_3d`/`use_rotation_3d`; verify property names in your version.
- **Backlight:** a custom spatial `ShaderMaterial` with additive/premultiplied alpha, depth write off, soft depth fade, and a forward-scatter term using a sun-direction uniform (`pow(max(dot(view_dir, -sun_dir), 0.0), 8.0)`), plus a wrap term and slightly darker dense core. Alternatively `StandardMaterial3D` with `billboard_mode = BILLBOARD_PARTICLES`, `billboard_keep_scale = true`, `shading_mode = SHADING_MODE_PER_PIXEL`, `backlight_enabled = true`, `backlight = sun colour`, alpha blend + no depth write. For the full look, prefer the custom shader; keep only highlights above 1.0 so pass 10 blooms just those.
- **Mist:** a second `GPUParticles3D` of large, slow, low-alpha sprites near the ground, plus a low `FogVolume` (FogMaterial) or `Environment.volumetric_fog` for ground haze. Avoid full-screen fog density; keep mist local to the trailing plume.
- **Overdraw/perf:** cap mist size/count, shorten lifetimes, cull behind the camera, and scale `amount` with quality. `GPUParticles3D` runs on the GPU; check `visibility_aabb` and `fixed_fps`/`interpolate` settings.

**Acceptance focus:** dense tails, individual stretched drops at 100%, low ground mist, backlit rim toward the light, soft depth fade, bounded overdraw.

## Pass 10 — Bloom (sunbreak)

```gdscript
env.glow_enabled = true
env.glow_intensity = 0.5          # 4.6 defaults changed; start here and tune
env.glow_strength = 1.0
env.glow_bloom = 0.0              # do NOT lift all pixels
env.glow_hdr_threshold = 1.1      # only values above this glow
env.glow_hdr_scale = 2.0
env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE # or SCREEN; test 4.6+
env.glow_levels/2 = 0.0
env.glow_levels/3 = 0.7
env.glow_levels/4 = 0.4
env.glow_levels/5 = 0.2
env.glow_levels/6 = 0.0
env.glow_levels/7 = 0.0
env.glow_normalized = true
env.tonemap_mode = Environment.TONE_MAPPER_ACES # or AGX; keep one
```

- Exact glow level keys/properties may be edited in the inspector as `glow_levels/1..7`; the point is a tight multi-scale glow, not the widest levels. In 4.6+, glow blends before tonemapping and defaults are brighter—start lower and verify.
- **Sunbreak state:** open the cloud coverage toward the sun, set the `DirectionalLight3D` low (2–10°) straight ahead of the hero camera, warm its colour, keep wetness at 1, and update planar reflection/particles/probes to the new sun direction. Lock or bracket `tonemap_exposure` for captures.
- **Darks:** `glow_bloom = 0.0`, no additive global fog after glow, no exposure lift to compensate. Compare pre-bloom/post-bloom histograms (p1 ≤2/255, p5 ≤3/255, median ±5%). A temporary debug environment with bloom-only output (or a copy of the scene with `glow_blend_mode` and low threshold) helps inspect where glow energy lands.
- Avoid heavy `adjustment_*` contrast/saturation grading as a substitute for lighting.

**Acceptance focus:** low sun ahead, only brightest glow, darks stay dark, sun direction consistent across shadows/reflections/particles, highlights roll off.

---

## Verification and performance in Godot

- Add a capture/quality harness (autoload or scene script) exposing `set_act("dry"|"storm"|"sunbreak")`, `set_camera_preset(name)`, `set_tier(name)`, `set_paused(bool)`, and `save_evidence(path)`. Keep it gated to debug builds or a command-line flag.
- Use `RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)` and the other `RenderingServer.RENDERING_INFO_*` counters, plus `Performance.get_monitor(Performance.TIME_FPS)` / frame time, to record draw calls, primitives, video memory, and FPS per act.
- Use `--write-movie` with a fixed FPS and a short frame range for deterministic animation/particle captures, or the harness above for stills. Confirm the game window is actually rendering (not headless dummy).
- Watch for shader compile errors and Godot warnings in the output; a pass with compile errors is not done.
- Forward+ is the reference path. If the game ships Mobile/Compatibility, document which passes are reduced or unavailable (SSR, volumetric fog, advanced glow, etc.) and test on the actual target renderer.

# Three.js Adapter (r183–r188)

For browser games built with Three.js, React Three Fiber (`@react-three/fiber`), or a wrapper around `three`. Check the installed revision before using any API below: `npm ls three`, `console.log(THREE.REVISION)`, or `window.__THREE__`. The Three.js WebGPU/TSL layer changes almost every release.

## Version facts that affect this skill (r183–r188)

| Revision | Change | Consequence for `/realistic` |
|---|---|---|
| r183 | `PostProcessing` renamed to `RenderPipeline`; `Clock` deprecated in favor of `Timer`. | Use `RenderPipeline` on the WebGPU path; read the installed migration notes. |
| r184 | TSL/node materials usable with `WebGLRenderer` through a compatibility layer. | Do not assume every TSL addon works identically on the WebGL backend; test. |
| r185 | WebGPU premultiplied-alpha behaviour changed; clustered lighting. | Set an opaque background/clear colour if particle blending looks wrong on WebGPU. |
| r186 | `PCFSoftShadowMap` removed (warns/falls back to `PCFShadowMap`, which is soft); `SunLight` addon with cascaded shadows for both renderers; `rangeFog`/`viewportResolution` TSL exports removed. | Use `THREE.PCFShadowMap`; prefer `SunLight` or CSM; update old TSL imports. |
| r187 | PMREM environment maps rebuilt; EON rough diffuse in `MeshPhysicalMaterial`. | Environment-lit materials can shift slightly; re-check palette after upgrading. |
| r188 | `SSRPass` and `ReflectorForSSRPass` removed; WebGPU `ssr()` node available; WebGL has no bundled SSR. | On WebGL use planar `Reflector`/custom RT; on WebGPU use `ssr()`/`reflector()`. |

## Recon and automation boundary

- Fully code-editable: scenes, materials, shaders, post chain, weather controller, capture harness.
- Capture with the project's existing dev server and Playwright/Puppeteer at a fixed viewport, device scale factor, and clock. Expose a debug hook such as `window.__REALISTIC__ = { setAct, setCamera, setTier, setPaused, captureState }` so captures are repeatable.
- Inspect `package.json` scripts for `dev`, `build`, `preview`, `test`, and existing screenshot tooling. Do not introduce a second framework (e.g., do not add `@react-three/postprocessing` to a vanilla project).
- If the game uses React Three Fiber, keep changes inside the existing component tree and `useFrame`; for a quick wet-ground material, `@react-three/drei`'s `MeshReflectorMaterial` is acceptable only if drei is already installed and version-compatible. Otherwise use the recipes below.

## Pipeline architecture

Choose one path and stay on it:

### WebGLRenderer path

```js
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping; // or ACESFilmicToneMapping; set once
renderer.toneMappingExposure = 1.0;

const target = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 });
const composer = new EffectComposer(renderer, target);
composer.addPass(new RenderPass(scene, camera));
// AO, cloud raymarch pass, bloom pass go here in linear HDR
composer.addPass(new UnrealBloomPass(new THREE.Vector2(w, h), 0.35, 0.4, 1.1));
composer.addPass(new OutputPass()); // tone mapping + sRGB conversion, exactly once
```

- Do not tone-map or convert to sRGB inside custom passes if `OutputPass` is last.
- HDR buffers are required for bloom thresholding; keep `HalfFloatType`.
- Planar reflections are rendered to their own linear HDR target inside the scene pass, not as a separate composer effect.

### WebGPURenderer path

```js
import * as THREE from 'three/webgpu';
import { pass } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';

const renderer = new THREE.WebGPURenderer({ antialias: true });
await renderer.init();
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;
scene.background = new THREE.Color(0x0b0d10); // WebGPU canvas is transparent by default

const pipeline = new THREE.RenderPipeline(renderer);
const scenePass = pass(scene, camera);
const sceneColor = scenePass.getTextureNode('output');
const bloomPass = bloom(sceneColor, 0.35, 0.4, 1.1); // returns glow only; add it
pipeline.outputNode = sceneColor.add(bloomPass);
renderer.setAnimationLoop(() => pipeline.render());
```

- `RenderPipeline` applies the final output transform once by default; do not add `OutputPass` or tone-map inside TSL effects.
- WebGPURenderer falls back to WebGL 2 where WebGPU is unavailable; test both backends if the project targets both.
- If the project is on an older revision and still uses `PostProcessing`, the node-graph pattern is the same; verify the class/import names.

---

## Pass 1 — Lofting

- Prefer a custom loft over `BoxGeometry`/`CylinderGeometry` stacks. A compact pattern: define stations along a `CatmullRomCurve3`, build a superellipse/spline ring per station in a stable frame, connect rings with quads, compute UVs from arc length and ring parameter.
- `curve.computeFrenetFrames(segments, closed)` is convenient but can twist at inflection points; for automotive bodies or limbs with reversing curvature, use parallel-transport frames instead.
- Merge per-assembly parts with `mergeGeometries` from `three/addons/utils/BufferGeometryUtils.js`; weld with `mergeVertices`; use `toCreasedNormals` for weighted-looking hard edges or model real bevels.
- Use one `MeshPhysicalMaterial`/`MeshStandardMaterial` per assembly, `roughness: 0.6–0.85`, `metalness: 0` for paint/leather/rubber, `clearcoat: 0`. No baked highlights, no env-boosted gloss yet.

```js
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

function superellipse(a, b, n, seg) {
  const pts = [];
  for (let i = 0; i < seg; i++) {
    const t = (i / seg) * Math.PI * 2;
    const c = Math.cos(t), s = Math.sin(t);
    pts.push(new THREE.Vector2(
      a * Math.sign(c) * Math.pow(Math.abs(c), 2 / n),
      b * Math.sign(s) * Math.pow(Math.abs(s), 2 / n)
    ));
  }
  return pts;
}

// Loft rings along a curve using its frames; stations carry {u, a, b, n, offset}.
// Build positions/uvs/indices, then:
// const geo = new THREE.BufferGeometry(); /* set attributes */
// geo.setIndex(indices); geo.computeVertexNormals();
// mergeVertices(geo, 1e-4); // optional weld before normal generation
```

**Acceptance focus:** smooth silhouette at grazing angle, no z-fighting seams, matte base, palette unchanged.

## Pass 2 — Clearcoat

```js
const paint = new THREE.MeshPhysicalMaterial({
  color: 0x9b1c1c,          // keep the existing base colour / map
  map: baseColorTexture,
  roughness: 0.5,           // rough base under the varnish
  metalness: 0.0,           // paint is dielectric
  clearcoat: 1.0,
  clearcoatRoughness: 0.04, // thin, sharp sky reflection
  ior: 1.5,
  envMapIntensity: 1.0,
});
```

- Environment: load an HDRI/EXR with `RGBELoader`/`EXRLoader`, prefilter with `PMREMGenerator.fromEquirectangular`, and assign `scene.environment`; or use `PMREMGenerator.fromScene` with the game's sky. Keep `scene.environmentIntensity` controlled.
- Do not set `metalness` high to make paint shiny. Keep the coat untinted. Use `clearcoatNormalMap` only for real varnish orange-peel, not to fake form.
- For glass/visor, use `MeshPhysicalMaterial` transmission/thickness/ior or a dark dielectric with low roughness; for leather, a lower clearcoat weight and higher coat roughness.
- r187 changed PMREM internals; after upgrading, re-sample paint swatches and re-tune `envMapIntensity`/exposure rather than recolouring the paint.

**Acceptance focus:** sharp colourless sky reflection, base hue unchanged, no double highlights, no coat glow in shadow.

## Pass 3 — Rigging

- Load or build a `SkinnedMesh` + `Skeleton`/`Bone` hierarchy. Use `GLTFLoader` for rigged assets and `AnimationMixer` for clips; keep the existing rig if the game already has one.
- Plant contacts with `CCDIKSolver` from `three/addons/kinematics/CCDIKSolver.js` (and `CCDIKHelper` for debugging). Solve hands to bars/weapon, feet to pegs/ground, and knee/lean targets to the ground plane. Re-solve after the animation update and before rendering.
- Hang-off/lean: drive pelvis translation + spine/chest counter-rotation from the same input that drives cornering/acceleration. Blend the IK weight out when a contact releases.
- Cloth/leather: Three.js has no built-in cloth. Use a small verlet/XPBD solver on a cloth panel mesh, a physics library already in the project (Rapier/Cannon/Ammo), or pose-space corrective blend shapes. Keep collision proxies simple (capsules/boxes); pin cloth at seams; cap vertex count and substeps.
- Secondary motion for straps/cables/hair: spring bones or a damped verlet chain updated in `useFrame`/the render loop, clamped and frame-rate independent.
- Use a debug skeleton helper only during development; remove or gate it for captures.

**Acceptance focus:** real skeleton, planted contacts, no candy-wrapper joints, leather/cloth folds respond to pose and do not clip.

## Pass 4 — Displacement

Three.js/WebGL has no geometry tessellation stage for standard materials. Options, best first:

1. **Pre-displaced / dense chunked meshes.** Generate a dense grid near the camera (vertex spacing ≤1–2 cm in world units at hero scale), displace vertices from a height field on the CPU or in a vertex shader, compute normals from the height field, and swap chunks/LODs by distance. Keep the road albedo texture untouched.
2. **`displacementMap` on a dense `MeshStandardMaterial`.** `displacementMap` (red channel) + `displacementScale`/`displacementBias` moves vertices along normals; it needs dense geometry and only displaces, so combine with a normal map derived from the same height. Use for mid-field, not for 2 cm stones on a 1 m grid.
3. **Custom vertex displacement.** `onBeforeCompile` or a `ShaderMaterial`/TSL `positionNode` samples a height texture in the vertex shader. Update normals via a derived normal map or finite differences; keep the same height source for collision.
4. **Parallax occlusion mapping (fallback).** Convincing at grazing angles for cracks but not true silhouette displacement; label it as a lower tier.

Kerbs: build real ridged geometry strips with a matching collision surface (or height function). On wheel contact, raycast/query the ridge height at the contact point and apply a speed-scaled, low-pass-filtered vertical impulse to the vehicle chassis plus a subtle camera shake. Never use a looping camera-noise clip detached from the ridges.

**Acceptance focus:** real silhouette at grazing angle, self-shadowed stones, matching collision, ridged kerbs shake the vehicle, road hue unchanged.

## Pass 5 — Instancing

Use `InstancedMesh` for one geometry/material batch. Split the 40,000 into outfit batches and spatial chunks (2,000–5,000 each) so frustum culling and LOD work per chunk.

```js
const batch = new THREE.InstancedMesh(baseGeometry, outfitMaterial, count);
batch.instanceMatrix.setUsage(THREE.DynamicDrawUsage); // if transforms change
for (let i = 0; i < count; i++) {
  batch.setMatrixAt(i, matrix); // position, rotation, height scale (pivot at feet)
  batch.setColorAt(i, color);   // palette variation
}
batch.instanceMatrix.needsUpdate = true;
if (batch.instanceColor) batch.instanceColor.needsUpdate = true;
batch.computeBoundingSphere(); // after transforms are set
batch.castShadow = true;       // near chunks only
```

- **Clothes:** 8–16 `InstancedMesh` batches by outfit (mesh + atlas). Add `instanceColor` tinting and optional accessory batches; do not try to vary geometry per instance in one mesh.
- **Height:** non-uniform scale in each instance matrix (0.9–1.1), feet as pivot.
- **Timing:** add per-instance attributes (`aPhase`, `aSpeed`, `aVariant`) via `InstancedBufferAttribute` on an `InstancedBufferGeometry`, or inject attributes through `onBeforeCompile`; animate limbs in the vertex shader with a baked VAT or procedural swing. For a stateful crowd, use GPUComputationRenderer (WebGL) or TSL compute (WebGPU) and feed results into instance matrices/attributes.
- **VAT approach:** bake the walk/idle cycle into a 2D texture (bone matrices or vertex positions), sample at `frame = fract(phase + time * speed) * frameCount`, blend between frames. All instances can share one texture and one material.
- **Shadows/LOD:** only near chunks cast shadows; switch to a lower-detail mesh or impostor at distance; set `visibility`/chunk LOD and fade if needed. Watch alpha-tested overdraw.
- `BatchedMesh` can combine heterogeneous geometries with per-instance transforms, but check the installed revision's API and limits; grouping by outfit with `InstancedMesh` is simpler and predictable.

**Acceptance focus:** 40,000 visible at high tier within budget, tens of draw calls, varied outfits/heights/phases, no clone army, bounded shadows.

## Pass 6 — Raymarching

WebGL: add a full-screen cloud pass after the scene render and before bloom. It needs scene colour and depth; render the scene to an HDR `WebGLRenderTarget` with a `DepthTexture`, or use a custom `Pass` subclass with access to the composer's buffers. WebGPU: write a TSL node or use the scene pass colour/depth nodes.

Core shader structure (GLSL, WebGL):

```glsl
// uniforms: tDepth, inverseProjection, cameraWorld, sunDir, sunColor, skyColor, time, ...
vec3 ro = cameraWorldPos;
vec3 rd = normalize(worldRayFromScreenUv(vUv, inverseProjection, cameraWorld));
// slab intersection between cloudBase and cloudTop
float t0, t1; if (!raySlab(ro, rd, cloudBase, cloudTop, t0, t1)) { /* keep scene colour */ }
t0 = max(t0, 0.0);
float T = 1.0; vec3 L = vec3(0.0); float t = t0 + jitter * stepSize;
for (int i = 0; i < STEPS; i++) {
  vec3 p = ro + rd * t;
  float d = cloudDensity(p);                 // 3D fbm/Perlin-Worley, height profile, coverage
  if (d > 0.001) {
    float od = lightMarch(p, sunDir);        // optical depth toward sun
    float sunT = exp(-od * sigma);
    float phase = hgPhase(dot(rd, sunDir), 0.7) + 0.25 * hgPhase(dot(rd, sunDir), -0.3);
    vec3 S = sunColor * sunT * phase + skyColor * 0.25;
    float a = 1.0 - exp(-d * sigma * stepSize);
    L += T * a * S;
    T *= 1.0 - a;
    if (T < 0.01) break;
  }
  t += stepSize;
}
// occlude against scene depth, composite L over scene colour, dither
```

- Density: `fbm(p * scale + wind * time)` shaped by height (`smoothstep(base, base + h, p.y) * (1 - smoothstep(top - h, top, p.y))`), coverage threshold, and a 3D noise texture or procedural hash noise. `Data3DTexture` is supported in WebGL2; generate a tileable 3D Perlin-Worley volume once.
- Steps: 32–64 primary, 6–12 light steps at high; 16–32 / 4–6 medium. Half-res pass + depth-aware upsample, or full-res at lower steps. Use blue-noise jitter + temporal blend if you have a history buffer; otherwise dithering + half-res blur hides banding.
- Depth-aware compositing: compare the cloud sample depth with scene depth; skip or fade clouds behind geometry. If clouds are only in the sky, mask out pixels with scene depth < far plane.
- "Same total light": record pre-cloud frame mean/median and a mid-grey surface swatch. After enabling, tune `sunColor`, `skyColor`, cloud ambient, and optical depth so the frame luminance stays within ±5–8% and palette swatches hold. Do not change `renderer.toneMappingExposure` to compensate for a too-bright cloud pass.
- WebGPU/TSL: build the same march in a TSL function over `screenUV`; sample scene depth from the pass node, reconstruct the world ray with `cameraPosition`/`cameraWorldMatrix`/`inverseProjection`, and composite into `pipeline.outputNode` before `bloom`.

**Acceptance focus:** volumetric parallax and self-shadowing, no flat skybox, no banding, luminance and palette match pre-cloud baseline.

## Pass 7 — Shadows

- Renderer: `renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;` (r186+; `PCFSoftShadowMap` was removed). `VSMShadowMap` is an option but makes every receiver a caster and can light-leak.
- Sun: `SunLight` from `three/addons/lights/SunLight.js` (r186+, two cascades, works on WebGL and WebGPU after registration) or `CSM` from `three/addons/csm/CSM.js` for WebGL / `CSMShadowNode` for WebGPU. Call `csm.setupMaterial(material)` on every affected material (or use the SunLight integration), and `csm.update()` each frame. Tighten `maxFar`/cascade splits around the hero camera.
- Contact: add `GTAOPass` from `three/addons/postprocessing/GTAOPass.js` (verify import in the installed revision) or a precomputed AO map; add a local contact shadow under the hero/contact points (a soft radial-gradient `CanvasTexture` on a plane with multiply blending, slightly above the ground, or a capsule/ellipsoid shadow mesh).
- Bias: start with `shadow.bias` near `-0.0005` to `-0.0001` and `shadow.normalBias` around `0.02–0.05` in metre-scale scenes; tune by inspecting contact. `shadow.radius` widens PCF uniformly; use cascades + contact AO for the sharp-near/soft-far story, or a custom PCSS shader if the project needs physically growing penumbra. `CSM` exposes per-cascade lights; keep near-cascade map size high.
- Make sure `castShadow`/`receiveShadow` are set on the hero, ground, and major occluders. Add a small `shadow.camera` near/far range to avoid depth precision loss.
- Low sunbreak: shadow directions change with the sun; re-check cascade range and contact shadows after moving the light low.

**Acceptance focus:** crisp attached contact, softness grows with distance, dark underside, no acne/peter-panning, sun direction consistent.

## Pass 8 — Reflections (storm/wet)

**WebGL path (recommended for the hero road):** custom planar reflection target.

1. Create a mirrored `PerspectiveCamera` across the road plane. For a horizontal road at `y = roadY`, mirror the camera position (`y' = 2*roadY - y`), forward, and up vectors across the plane; copy FOV/aspect/near/far. Clip below the plane with an oblique near plane (use `Reflector`'s implementation as the reference for the projection-matrix adjustment), or hide below-ground geometry and cull layers.
2. Render the scene from the mirrored camera into a half-resolution linear HDR `WebGLRenderTarget` (`type: THREE.HalfFloatType`). Hide the road itself, particles, and other reflectors; keep the hero, trees/buildings, lamps, sky. Restore state after.
3. Compute the reflection projection matrix `textureMatrix = bias * mirrorCam.projectionMatrix * mirrorCam.matrixWorldInverse`; sample the reflection in the road shader with projective coordinates (`vRefl = textureMatrix * worldPos`; `texture2DProj(tReflection, vRefl)`).
4. In the road shader/material, drive everything from a `wetness` uniform (0 dry → 1 storm):
   - `albedo *= mix(1.0, 0.42, wetness)` (keep hue; tune multiplier);
   - puddle mask from low-frequency noise/vertex-painted mask + low spots; puddle roughness `0.02–0.08`, damp asphalt roughness `0.25–0.45`;
   - Fresnel mix between PBR road shading and reflection; stronger at grazing angles;
   - ripple normal from animated normal maps/procedural rain rings; distort reflection UV by `ripple.xz * strength` (stronger with distance), and blur reflection for damp areas (sample mip levels or a small multi-tap blur);
   - clamp reflection to a reasonable HDR range so glints don't explode before bloom.
5. If the project does not use a composer, `Reflector` from `three/addons/objects/Reflector.js` with a custom `shader` option is the fastest route. If the project uses `EffectComposer` + `OutputPass`, do not drop the stock `Reflector` mesh into the scene (its shader handles tone mapping/output; you can double tone-map); use the custom RT + linear material, or carefully disable the Reflector's output transform.
6. Layer SSR/probe fallback for non-planar wet surfaces (walls, rails) with an environment map or a reflection probe; `Reflector` only handles one plane. WebGL no longer ships `SSRPass` in r188.

**WebGPU path:** use `reflector()` from `three/tsl` for the planar mirror (`reflection.target` is the mirror plane; distort `reflection.uvNode` with ripple normals), or `ssr()` from `three/addons/tsl/display/SSRNode.js` for screen-space wet reflections. As of r188, `ssr()` traces a single-sampled mirror ray per pixel with spatial blur and no temporal history by default; transparent materials are skipped. For the hero ground, planar `reflector()` is still the more reliable mirror.

- **Storm state:** lower key energy, flatten/cool ambient, keep accent lights/emissives real and saturated; reduce sky brightness without crushing the hero. Reflect emissive lamps as actual geometry, not painted streaks.
- **Ripples:** animate normal maps/rings over time; rain-ring impacts can be procedural (`smoothstep` rings in world space) or a tiling normal map; perturb reflection lookup and roughness together.
- **Tone mapping:** keep the reflection target linear HDR; composite before bloom and tone-map once at the end.

**Acceptance focus:** actual scene reflected (hero, trees, lamps), mirror broken by ripples, puddles vs damp asphalt differ, wet road darkens without hue shift, no double tone mapping.

## Pass 9 — Particles

- **Stretched drops:** use an `InstancedBufferGeometry` (base quad) + `ShaderMaterial`, or `InstancedMesh` with a custom vertex shader. Avoid `Points` for the main plume—points cannot stretch along velocity. Reserve `Points` for tiny distant mist.
- Per-instance attributes: `aSeed`, `aOrigin` (contact patch), `aVelocity0` (or compute from emitter speed), plus uniforms for time, gravity, drag, sun direction/colour, camera. Analytic motion in the vertex shader (`p = origin + v0 * t + 0.5 * g * t²`, with drag approximation) avoids CPU updates; add curl/turbulence noise if needed. For stateful ground collisions, use GPUComputationRenderer or compute.
- Build the streak in view space: take the velocity direction `vDir`, the view direction `toCam`, and construct a billboard whose long axis follows the screen-projected velocity; scale length with speed (`len = width * (1 + k * speed)`), width stays small. Rotate around the velocity axis to face the camera.
- **Backlighting:** compute `fwd = pow(max(dot(viewDir, -sunDir), 0.0), 8.0)` and a wrap term; multiply sun colour by `(ambient + sun * (wrap + fwd * k))`; brighten thin/fast droplets and keep the dense core slightly darker. Output HDR values above 1.0 only for the brightest backlit highlights.
- **Mist:** a second particle system of large, slow, low-alpha soft sprites or a small volumetric/fog layer near the ground; depth-fade against scene depth, no depth write.
- **Blending:** premultiplied alpha or additive for glints; sort or use order-independent soft blending for mist. On WebGPU, set an opaque background/clear colour if premultiplied alpha looks wrong (r185 change).
- Emit from each trailing contact; scale emission with speed/slip/wetness; stop when dry/stopped. Use sub-emitters/ground splash if the engine setup supports it; otherwise spawn mist near the ground.

**Acceptance focus:** dense tails, individual stretched drops at 100% zoom, low mist, rim-lit toward the light, soft depth fade, bounded overdraw.

## Pass 10 — Bloom (sunbreak)

- **WebGL:** `UnrealBloomPass(resolution, strength, radius, threshold)` on the HDR composer before `OutputPass`. Start around `strength 0.25–0.5`, `radius 0.3–0.5`, `threshold 1.0–1.4` linear; tune with exposure. Only sun, glints, backlit spray rims, and emissives should cross the threshold.
- **WebGPU:** `bloom(sceneColor, strength, radius, threshold)` added to the scene colour before the pipeline's single output transform.
- **Sunbreak state:** open cloud density toward the sun, place the directional light low (2–10°) straight ahead of the hero camera, warm the key, keep the wet ground. Update planar reflection, probes, shadow direction, and particle backlight direction together.
- **Exposure:** lock or bracket exposure for the shot; expose so the sun/glints have headroom above 1.0 and the hero still reads. Prefer AgX or ACES tone mapping consistently. Do not let auto-exposure pump between captures.
- **Darks:** no global bloom lift, no added fog after bloom, no whole-frame exposure lift. Compare pre-bloom and post-bloom histograms: p1 within ≤2/255, p5 within ≤3/255, median within ±5%. Check a bloom-only debug output to confirm energy is local to bright sources.
- Optional subtle lens effects only if the game already uses them; skip heavy lens dirt/chromatic aberration.

**Acceptance focus:** low sun ahead, only brightest glow, darks stay dark, sun consistent across shadows/reflections/backlight, no clipped white disc.

---

## Verification and performance in Three.js

- Expose `window.__REALISTIC__` with `setAct('dry'|'storm'|'sunbreak')`, `setCamera(name)`, `setTier('high'|'medium'|'low')`, `setPaused(bool)`, `setTime(seconds)` and a `stats()` returning `renderer.info.render` (calls, triangles), active tier, and current weather. This makes screenshot capture and A/B checks deterministic.
- Capture with Playwright at a fixed viewport (e.g., 1600×900, `deviceScaleFactor: 1`), wait for the debug hook to report a settled frame, and save PNGs to `docs/realistic/`. Disable UI overlays or keep them identical across captures.
- Collect console errors/warnings; watch for deprecated `PCFSoftShadowMap`, removed `SSRPass`, old TSL exports, and shader compile failures. A pass with shader compile errors is not done.
- Profile with the browser performance tools: CPU frame time, GPU time if available, draw calls, triangles, texture memory. Pass 5 should show tens of draw calls, not 40,000. Pass 6/8/9 are fill-rate heavy: test at the target resolution and record half-res/tier settings.
- Keep `renderer.setPixelRatio(Math.min(devicePixelRatio, 2))` or the project's existing cap; do not let captures silently run at 3× DPR.

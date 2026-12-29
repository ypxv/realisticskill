# The Ten Passes — Specification

Each pass states what must be true, why it reads as real, a universal recipe, starting values, acceptance checks, and fixes for common failures. Starting values are ratios or scale-relative hints, not universal constants: tune them to the game's world units, exposure, and target hardware. Engine API recipes live in `references/engines/`.

The order is part of the method. Passes 1–7 build the dry world; passes 8–9 are the weather turn; pass 10 is the clouds opening. A later pass may not be used to excuse a failed earlier one.

---

## Pass 1 — Lofting

**Outcome:** Draw smooth cross-sections along every part of the hero subject and stretch one skin over them. Same paint, all matte.

**Why it reads real:** Real manufactured and biological forms rarely change direction abruptly. Continuous curvature catches highlights as long, moving lines; flat-shaded primitives and faceted tubes read as low-poly immediately, especially in silhouette and at grazing angles.

### Recipe

1. **Find the flow lines.** Identify the main axis and stations of each part: nose to tail, shoulder to cuff, root to tip, arch to keystone. Mark where the cross-section changes character (wide to narrow, round to square, thick to thin).
2. **Design cross-sections, not boxes.** Define each station as a closed profile: superellipse for rounded-rectangular sections, spline loop for organic or automotive sections, custom polygon with controlled corner radii for hard-surface parts. Store width, height, squareness, centre offset, and twist per station.
3. **Loft with stable frames.** Sweep the profiles along a smooth path using parallel-transport frames (not raw Frenet frames, which flip at inflection points). Connect stations with quads; keep consistent winding and UV direction.
4. **Control continuity.** Aim for tangent continuity at every station and curvature continuity at visible seams. Use more stations where curvature changes quickly; fewer where the form is straight. Split into separate panels only where a real seam, gap, or material change exists.
5. **One skin per assembly.** Merge co-located vertices, weld seams, remove internal faces, and avoid overlapping shells that z-fight. Keep separate meshes for genuinely separate parts (panels, tyres, glass, trim) so later passes can address them.
6. **Shade for the form.** Use smooth normals on curved regions and weighted/bevelled normals on hard edges. Crease only intentional edges. Bevels should catch a thin line of light, not look like filets on every corner.
7. **Matte base material.** Apply one paint/material family per assembly. Keep the base matte: medium-high roughness, no clearcoat, no baked highlights, no environment-boosted gloss. Pass 2 adds the varnish; pass 1 must already look solid without it.

### Starting points

| Control | Starting range | Notes |
|---|---|---|
| Stations per major part | 8–24 | More near curvature changes; spline-interpolate between authored stations. |
| Radial segments | 24–64 | Enough that the silhouette is smooth at the closest gameplay camera. |
| Hard-edge crease | 35–60° | Below this, smooth; above, keep a deliberate crease or bevel. |
| Bevel width | 2–8 mm on vehicles/props; 1–3% of part size | Must be visible at hero distance, not just in wireframe. |
| Base roughness | 0.55–0.85 | Matte paint, rubber, primer, raw cast metal. |
| Base metalness | 0 for paint/leather/rubber; 0.7–1.0 for bare metal | Do not use metalness to make paint look shiny. |

### Acceptance checks

- [ ] The silhouette is smooth at the hero camera and at a grazing angle; no unintended straight facets or kinks.
- [ ] No visible seams, cracks, z-fighting, or shading discontinuities on continuous surfaces.
- [ ] One continuous skin per assembly; part count and material count are deliberate, not accidental.
- [ ] All hero paint is matte at this stage; no clearcoat or baked highlight is hiding form problems.
- [ ] Baseline paint colours and decals are unchanged; the subject is recognisably the same asset.
- [ ] Geometry budget and frame time are recorded; LOD0 is the only tier that needs full station density.

### Failure fixes

- **Faceted silhouette:** increase radial segments or stations, check that normals are smooth across shared vertices, and inspect the mesh with flat shading to find missing stations.
- **Twisting/pinching along a sweep:** replace Frenet frames with parallel transport, and keep profile orientation consistent.
- **Seams or z-fighting:** weld vertices, remove internal faces, offset overlapping panels by a real gap or thickness, not by a large floating offset.
- **Looks like plastic already:** reduce specular/roughness before adding clearcoat; a matte base with strong form reads better than gloss hiding flat shapes.

---

## Pass 2 — Clearcoat

**Outcome:** Coloured paint under a thin clear varnish with its own sharp sky reflection. No colour changes.

**Why it reads real:** Automotive paint, lacquered wood, glazed ceramic, and polished leather are layered: a coloured, relatively rough base scatters light, while a thin dielectric film on top reflects the environment sharply and almost untinted. A single glossy lobe cannot produce both the saturated base and the crisp, colourless sky reflection.

### Recipe

1. **Separate base and coat.** Keep the existing base colour/albedo texture. Add a second specular lobe for the clearcoat: dielectric, untinted, thin, smooth. Do not move base colour into the coat or tint the coat to match the paint.
2. **Tune the coat, not the base.** Coat weight near full on painted surfaces; coat roughness very low; coat IOR around 1.5. Keep the base rougher so the two lobes are distinguishable. Use the base normal for the coat unless the varnish has its own orange-peel texture.
3. **Give it something real to reflect.** A sharp reflection needs a sky/HDRI or reflection probe with actual bright features. Update environment lighting and probes with the scene's sky; avoid a flat grey environment that makes the coat look like a dull sheen.
4. **Respect energy.** Keep metalness at zero for paint. Avoid stacking extra specular lights, fake highlights, or bloom on the coat. The reflection should be crisp but thin, with correct Fresnel behaviour at grazing angles.
5. **Hold the palette.** Compare base-colour swatches in diffuse-lit areas against the baseline at the same exposure. If the coat or environment shifts hue or saturation, fix the environment/tint/exposure rather than grading the image.
6. **Apply the same layer logic to other glossy surfaces.** Leather gets a softer coat; visors and glass get a smoother dielectric layer; ceramic and lacquered wood get a thin coat; bare metal gets no coat unless it is actually coated.

### Starting points

| Control | Painted surface | Soft leather / satin | Glass / visor |
|---|---|---|---|
| Clearcoat weight | 0.8–1.0 | 0.25–0.6 | 0.6–1.0 |
| Coat roughness | 0.03–0.08 | 0.12–0.25 | 0.02–0.06 |
| Base roughness | 0.35–0.6 | 0.45–0.7 | 0.05–0.2 (or transmission) |
| Base metalness | 0 | 0 | 0 |
| Coat IOR | ~1.5 | ~1.5 | ~1.5 |

### Acceptance checks

- [ ] A sharp, colourless reflection of the sky/lamps is visible on the coat and moves correctly with view and light direction.
- [ ] The base colour underneath is still saturated and unchanged; swatch comparison is within the tolerance in `qa-and-guardrails.md`.
- [ ] No metallic paint look, no double highlight from an extra fake specular layer, no coat glow in shadow.
- [ ] Coat is thin: highlights are crisp, not a broad milky sheen; coat roughness stays low unless the material is meant to be satin.
- [ ] Reflection is grounded in the actual environment (sky, lamps, probes), not a static painted highlight.

### Failure fixes

- **Looks like bare metal:** base metalness is too high, or the coat is tinted. Set base metalness to 0 and keep the coat untinted.
- **Colour shifted after adding coat:** environment tint, exposure, or a coat colour is wrong; fix those, not the base albedo.
- **Two competing highlights:** base roughness is too low, or a second specular light/baked highlight remains. Raise base roughness and remove the extra highlight.
- **No visible reflection:** environment is flat or the coat normal is broken. Add a real sky/probe and verify normals and reflection capture.

---

## Pass 3 — Rigging

**Outcome:** Give the animated subject a real skeleton. Hang off in bends, put the knee slider on the road, let leather fold.

**Why it reads real:** Weight and contact sell motion. A rigid mannequin leaning into a corner feels like a toy; a body whose hips shift, spine counter-rotates, inside knee finds the ground, hands follow the bars, and leather compresses at the hip reads as a person with mass.

### Recipe

1. **Build the real hierarchy.** Place joints where the body/mechanism actually bends. Root → pelvis → spine chain → chest → neck/head; clavicles → arms → hands; hips → legs → feet. For mechanisms, use hinges/sliders/ball joints that match the real degrees of freedom.
2. **Skin deliberately.** Paint weights so each vertex is influenced by the bones that should move it (normally at most four, normalised). Protect volumes around shoulders, hips, knees, and elbows; smooth weights across joints but keep hard mechanical parts rigid.
3. **Drive contacts with IK.** Identify the contact set for the pose: feet/pedals, hands/bars or weapon, knee slider/ground, hip/seat, shoulder/lean. Solve limb IK to those targets, then layer the lean/hang-off as a spine/pelvis offset driven by the cornering or action curve. The contact targets win; the body follows.
4. **Make secondary motion real.** Use spring bones, damped transforms, or lightweight cloth for straps, hair, cables, coat tails, and loose leather. Give cloth collision proxies so it rests on the body and seat instead of passing through.
5. **Fold the leather.** At joints, add either simulated cloth panels, corrective blend shapes, or pose-driven fold normals plus geometry compression. The fold pattern must change with the pose, not slide as a static texture. Add stitching/seam tension where panels pull.
6. **Check extremes and transitions.** Test the full lean/action range, idle-to-extreme blends, left/right symmetry, and loop seams. Verify contacts at the contact patch, not just at the skeleton root.
7. **Budget and LOD.** Limit cloth vertices and simulation frequency; bake or approximate folds at distance. Rigid mechanical links can stay simple; only hero joints need dense skinning and folds.

### Starting points

| Control | Starting hint |
|---|---|
| Skin influences | ≤4 per vertex, normalised; rigid props 1–2. |
| IK blend | 0.8–1.0 on planted contacts; blend out smoothly when the contact releases. |
| Lean/hang-off | Drive from lateral acceleration/steer; 40–70% of hip shift comes from pelvis, remainder from spine counter-rotation. |
| Cloth simulation | 30–60 Hz with 2–4 substeps; pinning at waist/shoulder seams; collisions on body/seat/ground. |
| Spring secondary | Low damping for loose straps, higher damping for heavy leather; clamp maximum stretch. |
| Fold response | Tied to joint bend and compression; fade out when the joint straightens. |

### Acceptance checks

- [ ] A real skeleton drives the subject; bones are visible/debuggable and named for the anatomy or mechanism.
- [ ] At the extreme lean/action pose, the inside knee/slider (or genre-equivalent contact) touches the ground plane with no gap and no penetration.
- [ ] Hands and feet stay on their controls through the motion; no sliding or popping at contact release.
- [ ] No candy-wrapper collapse, volume loss, or broken weights at shoulders, hips, knees, or elbows.
- [ ] Leather/cloth folds compress and release with the pose, collide with body/seat, and do not clip through.
- [ ] Secondary motion settles naturally and loops cleanly; no jitter, explosion, or frame-rate dependence.
- [ ] Rig and cloth stay within the frame budget at the active tier.

### Failure fixes

- **Contact slides:** the IK target is parented to the wrong space or the root moves without updating the target. Put the target in world/ground space for planted contacts.
- **Joint collapses:** weights are unbalanced or the bind pose is wrong. Re-paint weights, add helper/twist bones, or use dual-quaternion skinning where supported.
- **Cloth passes through the body:** add collision proxies, reduce timestep, increase solver iterations, and pin the cloth at seams.
- **Leather looks painted on:** folds are a static normal map. Add pose-driven compression/correctives or simulated panels at the bending joints.

---

## Pass 4 — Displacement

**Outcome:** Make the ground out of real stones and cracks, and the kerbs ridged so they shake the vehicle. Road colour stays.

**Why it reads real:** Grazing light reveals geometry. A flat plane with a normal map still has a straight silhouette and cannot self-shadow; real stones have height, cracks have depth, and ridged kerbs physically kick the wheel. Displacement is geometry first, shading second.

### Recipe

1. **Author a height field with multiple scales.** Combine large undulation, stone bodies, gaps between stones, cracks, and fine grit. Stones should have rounded tops and sharp crevices; cracks should cut below the surface. Use 16-bit height if available to avoid banding.
2. **Make it geometry where the camera can see it.** Use adaptive tessellation, dense tiled chunks near the camera, or pre-displaced meshes. Vertex spacing must resolve the smallest visible feature (roughly half the feature width). Outside the near field, blend to a normal map/parallax fallback without a visible seam.
3. **Derive shading from height.** Compute normals and ambient occlusion from the displacement field so the stones catch light consistently. Keep the existing road base-colour/albedo texture unchanged; displacement may add crevice occlusion but must not recolour the asphalt.
4. **Match collision to visuals.** Use the same height field for the physics surface. The contact point must sit on the stone/ridge the camera sees, not on a flat plane a few centimetres below it.
5. **Build kerbs as real ridges.** Give kerbs actual ridged geometry (pitch and amplitude in the table) and collision. Couple the ridged surface to the vehicle through contact: vertical impulse at the wheel contact patch, filtered through suspension, plus a small chassis/camera response tied to speed. Do not fake the shake with a generic camera noise loop.
6. **Tune by speed and scale.** At low speed the ridges should feel like texture; at speed they should produce rhythmic, speed-dependent shake. Clamp the impulse so it never launches or destabilises the vehicle.
7. **Preserve the look.** Sample the road colour before and after under the same lighting; stones/cracks may change micro-contrast, not hue.

### Starting points

| Feature | Size / amplitude | Geometry note |
|---|---|---|
| Stones | 3–12 cm wide, 1–4 cm high | Rounded, varied; visible silhouette at grazing angle. |
| Cracks | 2–8 mm wide, 5–20 mm deep | Dark crevices; continuous branching, not uniform noise. |
| Kerb ridges | 4–10 cm pitch, 1–3 cm amplitude | Real geometry plus collision; colour unchanged. |
| Near vertex spacing | ≤1–2 cm | Half the smallest visible stone/gap feature. |
| Collision tolerance | ≤1 cm mismatch | Contact point must agree with visible height. |
| Shake coupling | 20–80 Hz suspension/chassis, subtle camera | Amplitude rises with speed; clamp and smooth. |

### Acceptance checks

- [ ] At a grazing hero angle, the ground silhouette is broken by stones and cracks; it is visibly not a flat plane.
- [ ] Stones self-shadow and catch light on their tops; cracks read as depth, not just dark paint.
- [ ] Kerbs have physical ridges that visibly shake the vehicle/camera in a speed-dependent way, with no clipping or launch.
- [ ] Physics contact matches visible geometry within tolerance; no hovering or sinking at the contact patch.
- [ ] Road base colour swatches match the baseline; the pattern/hue of the asphalt is preserved.
- [ ] Near-to-far transition has no visible LOD seam or sudden flattening.
- [ ] Cost is bounded: dense geometry only near the camera, with a documented fallback for lower tiers.

### Failure fixes

- **Looks flat:** geometry is not displaced, or vertex spacing is too coarse. Dense near-field mesh/tessellation is required; normal maps alone are a fallback tier, not pass completion.
- **Shimmering/crawling stones:** normal map and displaced geometry disagree, or vertex density is near the Nyquist limit. Derive normals from the same height field and increase density.
- **Bike launches or jitters:** impulse is unfiltered or applied at the wrong contact point. Low-pass it through suspension, tie it to actual ridge crossings, and clamp.
- **Road colour changed:** displacement texture is tinting albedo or AO is too strong. Keep albedo separate and lighten crevice occlusion.
- **Collision mismatch:** visual mesh and collider use different height data. Share one height source for both.

---

## Pass 5 — Instancing

**Outcome:** Model one figure once and draw 40,000 of them with different clothes, heights, and timing.

**Why it reads real:** A crowd feels real when it is varied and asynchronous. The technique is GPU instancing at scale; the art is variation. The target count is a quality tier, not a reason to ship 40,000 clones.

### Recipe

1. **Build a modular base.** One rigged/animated base mesh plus modular clothing sets, hair/headgear, and accessories. Target 8–16 visually distinct outfit combinations rather than 40,000 unique meshes.
2. **Pack variation data per instance.** Per-instance transform (position, rotation, height scale), outfit/batch ID, colour/palette variation, animation phase offset, speed variation, and LOD/fade data. Store as instance attributes, custom data, or a GPU buffer.
3. **Draw in batches, not nodes.** Use instanced meshes / indirect draws / engine crowd systems. Group instances by outfit mesh and spatial chunk so each chunk culls independently. One outfit batch should be one draw call per chunk, not one per person.
4. **Animate on the GPU.** Choose one: vertex-animation texture (VAT) sampled by phase; shader-driven procedural walk/sway for distance; GPU skinning/compute for hero-near units; engine crowd/animation system where available. Timing variation comes from a per-instance phase, not from 40,000 animation controllers.
5. **Vary clothes, height, timing.** Clothes: outfit batch + palette/colour variation + optional accessory instance. Height: non-uniform scale around 0.9–1.1 with a stable foot pivot. Timing: phase uniform in [0,1), speed ±15%, occasional idle/turn variants so the crowd never marches in sync.
6. **Stage the LODs.** Near: full mesh + animation + shadows. Mid: lower mesh, simplified animation, no cloth. Far: impostor/billboard or fewer batches, animation frozen or cheap. Fade/scale dither at transitions to avoid popping.
7. **Control shadows and overdraw.** Only nearby chunks cast dynamic shadows; use a shadow distance budget. Avoid alpha-tested hair/foliage overdraw at scale. Profile GPU time and memory, not just FPS.
8. **State the tier.** High tier: 40,000 visible in the stress view within budget. Medium/low tiers scale count or distance; the HUD/ledger must state the active tier and measured numbers.

### Starting points

| Control | Starting hint |
|---|---|
| Target visible instances | 40,000 high tier (reference); 15,000–25,000 medium; 5,000–10,000 low. |
| Outfit batches | 8–16 base variants; palette tint and accessories add more apparent variety. |
| Chunk size | 2,000–5,000 instances per cullable batch. |
| Height scale | 0.90–1.10, pivot at the feet. |
| Phase / speed | Phase uniform [0,1); speed 0.85–1.15× base. |
| Shadow casters | Near 30–60 m only, or a separate low-LOD shadow batch. |
| LOD switches | Near 0–30 m, mid 30–80 m, far beyond; tune to camera height. |

### Acceptance checks

- [ ] 40,000 instances are visible in the stress view at the high tier, or the active tier's count is explicitly reported with measured frame time.
- [ ] Scene-node count does not grow linearly with instance count; draw calls stay in the tens, not tens of thousands.
- [ ] At least several silhouettes/outfits are clearly readable; colours, heights, and animation phases are visibly varied.
- [ ] No synchronised marching, identical facing, or repeated exact clones in the hero view.
- [ ] Shadows are present near the camera and drop off by distance without a hard visible wall; no shadow-map blowout.
- [ ] LOD transitions do not pop; distant crowds read as a crowd, not as a flat texture.
- [ ] GPU/CPU frame cost is measured and fits the tier budget; memory use is recorded.

### Failure fixes

- **Clone army:** not enough outfit/colour/height/phase variation. Add batches and palette variation before adding more people.
- **Synchronised motion:** all instances share the same animation time. Add per-instance phase and speed, and randomise idle variants.
- **Frame collapse:** too many draw calls or shadow casters. Batch by outfit and chunk, disable far shadows, and move animation to VAT/GPU.
- **Distant crowd turns to mush:** LOD switch is too early or impostors are too low-res. Tune distances and use a lower-frequency silhouette with matching palette.

---

## Pass 6 — Raymarching

**Outcome:** Step through a 3D cloud field toward the sun. Keep the same total light as before.

**Why it reads real:** Clouds are volumes, not pictures on a dome. When the view ray marches through a density field and each sample marches toward the sun, clouds gain thickness, self-shadowing, bright silver edges toward the light, and parallax as the camera moves. The scene's overall exposure must stay as it was: the clouds replace the old sky, they do not brighten the whole world.

### Recipe

1. **Define the volume.** Build a 3D density field (or procedural 3D noise) with a vertical profile: cloud base, denser lower body, wispy top. Use Perlin/Worley or fbm with coverage threshold, plus wind offset over time. Keep it continuous in 3D so camera motion produces parallax.
2. **Intersect and march.** For each view ray, intersect the cloud layer/slab or volume bounds. March with adaptive steps: larger steps in thin/empty regions, smaller near dense features. Sample density, accumulate transmittance, and composite front-to-back.
3. **March toward the sun at every sample.** Take a few light steps toward the sun, accumulate optical depth, and attenuate direct sunlight with Beer–Lambert. This is what creates self-shadowed cloud bases and bright edges.
4. **Shade with a phase function.** Combine a forward-scattering lobe (strong when looking toward the sun) with a weaker back-scatter lobe. Add sky/ambient light for the unlit side. Do not make clouds uniformly white or uniformly grey.
5. **Composite with depth.** Clouds behind geometry are occluded by the scene; clouds in front of distant geometry (if supported) fade correctly. Sky-only clouds are the minimum; full depth-aware compositing is better.
6. **Hide sampling artefacts.** Use blue-noise/hash jitter per pixel, temporal accumulation where available, and a half-resolution pass upsampled with depth-aware filtering. Dither the final composite to avoid banding.
7. **Match total light.** Before enabling the clouds, record frame mean/median luminance and a mid-grey surface swatch. After enabling, adjust sun/ambient/exposure/cloud optical depth until the frame's overall luminance and swatches match within tolerance. Keep white balance and palette. The cloud pass must not act as a global brightness or fog layer.

### Starting points

| Control | Starting hint |
|---|---|
| Primary steps | 32–64 (half-res); 16–32 on medium. |
| Light steps | 6–12 per primary sample; 4–6 on medium. |
| Cloud coverage | 0.40–0.65 for a broken dry sky; higher for storms. |
| Extinction | 0.02–0.08 per world unit at cloud scale; tune by depth. |
| Phase | HG g ≈ 0.6–0.8 forward plus ~20–30% back-scatter lobe. |
| Luminance tolerance | Mean/median within about ±5–8% of pre-cloud baseline at the same exposure. |
| Dither/temporal | 1 jittered sample per pixel; 8–16 frame history if temporal accumulation exists. |

### Acceptance checks

- [ ] Clouds have visible volume: parallax under camera motion, darker bases, and bright edges toward the sun.
- [ ] Self-shadowing is present; light clearly comes from the sun direction, not from a flat texture.
- [ ] No flat billboard/skybox look, no obvious slicing planes, no visible step banding or noise crawl.
- [ ] Horizon and scene geometry blend cleanly; clouds do not draw over foreground objects.
- [ ] Frame mean/median luminance and mid-grey swatches match the pre-cloud baseline within tolerance.
- [ ] White balance and paint/ground hues are unchanged.
- [ ] Cost is measured at the active tier; half-res/upsample and reduced steps are available as fallbacks.

### Failure fixes

- **Flat painted clouds:** density field is 2D or step count is too low. Use a real 3D field and add light marching.
- **Milky or brightened world:** cloud pass lifts the whole frame. Reduce ambient/unlit cloud term, lower optical depth, and re-balance exposure against baseline.
- **Banding:** increase jitter, add dithering, and/or temporal accumulation; avoid huge uniform steps.
- **Noisy edges:** add temporal filtering or blur the half-res result with a depth-aware upsample; do not simply raise exposure.
- **Clouds in front of buildings:** composite depth incorrectly. Respect scene depth and fade clouds near occluders.

---

## Pass 7 — Shadows

**Outcome:** Sharp at the tyre, softer further away, darker under the bike. Nothing hovers.

**Why it reads real:** Contact grounds an object. Real sunlight has angular size, so a shadow is crisp where an object touches a surface and widens with distance; ambient occlusion darkens the crevice underneath. A uniformly blurred shadow or a gap under the contact tells the eye the object is floating.

### Recipe

1. **Get resolution where it matters.** Use cascaded shadow maps (or virtual shadow maps / ray-traced shadows) with the nearest cascade tight around the hero. Near contact shadows need millimetres-to-centimetre precision.
2. **Make penumbra distance-dependent.** Use PCSS-style contact hardening, VSM with distance-aware blur, or shadow-map filtering plus blocker search so softness grows with receiver-to-occluder distance. Avoid a single global blur radius as the final solution.
3. **Add contact occlusion.** Combine screen-space AO/contact shadows and a local contact shadow/capsule under the hero and each contact point. The underside must be visibly darker than the ground a metre away.
4. **Tune bias for grounding.** Prefer normal bias over large constant depth bias. Eliminate acne without pushing the shadow away from the object; check the contact patch closely. Cascade blending and texel snapping prevent seams and shimmer.
5. **Keep casters honest.** Cast shadows from the hero and significant occluders near the camera; exclude tiny or far objects that cost more than they contribute. Receivers must be flagged to receive.
6. **Check light alignment.** Every shadow must agree with the key light, the clearcoat reflections, the cloud lighting, and the wet-road reflections. A low sun ahead means long shadows toward the camera.
7. **Prove nothing hovers.** Inspect contact points from a low angle and from above at the hero camera; check for gaps, detached shadows, and feet/wheels sinking.

### Starting points

| Control | Starting hint |
|---|---|
| Cascades | 3–4; near cascade covering the hero and immediate ground. |
| Near shadow map | 2048–4096 per cascade on high; 1024–2048 medium. |
| PCSS blocker samples | 8–16; PCF taps 16–32 at the penumbra radius. |
| Contact shadow | Short screen-space/trace length around contact; local AO radius 0.2–1.0 m. |
| Shadow distance | 50–150 m depending on camera; fade out before the far cascade ends. |
| Bias | Small constant depth bias + normal bias; re-tune per scene scale. |

### Acceptance checks

- [ ] At each contact point, the shadow edge is crisp and attached; there is no light gap under the tyre/feet/body.
- [ ] Softness visibly increases with distance from the occluder; the shadow is not uniformly blurred.
- [ ] The area under the hero is clearly darker than surrounding lit ground (contact/AO present).
- [ ] No shadow acne, peter-panning, shimmering, or cascade seams at the hero camera and during motion.
- [ ] Shadows agree with the key-light direction and with reflections; long low-sun shadows match the sun's position.
- [ ] Casters/receivers are correctly flagged; no object is missing its shadow or casting an impossible one.
- [ ] Shadow cost is within budget at the active tier.

### Failure fixes

- **Hovering object:** shadow bias is too high, the contact shadow is missing, or the object is visually above the ground. Lower bias, add contact AO, and align the collider/visual.
- **Uniform blur:** only a large PCF radius is used. Add contact hardening or cascade resolution; keep near contact crisp.
- **Acne:** bias/normal bias too low or shadow map resolution too low. Raise normal bias, tighten cascades, and avoid huge depth ranges.
- **Shadows detached at low sun:** bias or cascade fade is wrong. Re-tune for the low-sun sunbreak state; verify contact shadow coverage.
- **Cascade seam:** splits not blended or frustum not snapped. Enable cascade blend and texel snapping.

---

## Pass 8 — Reflections (Act II: the weather turns)

**Outcome:** Storm clouds and a dark wet road. Turn the wet road into a mirror that reflects the actual bikes, trees, and red lamps, broken by ripples.

**Why it reads real:** A wet road is not a black texture; it is a rough asphalt surface with a thin water film and puddles. Water darkens the asphalt and fills the pores, so smoothness jumps and Fresnel reflection shows the real scene. Ripples and rain impacts break the mirror into moving vertical streaks.

### Recipe

1. **Turn the weather first.** Move the sky to storm cover, lower the key-light energy, cool and flatten the ambient, and keep the game's accent palette (for example red lamps) intact. Enable rain/spray emission at the same time or in pass 9. Do not simply lower exposure.
2. **Wet the ground physically.** Darken the road base colour according to wetness (wet asphalt is darker because water fills pores) without shifting hue. Raise smoothness / lower roughness in a puddle mask: puddles in low spots, ruts, gutters, and tyre tracks; damp-but-not-flooded asphalt stays rougher and reflects diffusely.
3. **Capture the real scene.** For the hero flat ground, use a planar reflection: mirror the camera across the road plane, clip below the plane, render the scene (hero, trees, lamps, sky) to a reflection target, and project it onto the road. For general wet surfaces, layer SSR/Lumen/ray-traced reflections or a probe fallback. A baked cube map of a generic street does not satisfy "mirror bikes, trees and red lamps".
4. **Composite through the wet layer.** Blend reflection with the road's base shading using Fresnel and the puddle mask. Mirror-like in puddles at grazing angles, blurred/weak on damp asphalt. Use reflection roughness to blur: sharp in puddles, wide and dim outside them.
5. **Break it with ripples.** Perturb reflection lookup with animated ripple normals: rain rings, wind ripples, and flow along the road. Add small-scale distortion that grows with distance. The reflection should wobble and streak, not stay a perfect mirror.
6. **Make the accents earn their reflections.** Red lamps and other emissive accents must be actual emissive geometry/lights in the scene so they appear in the reflection. Their reflected streaks should read clearly against the dark wet road.
7. **Control cost and artefacts.** Half-resolution reflection target for the hero plane, clip below the road, exclude tiny particles/transparent debris, fade reflections at screen/plane edges, and avoid double tone mapping. Reflection target is linear HDR and composites before bloom.
8. **Keep the dry areas dry.** Puddle coverage should be partial (not the whole road); dry/damp patches should not become mirrors. Check the storm scene at the hero camera and from a low angle.

### Starting points

| Control | Starting hint |
|---|---|
| Puddle coverage | 20–45% of visible road in the storm state. |
| Puddle roughness | 0.02–0.08 (mirror-like). |
| Damp asphalt roughness | 0.25–0.45. |
| Wet base-colour multiplier | 0.35–0.55× dry albedo; preserve hue. |
| Reflection mix | 0.65–0.95 in puddles at grazing; 0.10–0.35 on damp areas. |
| Ripple normal strength | 0.02–0.15; stronger near rain impacts, subtler in deep puddles. |
| Reflection target | 0.5–1.0× screen resolution; half-res preferred on high. |
| Fresnel F0 | ~0.02–0.04 for water film. |

### Acceptance checks

- [ ] The wet road reflects the actual hero, nearby trees/buildings, sky, and red lamps; you can identify them in the reflection.
- [ ] The mirror is broken by ripples/rain rings; reflections wobble and streak rather than looking like a flat chrome sheet.
- [ ] Puddles are mirror-like; damp asphalt is rougher and dimmer; dry patches are not mirror-like.
- [ ] Wet asphalt is darker but keeps its hue; the game's accent colours remain recognisable.
- [ ] Reflections align geometrically with their objects and do not double-tone-map or glow incorrectly.
- [ ] Off-screen/edge objects do not pop into or out of reflections during the hero camera move.
- [ ] Storm lighting is clearly darker/moodier than Act I without crushing the subject into black.
- [ ] Cost fits the tier budget; fallbacks are documented.

### Failure fixes

- **Fake-looking reflections:** using a static cubemap or screen-space reflections that miss off-screen objects. Use planar reflection for the hero plane and real scene geometry.
- **Mirror everywhere:** puddle mask missing or roughness too low globally. Raise damp roughness and restrict mirror smoothness to puddles.
- **Reflections detached from objects:** reflection matrix/projection is wrong or clip plane is off. Verify mirrored camera, texture matrix, and plane alignment.
- **Flicker/shimmer:** reflection resolution too low, normal distortion too strong, or temporal instability. Reduce ripple strength, stabilise camera, and filter.
- **Road turns grey/blue:** wet darkening or ambient tint shifts hue. Keep base albedo and tune reflection tint; do not tint the road to match the sky.

---

## Pass 9 — Particles (Act II: the weather turns)

**Outcome:** A dense water tail off each back tyre, low mist, and thousands of stretched drops, lit from behind.

**Why it reads real:** Spray is a dense, fast, translucent volume of droplets. At speed, motion turns droplets into streaks aligned with velocity; the smallest droplets hang as low mist. When the sun is behind the spray, forward scattering makes the plume glow at its edges and thinner regions, not as a flat white blob.

### Recipe

1. **Emit from the real contact patch.** Spawn at each trailing contact point (rear tyre/hoof/thruster wash), with emission rate tied to speed, slip, and wetness. Emission shape follows the contact patch width, not a point.
2. **Give droplets physical motion.** Initial velocity = trailing tangent + backward/upward cone, scaled by speed and slip; add gravity, drag, turbulence/curl noise, and wind. Large drops follow ballistic arcs; small droplets are carried into mist.
3. **Stretch with velocity.** Render drops as velocity-aligned quads whose length scales with speed (motion-stretch), with a small width. At low speed they are dots; at high speed they are streaks. Never use big round opaque sprites for the main plume.
4. **Build a multi-scale plume.** Dense core near the contact (many small stretched drops), thinner trailing tail (longer-lived droplets), and a low mist layer (slow, large, very soft, low-alpha sprites/fog volume hugging the ground). Add sub-emitters when droplets hit the ground to spawn splash/mist.
5. **Light from behind.** Compute a forward-scattering term from the view/sun geometry: when the camera looks toward the light through the spray, thin edges and droplets brighten (rim/backlight). Shade with the sun colour and sky ambient; keep denser core slightly darker than the glowing edges. Let only the brightest backlit values exceed the bloom threshold for pass 10.
6. **Blend softly.** Use premultiplied/additive or soft alpha with depth fade, no depth write, and correct sorting/order-independent blending. Avoid hard quad edges and opaque white foam. Add motion vectors/temporal stability where available.
7. **Budget with tiers.** Reduce particle count with distance and quality; cull behind the camera; cap overdraw from large mist sprites. High tier should deliver the dense hero look; medium/low keep the silhouette and backlit character.

### Starting points

| Control | Starting hint |
|---|---|
| Drops per trailing contact | 5,000–20,000 high; 1,500–5,000 medium; 500–1,500 low. |
| Drop lifetime | 0.6–1.8 s; core drops shorter, fine tail longer. |
| Drop streak length | 0.05–0.25 m world-space, or 2–12× width; scale with speed. |
| Drop width | 0.005–0.02 m; thin enough to read as droplets, not ribbons. |
| Mist sprites | 200–800 large soft sprites, low alpha, slow drift near the ground. |
| Emission | 200–2,000 drops/s per contact at high tier; scale with speed × wetness. |
| Backlight exponent | 4–16 (view·(−light)) plus a wrap term; brighten thin edges. |
| Overdraw cap | Mist + plume ≤ 2–4 full-screen layers at hero view. |

### Acceptance checks

- [ ] Two dense water tails are clearly visible off the trailing contacts at speed, shaped by the contact and vehicle motion.
- [ ] At 100% zoom, individual drops read as stretched streaks aligned with velocity, not round sprites or opaque blobs.
- [ ] A low mist layer hugs the ground behind the vehicle; it is not a floating cloud or a full-screen fog.
- [ ] When looking toward the light, the plume has a bright backlit rim/thin regions; the dense core is not uniformly white.
- [ ] Particles fade softly against geometry and the road; no hard quad edges, no popping at spawn/cull, no depth artefacts.
- [ ] Emission scales with speed/slip/wetness; stopping or drying the road stops the plume.
- [ ] Particle cost is measured at the active tier; overdraw and count match the tier budget.

### Failure fixes

- **White foam blob:** sprites are too large/opaque and overlapping. Reduce size/alpha, use more smaller stretched drops, and add soft depth fade.
- **No sense of speed:** drops are round or not velocity-aligned. Stretch along velocity and align emission with the trailing tangent.
- **Flat white spray:** no backlight phase. Add forward scattering, darken the core, and brighten thin edges toward the sun.
- **Spray looks pasted on:** particles ignore lighting/occlusion. Use scene lighting, depth fade, and ground collision/sub-emitter for mist.
- **Frame drop:** too many large overdraw sprites. Reduce mist size/count, shorten lifetimes, cull, and lower the tier.

---

## Pass 10 — Bloom (Act III: the clouds open)

**Outcome:** The clouds open to a low sun straight ahead. Only the brightest parts glow; darks stay dark.

**Why it reads real:** A real lens/scene bloom is light spilling from very bright sources into neighbouring pixels—sun, specular glints, backlit spray, lamps—not a global soft-focus wash. If the whole image blooms, blacks lift and the image turns milky; if nothing blooms, the low sun looks pasted on.

### Recipe

1. **Open the sky first.** Move the weather state to sunbreak: break the cloud cover toward the sun, lower the sun to a grazing elevation straight ahead of the hero camera, warm the key light, and keep the wet ground from Act II. Re-aim shadows, clearcoat reflections, cloud lighting, and wet-road reflections to the new sun direction.
2. **Expose for the highlights.** Use an HDR pipeline with a single tone-mapping step. Set exposure so the sun and specular glints are above 1.0 in linear scene-referred values while the hero and wet road keep detail. Avoid auto-exposure pumping in the hero shot; if auto-exposure exists, bracket it or lock it for capture.
3. **Threshold in linear HDR.** Add bloom with a threshold above diffuse white (roughly 1.0–1.5 linear, tuned to exposure), a soft knee, and a modest strength. Only sun disc, bright glints, backlit spray rims, and emissive accents should cross it.
4. **Keep the radius tight.** Use a multi-scale mip/convolution bloom with moderate radius; avoid enormous blur that fogs the frame. Do not enable global "bloom" lift/add-to-all settings.
5. **Guard the darks.** No global fog/exposure lift after bloom. Compare pre-bloom and post-bloom histograms: low percentiles (p1, p5) must stay within tolerance; the median must not jump. Shadows and unlit wet asphalt stay dark.
6. **Check sun consistency.** Sun disc/bloom position matches the directional light, shadow direction, clearcoat reflections, cloud silver lining, and particle backlighting. If any of those point elsewhere, fix the light rig before tuning bloom.
7. **Keep it tasteful.** No heavy lens dirt, chromatic aberration, or star filters unless the game already has them; subtle veiling glare only if it does not lift blacks.

### Starting points

| Control | Starting hint |
|---|---|
| Bloom threshold | 1.0–1.5 linear above diffuse white; tune to exposure. |
| Soft knee | 0.05–0.2. |
| Bloom strength | 0.2–0.6 (engine-dependent scale); subtle, not a haze. |
| Bloom radius / scatter | Moderate; glow extends a few percent of screen height around the sun. |
| Sun elevation | 2–10° above horizon, low and straight ahead. |
| Sun/glint radiance | 10–50× diffuse white for the sun disc; glints/backlit drops just above threshold. |
| Dark guard | p1 within ≤2/255, p5 within ≤3/255 of pre-bloom; median within ±5% (or ledger tolerance). |

### Acceptance checks

- [ ] A low sun sits straight ahead after the clouds open; the scene is visibly the same world as Acts I–II.
- [ ] Only the brightest regions glow: sun, specular glints, backlit spray edges, and emissive accents. Mid-tones do not glow.
- [ ] Darks stay dark: shadowed hero, trees, and wet asphalt away from the glare are not lifted or milky.
- [ ] Highlights roll off smoothly; the sun does not look like a flat white clipped disc with no glow, and glow does not swallow the hero.
- [ ] Sun direction agrees across light, shadows, clearcoat reflections, wet-road reflections, cloud silver lining, and particle backlighting.
- [ ] Pre-bloom vs post-bloom histogram dark-percentile check passes; bloom mask covers only a small, plausible part of the frame.
- [ ] Cost fits budget; bloom quality can be reduced on lower tiers without breaking the look.

### Failure fixes

- **Milky/soft whole image:** threshold too low, strength too high, or a global bloom-lift setting is on. Raise threshold, lower strength/radius, disable lift.
- **Lifted blacks:** bloom is added to everything or exposure/fog is compensating. Check histogram before/after; remove global lift and re-expose.
- **Sun looks fake:** no HDR headroom or sun disc is clipped. Keep HDR until tone mapping, give the sun real radiance, and use a smooth falloff.
- **Glow on the wrong things:** threshold too low or emissive materials not controlled. Raise threshold and reserve HDR values for true light sources/glints.
- **Inconsistent lighting:** light direction was not updated for sunbreak. Fix directional light, reflection probes, clouds, and particle backlight together before tuning bloom.

---

## Weather-state contract

Use one weather controller with at least three states. Capture each state from the same hero camera. The values are design targets, not engine API.

| Parameter | Act I — Dry | Act II — Storm / Wet | Act III — Sunbreak |
|---|---|---|---|
| Cloud cover | Baseline / broken dry sky | 0.85–1.0, dark bases | 0.25–0.5 with a clear gap toward the sun |
| Wetness | 0 | Ramps to 1 | Stays high (1) |
| Puddle coverage | 0 | 20–45% of visible road | Same wet ground, now reflecting the low sun |
| Key light | Baseline direction/energy | Dimmed 50–70%, cooler/flatter ambient | Low (2–10°), straight ahead, warm, strong |
| Ambient | Baseline | Flattened, cool storm fill | Cool sky fill against warm key |
| Fog / mist | Baseline atmosphere | Light rain haze + low mist | Thin spray haze, no global milkiness |
| Particle emission | Off (or dry dust only if the game has it) | Rain + dense spray/mist | Spray stays, backlit by the low sun |
| Exposure / bloom | Baseline, bloom off or subtle | Exposed for storm; bloom off/very high threshold | Exposed for highlights; bloom on, threshold above diffuse white |
| Invariant | Palette, grounding, same total light after pass 6 | Real reflections, wet darkening without hue shift | Darks stay dark, only brightest bloom, sun consistent everywhere |

If the game cannot support a full weather cycle, implement the same states as selectable presets/quality settings, and record the limitation. Do not fake the turn by swapping to a different level for the screenshot.

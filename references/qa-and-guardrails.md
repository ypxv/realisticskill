# QA, Guardrails, and Final Report

Use this file before marking any pass `DONE`. The ledger (`pass_ledger.py check`) enforces that evidence and checks exist; this file defines what good evidence is.

## 1. Invariants to protect

| Invariant | What it means | How to check |
|---|---|---|
| Palette / identity | Base paint, ground, accents, sky mood, and UI keep their hue relationships. | Sample 4–8 swatches from diffuse-lit areas in baseline and after; compare ΔE2000 (aim ≤3–4) or channel deltas (≤6/255). |
| Silhouette / camera | Hero shape, camera FOV, framing, and UI do not change. | Same camera transform and FOV; side-by-side overlay or difference image. |
| Same total light (pass 6) | Adding the cloud field does not brighten or dim the world. | Frame mean/median luminance within ±5–8%; mid-grey swatches within tolerance. |
| Grounding | Nothing hovers; contacts are sharp and dark; softness grows with distance. | Zoomed contact crops from low and high angles; shadow edge profile. |
| Real reflections (pass 8) | Wet ground reflects the actual scene and is broken by ripples. | Identify hero/trees/red lamps in the reflection; toggle planar reflection off to prove it is real. |
| Backlit spray (pass 9) | Dense tails, low mist, stretched drops, rim-lit toward the light. | 100% crop shows streaks; look toward light for rim; check ground mist layer. |
| Darks stay dark (pass 10) | Bloom affects only the brightest areas. | Histogram p1/p5 before vs after bloom; bloom-only pass/mask inspection. |
| Playability | Frame rate, controls, collisions, AI, audio, and gameplay are not broken. | Existing tests + manual smoke test on the hero state. |

## 2. Evidence protocol

1. **Fix the shot.** Use one repeatable hero camera per act: same position, rotation, FOV, aspect ratio, resolution, UI state, time of day, weather state, and seed. Store the camera preset or debug hook in the project so the user can reproduce it.
2. **Capture baseline first.** Save `docs/realistic/<act>-baseline.png` (or the project's screenshot folder). Note the commit hash.
3. **Capture after each pass.** Save `docs/realistic/pass-01-lofting.png`, `pass-02-clearcoat.png`, etc. Keep the previous pass's image for A/B.
4. **Capture the three acts.** `act1-dry.png`, `act2-storm.png`, `act3-sunbreak.png`, all from the same camera if the game supports it. If weather changes framing, use the closest equivalent and record the difference.
5. **Keep raw captures.** Do not post-process screenshots with grading, sharpening, or filters; evidence must match what the game renders.
6. **Record in the ledger.** `Evidence` = paths/URLs; `Checks` = which acceptance items passed and the measured values; `Perf` = frame time/FPS at the target resolution/device; `Notes` = caveats.
7. **When rendering is impossible** (no GPU/display/editor in this environment): mark the pass `UNVERIFIED`, write exact steps and expected result, and state what was statically verified (shader compiles? tests? code review?). Never mark it `DONE`.

## 3. Quantitative checks

### 3.1 Palette swatches

Sample a small blurred patch (e.g., 9×9 px) in a diffuse-lit, unoccluded area of each key material: hero paint, ground, accent, sky, secondary material. Compare baseline vs after at the same exposure. Convert to CIE Lab for ΔE2000 if tools allow; otherwise compare sRGB channel deltas.

- **Pass 1–2 target:** ΔE2000 ≤3–4 for hero paint and accents; no hue rotation.
- **Pass 4 target:** road swatches within the same tolerance; micro-contrast may increase.
- **Pass 8 target:** wet road is darker (expected), but its hue angle stays close; accents keep their identity.
- **Pass 10 target:** mid-tone swatches do not lift from bloom.

If the art direction intentionally changes exposure during the storm/sunbreak, compare within the same act and use the dry act as the palette anchor.

### 3.2 Luminance histogram

Convert the frame to linear luminance or sRGB luma; compute p1, p5, p50, p95, and mean. Use the same resolution and crop (exclude UI if UI is composited separately).

- **Pass 6 "same total light":** mean and p50 within ±5–8% of pre-cloud baseline at the same exposure; no global lift.
- **Pass 10 "darks stay dark":** compare pre-bloom vs post-bloom at the same exposure. p1 within ≤2/255, p5 within ≤3/255 (or the tolerance recorded in the ledger); p50 within ±5%. If auto-exposure changes between captures, lock it for the test.
- **Bloom mask:** render or debug the bloom-only contribution; it should be concentrated around the sun, glints, backlit spray, and emissives. In a typical hero composition it should cover a small fraction of the frame (roughly ≤10–15%), not the whole sky or ground.

Optional Python snippet (requires Pillow + NumPy):

```python
from PIL import Image
import numpy as np

def stats(path):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    luma = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    p = np.percentile(luma, [1, 5, 50, 95])
    return {"p1": p[0] * 255, "p5": p[1] * 255, "p50": p[2] * 255, "p95": p[3] * 255, "mean": luma.mean() * 255}

print(stats("docs/realistic/act3-pre-bloom.png"))
print(stats("docs/realistic/act3-sunbreak.png"))
```

### 3.3 Grounding test

Crop tightly around each contact point at the hero camera, and again from a low angle. Check: no light gap between tyre/foot/hoof and its shadow; darkening under the body; crisp contact edge; penumbra widening at 1–3 m from the contact; no acne or detached shadow. If the game has a debug shadow/AO view, capture it too.

### 3.4 Reflection identity test

In the storm act, point the camera so the hero, a tree/building, and a red lamp/accent are visible near the wet ground. The reflection must show those same objects, correctly placed. Toggle planar reflection or SSR off in a debug capture: the reflection should disappear or fall back to a blurry probe, proving it was real. Check ripples break the reflection and that puddles vs damp asphalt differ.

### 3.5 Particle test

At 100% zoom on the trailing plume, count/observe distinct stretched streaks, not round blobs. Check the low mist layer at ground level separately (e.g., hide the main emitter). Look toward the light: thin edges/streaks should brighten relative to the dense core. Confirm no hard quad edges and no popping at spawn/cull.

### 3.6 Performance

Measure on target hardware at target resolution and tier:

- Average frame time and 1% low over at least 10 seconds of representative gameplay in the hero state (dry, storm, sunbreak).
- Per-pass cost where possible: toggle the pass or compare before/after; record the delta.
- GPU/CPU memory and draw calls/instance counts for pass 5.
- Record the active quality tier and any fallback. If the target is not met, lower the tier and report the trade-off; never claim the high-tier result while measuring the low tier.

## 4. Performance tiers

Set the target from the game, not from the demo. A starting template:

| Tier | Target | Instances (pass 5) | Clouds (pass 6) | Reflections (pass 8) | Spray (pass 9) |
|---|---|---|---|---|---|
| High | 60 fps at 1440p–4K on desktop GPU / high-end console | 40,000 | 32–64 steps, half-res, temporal | Planar 0.5–1.0× + SSR/probes | 5k–20k drops/contact |
| Medium | 60 fps at 1080p on mid GPU / console | 15,000–25,000 | 16–32 steps, half-res | Half-res planar + probes | 1.5k–5k drops/contact |
| Low / mobile | 30–60 fps at 720p–1080p on integrated/mobile | 5,000–10,000, impostors | Baked/procedural sky or 12–16 steps | SSR/probe or low-res planar | 500–1.5k drops/contact |

Every tier must preserve the look and the contact/grounding checks. If a low tier cannot deliver planar reflections, say so and mark pass 8 partial at that tier.

## 5. Failure taxonomy

| Symptom | Likely cause | Fix | Pass |
|---|---|---|---|
| Plastic toy look | Faceted form, gloss hiding flat geometry | Smooth loft, matte base, then layered coat | 1–2 |
| Metallic paint | Base metalness too high or tinted coat | Metalness 0, untinted coat, real environment | 2 |
| Paint colour shifted | Environment tint/exposure changed, or coat colour | Neutral environment, fix exposure, keep base albedo | 2 |
| Stiff rider / sliding contacts | No IK or targets in wrong space | Contact IK in world/ground space, spine/pelvis lean | 3 |
| Cloth clips or explodes | No collision, too few iterations, unstable timestep | Collision proxies, more iterations/substeps, clamping | 3 |
| Ground looks flat | Only normal map, coarse mesh | Real displacement near camera, normals from height | 4 |
| Vehicle launches on kerbs | Unfiltered impulse / wrong contact | Speed-dependent filtered impulse at contact, clamp | 4 |
| Clone army | Too few outfit/palette/phase variants | 8–16 batches, height/phase/speed variation | 5 |
| Crowd kills frame rate | One node per instance, shadows everywhere | GPU instancing/VAT, chunking, near-only shadows | 5 |
| Milky sky / whole frame brightens | Cloud pass lifts ambient/exposure | Lower cloud ambient/optical depth, match histogram | 6 |
| Flat painted clouds | 2D density, no light march | 3D field + sun light march + phase | 6 |
| Hovering hero | Shadow bias too high, no contact AO | Normal bias, contact shadow/AO, align collider | 7 |
| Uniformly blurry shadows | Only global PCF radius | Cascades/VSM + PCSS/contact hardening | 7 |
| Fake reflections | Static cubemap, SSR misses off-screen | Planar reflection for hero ground + real scene | 8 |
| Mirror everywhere | Roughness too low / no puddle mask | Puddle mask, damp roughness, partial coverage | 8 |
| White foam spray | Big opaque overlapping sprites | More small stretched drops, soft depth fade, lower alpha | 9 |
| Flat spray | No backlight phase | Forward-scatter term, darker core, rim-bright edges | 9 |
| Whole image glows | Bloom threshold too low / global lift | Raise threshold, reduce strength, disable lift | 10 |
| Lifted blacks | Bloom added globally or exposure compensating | Histogram guard, locked exposure, no lift | 10 |

## 6. Rollback and change hygiene

- Work on a branch or with clean commits; one verified pass per commit where possible.
- Keep each expensive feature behind a setting/quality tier so it can be disabled for A/B and rollback.
- Do not rewrite unrelated systems, replace assets wholesale, or reformat entire files while implementing a pass.
- Keep generated captures and ledger entries out of runtime builds; put them in `docs/realistic/` or the project's docs folder.
- Re-run existing tests and a gameplay smoke test before final delivery.

## 7. Final report template

```markdown
# /realistic — Result

- Game / scene:
- Engine and render path:
- Active tier / target hardware:
- Hero camera preset:
- Ledger: realistic-ledger.md

## Pass status

| Pass | Status | Evidence | Key measured checks |
|---|---|---|---|
| 1 Lofting | DONE / UNVERIFIED / ... | docs/realistic/pass-01-*.png | ... |
| ... | ... | ... | ... |
| 10 Bloom | ... | ... | ... |

## Performance

- Dry / storm / sunbreak frame time and 1% low:
- Pass-5 instance count and draw calls:
- Memory:

## What changed

- Files/modules touched:
- Weather controller and states:
- Fallbacks and settings:

## Known gaps / next steps

- ...
```

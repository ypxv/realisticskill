---
name: realistic
description: "Photoreal rendering upgrade for any 3D game in any engine (Three.js, Godot, Unity, Unreal, custom). Use when the user invokes /realistic or $realistic, or asks to make a game's visuals realistic without changing its art direction, palette, or identity. Runs ten ordered passes (lofting, clearcoat, rigging, displacement, instancing, raymarching, shadows, reflections, particles, bloom) through the storm-wet and clouds-open turns, with engine adapters, invariants, and verification."
license: MIT
compatibility: "Works with WorkBuddy, opencode, and Codex. Helper scripts require Python 3.8+ and no third-party packages."
metadata:
  version: "1.0.0"
  author: "ypxv"
  repo: "https://github.com/ypxv/realisticskill"
agent_created: true
---

# /realistic — Photoreal Upgrade for Any Game

Turn a game's existing rendering into something that reads as physically real without changing what the game looks like. The ten passes are rendering upgrades, not a new art direction: the motorcycle demo is only the reference case. Apply the same sequence to a car, a character, a street, a crowd, a forest, a space station, or a top-down battlefield.

**Core rule:** realism comes from light transport, material response, micro-geometry, motion, and grounding. If a change alters the palette, the silhouette, the camera language, or the game's identity, it is wrong even if it looks "more next-gen".

## Invariants

1. **Preserve the look.** Keep base colours and their relationships, the time-of-day story, hero silhouettes, camera framing, UI, and gameplay. Sample palette swatches from the baseline and compare after every pass.
2. **Follow the order.** Passes 1–7 build the dry world; the weather turns for 8–9; the clouds open for 10. Never use bloom or wetness to hide unfinished form, shadows, or materials. Each pass should still be shippable on its own.
3. **Evidence or it is not done.** Capture the same camera, FOV, time of day, seed, and resolution before and after each pass. Mark a pass `DONE` only when its acceptance checks pass. If rendering is impossible in this environment, mark it `UNVERIFIED` and give exact manual steps.
4. **Respect the frame budget.** Establish target hardware, resolution, and frame rate in reconnaissance. Add quality tiers and fallbacks; never silently downgrade a requirement such as the 40,000-instance target—state the active tier and its measured cost.
5. **Do not hardcode the example.** Read "bike" as hero subject, "tyre" as contact point, "rider" as animated actor, "road" as ground plane, "red lamps" as emissive accents, and "spray" as trailing particles. See `references/subject-translation.md`.

## Invocation

| Call | Action |
|---|---|
| `/realistic` | Full run: passes 1–10 with both weather turns, on the current game. |
| `/realistic <subject or scene>` | Same run, focused on the named hero subject or level. |
| `/realistic 1-4`, `/realistic 8-10` | Run only those passes; verify prerequisites first and respect the weather state each pass expects. |
| `/realistic audit` | No edits. Audit the current build against all ten passes and report gaps with evidence. |
| `/realistic --engine=godot` | Skip engine ambiguity; still confirm by reading the project. |

Host invocation: in WorkBuddy use `/realistic`; in Codex use `$realistic` (or pick it from `/skills`); in opencode ask for the `realistic` skill or mention `/realistic`—the agent loads it through the native `skill` tool. The same `SKILL.md`, `references/`, `scripts/`, and `assets/` work in all three hosts.

If the request is only a greeting or a question about the skill, answer it—do not start editing. If the user names no project, use the current workspace; if it is empty, ask for the game root.

## Operating loop

### 1. Reconnoitre

Run the scanner before touching code:

```bash
python "<skill-dir>/scripts/realistic_scan.py" "<game-root>" --out realistic-scan.md --json realistic-scan.json
```

Read its output, then open the matching adapter in `references/engines/`:

- `three` → `threejs.md`
- `godot` → `godot.md`
- `unity` → `unity.md`
- `unreal` → `unreal.md`
- anything else, or two engines at once → `generic.md` plus `engine-matrix.md`

Read `references/ten-passes.md` before implementing and `references/qa-and-guardrails.md` before declaring anything done. Identify: renderer/pipeline, scene entry point, material setup, lighting/weather controller, hero subject, ground, camera, capture path, build/test commands, target hardware, and existing quality settings. If the scan is ambiguous and the choice changes the code, ask one focused question; otherwise proceed and state the assumption.

### 2. Lock baseline and invariants

Create the pass ledger:

```bash
python "<skill-dir>/scripts/pass_ledger.py" init "<game-root>/realistic-ledger.md" --engine "<engine>" --subject "<hero subject>"
```

Fill in baseline evidence, palette swatches, contact set, target hardware/frame budget, and the weather states the game will support. Capture a baseline from a repeatable hero camera. It is the reference for "same paint", "road colour stays", "same total light", and "darks stay dark".

### 3. Brief the passes for this game

Use `references/subject-translation.md`. For each pass, write one sentence covering the hero form, material layer, animated actor, ground surface, crowd/instances, atmosphere, shadow story, wet surface, trailing particles, and final light. Choose the quality tier and fallback before coding. Reuse the game's assets and scene; do not build a parallel demo scene.

### 4. Implement pass by pass

For each pass:

1. Read its entry in `references/ten-passes.md` and the matching section of the engine adapter.
2. Make the smallest coherent change in the real game; keep it behind a setting or quality tier when it has a meaningful cost.
3. Build/run, capture the same camera, compare with the baseline, and check the pass's acceptance criteria.
4. Record `Evidence`, `Checks`, `Perf`, and `Status` in the ledger:
   ```bash
   python "<skill-dir>/scripts/pass_ledger.py" set "<ledger>" 4 --status done --evidence "..." --checks "..." --perf "..."
   ```
5. If the pass fails, fix it before moving on. Do not compensate for a failed pass in a later one.

Commit after each verified pass when the project is a git repository; keep rollback easy.

### 5. Run the weather turns

Implement weather as one parameterised state—dry → storm/wet → clouds-open/sunbreak—that drives sky/cloud density, sun direction and energy, ambient fill, fog, wetness, puddle coverage, rain/spray emission, and exposure/bloom thresholds. Do not swap scenes or hard-cut textures for screenshots.

- **Act II, the weather turns:** storm clouds and a dark wet road. Enable pass 8 (real scene reflections broken by ripples) and pass 9 (dense backlit water tail, low mist, stretched drops).
- **Act III, the clouds open:** low sun straight ahead. Re-aim the key light, open the cloud gap toward the sun, and enable pass 10 (highlight-only bloom).

Keep wetness and sunbreak as states of the same world so gameplay, physics, and the palette survive the transition.

### 6. Verify the whole sequence

Run `references/qa-and-guardrails.md`: palette comparison, luminance/dark-level checks, contact/grounding test, reflection identity test, particle and bloom checks, performance on the target tier, and regression tests. Validate the ledger:

```bash
python "<skill-dir>/scripts/pass_ledger.py" check "<ledger>"
```

### 7. Deliver

Report: engine and render path chosen; per-pass status with evidence paths; measured performance against budget; which tier/fallback is active; what is `UNVERIFIED` or `SKIPPED` and why; and the exact command or scene state the user can use to see the result. Do not claim a pass is complete without evidence.

## The ten passes at a glance

| # | Pass | What must be true | Watch out for |
|---|---|---|---|
| 1 | Lofting | Smooth cross-sections carried along every part, one continuous skin per assembly, same paint, matte. | Faceted silhouettes, visible seams, material explosion, early gloss. |
| 2 | Clearcoat | Coloured base under a thin clear varnish with its own sharp sky reflection; base hue unchanged. | Metallic-looking paint, double highlights, environment tint shifting the colour. |
| 3 | Rigging | Real skeleton, weight painting, IK contacts, secondary motion, cloth/leather that folds. | Sliding contacts, candy-wrapper joints, stiff mannequins, intersecting cloth. |
| 4 | Displacement | Real geometric stones, cracks, and ridged kerbs; kerbs shake the vehicle; road albedo stays. | Normal-map-only flatness, collision mismatch, recoloured road, fake camera noise. |
| 5 | Instancing | One model drawn many times (40,000 in the reference) with varied clothes, height, and timing. | Clone army, synchronised animation, 40k draw calls, shadow blowout. |
| 6 | Raymarching | Step a 3D cloud field toward the sun with self-shadowing; total scene light stays as before. | Flat skybox clouds, banding, milky lift, changed exposure. |
| 7 | Shadows | Crisp at the contact, softer with distance, darker underneath; nothing hovers. | Peter-panning, acne, uniform blur, cascade seams, missing contact darkening. |
| 8 | Reflections | Wet road mirrors the actual scene—hero, trees, lamps—broken by ripples; storm mood. | Reflecting a fake cubemap, mirror everywhere, dry patches too glossy, flicker. |
| 9 | Particles | Dense water tail at each trailing contact, low mist, thousands of stretched backlit drops. | Opaque blobs, unstretched sprites, white foam, no ground mist, no rim light. |
| 10 | Bloom | Only the brightest parts glow; darks stay dark; low sun ahead after clouds open. | Whole-frame haze, lifted blacks, clipped highlights, sun direction inconsistent with shadows. |

Detailed outcome, recipes, parameter starting points, engine hooks, acceptance checks, and failure fixes live in `references/ten-passes.md`.

## Three acts, one world

| Act | Passes | State | Invariant to protect |
|---|---|---|---|
| I — Dry world | 1–7 | Baseline light, dry ground, clouds before the storm. | Palette, exposure, "same total light" after pass 6, grounded contacts. |
| II — Weather turns | 8–9 | Storm cover, wetness ramps to 1, dark wet ground, rain/spray. | Reflections show the real scene; wetness darkens and smooths, it does not recolour. |
| III — Clouds open | 10 | Low sun ahead, wet ground remains, spray backlit, highlight-only bloom. | Darks stay dark; only sun, glints, backlit drops, and emissives bloom. |

## Non-negotiables and forbidden shortcuts

- Do not fake realism with a colour LUT, global contrast crush, film grain, chromatic aberration, heavy vignette, or a milky fog layer.
- Do not make the road wet by only darkening it; reflections must come from the scene and break with ripples.
- Do not use bloom to create the sun, the wet sheen, or the backlit spray; those are lit in passes 6–9, and bloom only adds glow to what is already brightest.
- Do not simulate 40,000 characters with 40,000 scene nodes; instance and animate in the GPU or engine batch path.
- Do not ship a uniform blur as "soft shadows": the contact must be sharp and dark, and softness must grow with distance.
- Do not replace the game's hero assets with unrelated "realistic" assets; upgrade the existing forms, materials, rigs, and lighting.
- Do not hide failed checks. Mark them, explain them, and propose the next concrete step.

## Bundled resources

| Path | Use |
|---|---|
| `references/ten-passes.md` | Authoritative per-pass outcomes, recipes, checks, and failure fixes. Read before implementing. |
| `references/engine-matrix.md` | Compare engine paths and fallbacks per pass; use when choosing tiers. |
| `references/engines/threejs.md` | Three.js r183–r188 WebGL/WebGPU/TSL recipes. |
| `references/engines/godot.md` | Godot 4.4–4.7 Forward+/Mobile recipes and property names. |
| `references/engines/unity.md` | Unity 6 HDRP/URP recipes, VFX Graph, planar reflections. |
| `references/engines/unreal.md` | UE 5.4–5.7 Lumen, Nanite, VSM, Volumetric Cloud, Niagara, Control Rig. |
| `references/engines/generic.md` | Engine-neutral algorithms, math, tiers, and pseudo-code. |
| `references/subject-translation.md` | Translate the ten passes to any genre or hero subject, including 2D/2.5D. |
| `references/qa-and-guardrails.md` | Evidence protocol, metrics, performance tiers, failure taxonomy, final report. |
| `scripts/realistic_scan.py` | Detect engine, rendering capabilities, entry points, and cautions. |
| `scripts/pass_ledger.py` | Create, update, and validate the pass ledger. |
| `assets/pass-ledger-template.md` | Source template used by `pass_ledger.py init`. |

## Reference map (grep shortcuts)

- Ten-pass acceptance criteria: `grep -n "^## Pass" references/ten-passes.md`
- Engine-specific property names: `grep -n "Pass 8" references/engines/<engine>.md`
- Genre translation: `grep -n "^##" references/subject-translation.md`
- Metrics and report template: `grep -n "^##" references/qa-and-guardrails.md`

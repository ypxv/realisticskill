<p align="center">
  <img src="assets/banner.svg" alt="realistic — ten passes, one world, any engine" width="100%">
</p>

# /realistic — Photoreal Upgrade for Any Game

A cross-agent skill that upgrades a 3D game's rendering to read as physically real **without changing its art direction, palette, or identity**. The motorcycle demo that inspired it is only the reference case: the same ten passes apply to a car, a character, a street, a crowd, a forest, a space station, or a top-down battlefield.

Works in **WorkBuddy**, **opencode**, and **OpenAI Codex** from the same `SKILL.md` and bundled resources.

## What it does

Ten ordered passes, in three acts of one world:

| Act | Passes | What must become true |
|---|---|---|
| I — Dry world | 1. Lofting | Smooth cross-sections carried along every part, one continuous skin, same paint, all matte. |
| | 2. Clearcoat | Coloured base under a thin clear varnish with its own sharp sky reflection; no colour changes. |
| | 3. Rigging | Real skeleton, IK contacts, secondary motion, leather/cloth that folds. |
| | 4. Displacement | Real stones, cracks, and ridged kerbs; kerbs shake the vehicle; road colour stays. |
| | 5. Instancing | Model once, draw 40,000 with different clothes, heights, and timing. |
| | 6. Raymarching | Step a 3D cloud field toward the sun; same total light as before. |
| | 7. Shadows | Sharp at the contact, softer with distance, darker underneath; nothing hovers. |
| II — Weather turns | 8. Reflections | Storm clouds, dark wet road; wet ground mirrors the real scene—hero, trees, lamps—broken by ripples. |
| | 9. Particles | Dense water tail off each trailing contact, low mist, thousands of stretched drops, backlit. |
| III — Clouds open | 10. Bloom | Low sun straight ahead; only the brightest parts glow, darks stay dark. |

Every pass has acceptance checks, failure fixes, and an evidence requirement. The skill never lets bloom or wetness hide unfinished form, shadows, or materials.

## Install

### One command (installs for WorkBuddy + opencode + Codex)

From a clone of this repo:

```bash
# macOS / Linux / Git Bash on Windows
./install.sh
```

```powershell
# Windows PowerShell
.\install.ps1
```

The installer copies the skill to:

- **WorkBuddy:** `~/.workbuddy-ai/skills/realistic`
- **opencode and Codex:** `~/.agents/skills/realistic` (both read this location; installing once avoids duplicate skills)

### Manual install

**WorkBuddy** (global user skill):

```bash
git clone https://github.com/ypxv/realisticskill.git "$HOME/.workbuddy-ai/skills/realistic"
```

**opencode + Codex** (shared user skills directory):

```bash
git clone https://github.com/ypxv/realisticskill.git "$HOME/.agents/skills/realistic"
```

PowerShell equivalents:

```powershell
git clone https://github.com/ypxv/realisticskill.git "$HOME\.workbuddy-ai\skills\realistic"
git clone https://github.com/ypxv/realisticskill.git "$HOME\.agents\skills\realistic"
```

Notes:

- The folder name **must** be `realistic` (matching the `name:` in `SKILL.md`); the GitHub repo is called `realisticskill`.
- opencode also reads `~/.config/opencode/skills/`. Do not install a second copy there at the same time, or the same skill name appears from two locations.
- Restart the host if it does not pick up the new skill immediately. Codex and opencode usually detect skill changes automatically; WorkBuddy picks up user skills on reload/new session.

## Use it

| Host | How to invoke |
|---|---|
| **WorkBuddy** | `/realistic` — or `/realistic <subject>`, `/realistic 1-4`, `/realistic audit` |
| **Codex** | `$realistic make this Godot scene photoreal` — or pick it from `/skills` |
| **opencode** | Ask for the `realistic` skill, e.g. "Use the realistic skill to upgrade this Unity HDRP scene." The agent loads it through the native `skill` tool; it can also be selected implicitly from the description. |

Example prompts:

```text
/realistic upgrade this Three.js street-racing scene
$realistic run passes 1-7 on the hero character in this Godot project
Use the realistic skill to audit this Unreal 5.7 level against all ten passes
/realistic 8-10 --engine=unity
```

The skill starts by scanning the project, opening the matching engine adapter, creating a pass ledger, and capturing a baseline before editing.

## What's in the repo

```text
realisticskill/
├── SKILL.md                      # Core workflow and invariants (all hosts)
├── README.md
├── LICENSE                       # MIT
├── install.sh                    # Installs for WorkBuddy + opencode/Codex
├── install.ps1                   # Windows installer
├── agents/
│   └── openai.yaml               # Codex UI metadata / invocation policy
├── references/
│   ├── ten-passes.md             # Authoritative per-pass recipes, checks, failure fixes
│   ├── engine-matrix.md          # Paths/fallbacks per engine and pass
│   ├── subject-translation.md    # Racing, action, FPS, RPG, RTS, space, 2D/2.5D
│   ├── qa-and-guardrails.md      # Evidence protocol, metrics, tiers, final report
│   └── engines/
│       ├── threejs.md            # r183–r188 WebGL/WebGPU/TSL
│       ├── godot.md              # 4.4–4.7 Forward+/Mobile
│       ├── unity.md              # Unity 6 HDRP/URP
│       ├── unreal.md             # UE 5.4–5.7
│       └── generic.md            # Algorithms and tiers for any engine
├── scripts/
│   ├── realistic_scan.py         # Detects engine, capabilities, entry points, cautions
│   └── pass_ledger.py            # init / set / check the pass ledger
└── assets/
    └── pass-ledger-template.md
```

## Quick start for contributors

```bash
# Scan a game project
python scripts/realistic_scan.py /path/to/game --out realistic-scan.md --json realistic-scan.json

# Create and update a pass ledger
python scripts/pass_ledger.py init /path/to/game/realistic-ledger.md --engine godot --subject "hero rider"
python scripts/pass_ledger.py set /path/to/game/realistic-ledger.md 1 --status done \
  --evidence "docs/realistic/pass-01.png" --checks "silhouette smooth; matte base; palette unchanged" --perf "n/a"
python scripts/pass_ledger.py check /path/to/game/realistic-ledger.md
```

Requirements: Python 3.8+; helper scripts use only the standard library. Rendering and captures require the game's engine/toolchain.

## Engine coverage

- **Three.js** — r183–r188, WebGLRenderer (EffectComposer) and WebGPURenderer/TSL (`RenderPipeline`, `bloom()`, `ssr()`, `reflector()`), including r186 shadow changes and r188 SSR removal.
- **Godot 4** — 4.4–4.7, Forward+ path, 4.6 IK framework, SSR/glow/fog changes, MultiMesh, GPUParticles3D.
- **Unity 6** — HDRP and URP paths, planar reflections, VFX Graph, Volumetric Clouds, Cloth/Animation Rigging, RenderGraph full-screen passes.
- **Unreal Engine 5** — 5.4–5.7, Lumen, Nanite Tessellation, VSM, Volumetric Cloud, Niagara, Control Rig, Chaos Cloth, Substrate notes.
- **Generic** — capability test, formulas, pseudo-code, and fallback tiers for unlisted engines.

Engine APIs move quickly. Each adapter states the version range it targets and tells the agent to verify the installed revision before using an API. Version notes are current as of December 2026.

## Design principles

- **Preserve the look:** palette, identity, camera language, UI, gameplay.
- **Order matters:** dry world first, then weather, then clouds open.
- **Evidence or it is not done:** every pass needs before/after evidence and acceptance checks; if the environment cannot render, mark `UNVERIFIED` with exact manual steps.
- **No fake shortcuts:** no LUT/contrast crush, no global bloom haze, no darkening-only "wet" road, no fake cubemap reflections, no hovering contacts, no 40,000 scene nodes.
- **State the tier:** performance targets and fallbacks are recorded, never silently downgraded.

## License

MIT — see [LICENSE](LICENSE).

# /realistic Pass Ledger

- Engine: {{ENGINE}}
- Hero subject: {{SUBJECT}}
- Date: {{DATE}}
- Baseline evidence: TODO
- Target hardware / budget: TODO
- Palette swatches (baseline): TODO
- Contact set: TODO
- Weather states: TODO

## Invariants

- Preserve palette, identity, camera language, UI, and gameplay.
- Verify every pass at the same camera, FOV, time, seed, and resolution as the baseline.
- Passes 1–7 build the dry world; 8–9 are the storm/wet turn; 10 is the clouds-open bloom.
- No pass is DONE without evidence and acceptance checks. Mark UNVERIFIED or SKIPPED with a reason in Notes.
- Record the active quality tier and measured performance; never silently downgrade a requirement.

## Pass 1 — Lofting
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 2 — Clearcoat
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 3 — Rigging
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 4 — Displacement
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 5 — Instancing
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 6 — Raymarching
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 7 — Shadows
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 8 — Reflections (Act II: storm/wet)
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 9 — Particles (Act II: storm/wet)
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Pass 10 — Bloom (Act III: clouds open)
- Status: TODO
- Evidence: TODO
- Checks: TODO
- Perf: TODO
- Notes: TODO

## Final QA

- Palette / identity:
- Same total light (pass 6):
- Grounding / no hover:
- Reflection identity:
- Backlit spray:
- Darks stay dark (pass 10):
- Playability / regression tests:
- Performance (dry / storm / sunbreak):
- Active tier / fallbacks:
- Unverified or skipped items:

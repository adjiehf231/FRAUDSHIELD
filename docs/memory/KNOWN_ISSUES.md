# Known Issues — FRAUDSHIELD

- **KI-FS-001 (Resolved in Prototypes 2026-12-03):** Light-theme `--muted` (`#607083`) on `--raised` (`#e8edf2`) failed WCAG 2.2 AA (`4.30:1 < 4.5:1`), `render()` dropped keyboard focus on `#app.innerHTML` replacement, and HTML prototype enum strings drifted from `R03 §15`/`§24`. Remediated across `Atlas`, `Carbon`, and `Porcelain` prototypes prior to G1 selection.
- **KI-FS-002 (Open Governance):** Original binary/source `S2` (`a57299e5...`) was absent at repo initialization; consolidated companion published at `docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md` via `ADR-019`.

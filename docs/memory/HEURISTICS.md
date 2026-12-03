# Engineering Heuristics — FRAUDSHIELD

## HEUR-FS-001 — Preserve R03 Baseline & Reconcile via ADR/CR
Never silently modify `docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` (`1336cc4c...`). Record clarifications, conflict arbitrations (`D01`), and provenance notes in `docs/adr/` and `docs/memory/DECISIONS.md`.

## HEUR-FS-002 — Canonical State & Enum Parity Across UI & Backend
Always validate UI prototypes and frontend states against `R03 §15` and `§24` (`CREATED` replay, `ASSIGNED`/`INVESTIGATING`/`PENDING_APPROVAL`/`CLOSED`/`RETURNED` cases, `CONFIRMED_FRAUD`/`CONFIRMED_LEGITIMATE`/`INCONCLUSIVE` dispositions, `DRAFT`/`SUBMITTED`/`APPROVED`/`ACTIVE` policies) and enforce WCAG 2.2 AA (`>= 4.5:1` contrast) on every theme token pair.

## HEUR-FS-003 — Zero-Cost & Fail-Closed Admission Guard
Never infer live runtime health, model accuracy, or free-tier quota headroom from illustrative fixtures or stale telemetry (`> 24h` stale or `projected U >= 0.8` blocks costly admission).

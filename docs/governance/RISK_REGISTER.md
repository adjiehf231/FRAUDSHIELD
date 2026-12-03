# Risk Register (`RK01`–`RK26`) — FRAUDSHIELD v1.0

> **Canonical Source:** [`MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) §40 (`lines 2164–2212`) & [`G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](../qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) §09.
> **Closure Governance (`R03 §40`):** Every risk starts as **`OPEN / UNASSESSED`** at specification stage. No risk may be closed by documentation presence alone — closure requires reproducible passing evidence (`Q*`, `TN*`, `G0b`, `ML-G7`), named reviewer acceptance, and linked requirements. Security, data validity, and `Rp0` constraints cannot be waived.

---

## 1. Core Design & Operational Risks (`RK01`–`RK16`)

| Risk ID | Risk Description | Inherent L/I | Preventive Control & Mitigation | Owner | Linked Evidence / Gate | Current Status |
|---|---|---|---|---|---|---|
| `RK01` | Data leakage / label delay | `H / H` | As-of temporal split, prohibited future fields, label maturity policy (`R03`, `R09`) | ML Engineer | `Q13`, `T04.1` / `G3`, `G4` | `OPEN / UNASSESSED` |
| `RK02` | Synthetic domain bias | `H / H` | Separate benchmarks (Handbook, PaySim, IEEE-CIS), explicit disclosure, no production claim | ML Engineer | `Q16`, `ML-G7` / `G4` | `OPEN / UNASSESSED` |
| `RK03` | Dataset license / redistribution violation | `M / H` | Formal terms review, checksums, never commit restricted raw datasets publicly (`R03 §35`) | Owner | `Q17`, `FR12.4` / `G3` | `OPEN / UNASSESSED` |
| `RK04` | Class imbalance / false alarms overflow | `H / H` | `AP` optimization, capacity `K` aware review allocation, financial cost simulation (`R03 §26`/`§40`) | Risk Manager | `Q19`, `Q27`, `Q28` / `G4`, `G5`, `G7` | `OPEN / UNASSESSED` |
| `RK05` | Cloud function package size / cold-start latency | `H / H` | `G0b` PoC proof (`P1`–`P3`), lightweight native bundle without training deps, free fallback (`Render Free`) | Engineer | `G0b` (`AC02`–`AC04`), `TN04` / `G0b`, `G5` | `OPEN / UNASSESSED` |
| `RK06` | Free quota exhaustion / terms change / service pausing | `H / H` | Strict caps (`R12`, `R14`, `§36`), no upgrades, GitHub Pages offline snapshot | Owner / Admin | `G0b` (`E01`–`E10`), `Q10`, `Q34a/b` / `G0b`, `G9`, `G10` | `OPEN / UNASSESSED` |
| `RK07` | Data bloat / realtime fanout | `M / H` | Retention purge (`24h` target public), aggregation, usage monitoring, pause admission at threshold | Data Engineer | `Q20`, `TN13`, `TN22` / `G5`, `G9` | `OPEN / UNASSESSED` |
| `RK08` | Duplicate / lost events | `M / H` | Transactional outbox/inbox, canonical lock order, monotonic lease/epoch fencing, recovery tests | Engineer | `Q01`–`Q04`, `Q15`, `Q25`, `Q26` / `G5`, `G8` | `OPEN / UNASSESSED` |
| `RK09` | Model drift or incompatible artifact activation | `M / H` | Content/approval/envelope verification (`ADR-17`), staged serving check, atomic rollback | ML Engineer | `Q05`, `Q12`, `Q33a` / `G4`, `G8` | `OPEN / UNASSESSED` |
| `RK10` | Cross-tenant / security abuse | `M / H` | Private operational schema, `non-BYPASSRLS` backend role, composite `scope_id` FKs, scoped API, rate limit | Admin / Security | `Q07a/b`, `Q20a`, `Q30a`, `Q31`, `Q32` / `G0b`, `G2`, `G9` | `OPEN / UNASSESSED` |
| `RK11` | Overengineering / scope creep | `H / M` | 3 milestones, P0 before P1, P2 strictly deferred post-v1.0, CR governance (`CR-FS-*`) | Owner | Gate reviews `G0a`–`G10` | `OPEN / UNASSESSED` |
| `RK12` | UI generic ("AI-Slop") or inaccessible | `M / H` | Prototype rubric (`>= 90/100`), custom Precision Finance tokens, manual + Axe WCAG 2.2 AA tests | UX / QA | `G1` rubric, `Q14`, `TN08`–`TN10` / `G1`, `G9` | `OPEN / UNASSESSED` |
| `RK13` | AI-generated code quality defect | `M / H` | Independent code review, automated tests, dependency/license audit | Owner | CI + `Orchestrator Gate 2` + `Q*` / `G2`–`G9` | `OPEN / UNASSESSED` |
| `RK14` | Local hardware limitation | `M / M` | Parquet columnar sampling, CPU-friendly XGBoost/LightGBM, profile-based local execution | Engineer | Local PoC & `G4`/`G8` runs | `OPEN / UNASSESSED` |
| `RK15` | Misleading portfolio / compliance claims | `M / H` | Executed evidence disclosure, source/mode badges, no fabricated metrics, zero statutory claims | Owner | `NFR12`, `Q22`, `G10` case study audit | `OPEN / UNASSESSED` |
| `RK16` | Approval bypass / feedback label poisoning | `M / H` | Distinct maker-checker actor + content hash verification (`R10`), verified label maturity policy (`R09`) | Risk Manager | `Q06`, `Q24`, `Q28a/b`, `Q35a` / `G6`, `G8` | `OPEN / UNASSESSED` |

---

## 2. Extended Operational & R02/R03 Residual Risks (`RK17`–`RK26`)

| Risk ID | Risk Trigger / Event | Inherent L/I | Preventive Control & Contingency | Owner | Linked Evidence / Gate | Current Status |
|---|---|---|---|---|---|---|
| `RK17` | Vercel suspension (`503` or account restriction) | `M / H` | Hard `Rp0` caps (`U < 0.8`); contingency: independent GitHub Pages static showcase fallback | Owner | `TN20`, `Q11`, `G0b` / `G10` | `OPEN / UNASSESSED` |
| `RK18` | Cloud CPU / resource exhaustion (`U >= 0.8` or warning `Umax >= 60%`) | `H / H` | Atomic resource reservation (`IS-09`), strict settlement (`Q34a`), stop replay without paid upgrade | Engineer | `TN16`, `Q10`, `Q34a/b` / `G0b`, `G9` | `OPEN / UNASSESSED` |
| `RK19` | Anonymous demo signup abuse / farming | `M / H` | Verified-unscoped bootstrap (`API-005`), rate limits / CAPTCHA, freeze admission & purge (`Q20a`) | Admin | `Q07a/b`, `Q20a`, `TN22` / `G0b`, `G2`, `G9` | `OPEN / UNASSESSED` |
| `RK20` | Feature state race condition | `M / H` | Ordered §36 locking, CAS versioning, epoch fencing; retry or quarantine | Engineer | `TN15`, `Q01`, `Q34b` / `G5`, `G9` | `OPEN / UNASSESSED` |
| `RK21` | Serving bundle / artifact hash mismatch | `M / H` | Separate content/approval/release envelope (`ADR-17`); activation gate rejects mismatch & rolls back | ML Engineer | `Q30`, `Q33`, `Q33a`, `TN18` / `G4`, `G8` | `OPEN / UNASSESSED` |
| `RK22` | Synthetic data shortcut in model generalization | `H / H` | Frozen scenario holdout, ablation benchmarking; full limitation disclosure (`R02`, `R13`) | ML Engineer | `Q16`, `ML-G7` / `G4` | `OPEN / UNASSESSED` |
| `RK23` | Feedback label contamination | `M / H` | Separate `source_truth` vs `analyst_dispositions` vs verified `feedback_labels`; quarantine unverified labels | Risk Manager | `Q24`, `Q35` / `G6` | `OPEN / UNASSESSED` |
| `RK24` | Cross-session cache or subscription leakage | `M / H` | `no-store` headers, RLS + pooler cleanup (`SET LOCAL`), revoke token / polling fallback | Admin / Security | `Q07`, `Q07a/b`, `Q31`, `Q32`, `Q36` / `G2`, `G5`, `G9` | `OPEN / UNASSESSED` |
| `RK25` | Partial batch recovery cursor gap | `M / H` | Atomic per-event commit (`ADR-08`), progress persistence (`ADR-09`), contiguous suffix key recovery | Engineer | `TN17`, `Q15`, `Q25`, `Q26`, `Q34b` / `G5`, `G8` | `OPEN / UNASSESSED` |
| `RK26` | Generic UI deviation from Precision Finance spec | `M / H` | Pre-`G1` rubric `>= 90/100`, WCAG AA + responsive checks (`320–1920` CSS px), `G9` visual verification | UX / QA (PO final) | `G1` rubric, `Q14`, `TN09` / `G1`, `G9` | `OPEN / UNASSESSED` |

# Anti-Patterns — FRAUDSHIELD

## ANTI-FS-001 — AI-Slop & Unverified Metric Fabrication
Never render generic dark-black (`#000`) or neon-blur templates, emoji navigation icons, unverified ML metrics (`N/A` when not measured), or fake live connections in prototypes or UI views (`R13`, `NFR12`, `UI_UX_MASTER_SPECIFICATION` §02).

## ANTI-FS-002 — Silent Blueprint Mutation & Hash Falsification
Never overwrite `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` silently or claim an unverified historical checksum on reconstructed artifacts (`G0b §01`).

## ANTI-FS-003 — Large-Integer `OverflowError` & Silent `float32` `Inf` Quantization
Never call `math.isfinite(val)` on arbitrary JSON integers without catching `OverflowError` ($\ge 10^{309}$), and validate finite IEEE-754 `float32` bounds (`struct.pack("!f", fval)`) before `np.float32` / `xgb.DMatrix` ingestion so values like `1e40` quarantine cleanly (`422 INVALID`) instead of overflowing to `inf` (`packages/features/fraudshield_features/as_of.py`).

## ANTI-FS-004 — Lax Pydantic `int` Bool-Coercion & Early-Return Validation Bypass
Use `StrictInt`/`StrictStr` on FastAPI boundary contracts so JSON booleans (`true`/`false`) are never coerced to integers (`1`/`0`), and validate `bool`/integer/range preconditions at function entry before fault or mismatch early returns (`services/api/fraudshield_serving/app.py`, `packages/domain/fraudshield_domain/scoring.py`).

## ANTI-FS-005 — Fail-Open Approval Checks & Partial `FSC-03` Envelope Cross-Bindings
Require positive allowlist assertions (`checker_actor_type == "HUMAN"`, `simulated is False`, `target_kind == "BUNDLE"`, non-empty IDs) and verify every cross-bound identifier (`bundle_id`, `approval_id`, `content_hash`, `artifact_hash`, `environment`) across manifest, approval, and release envelope before atomic pointer swap (`packages/domain/fraudshield_domain/canonical.py`).

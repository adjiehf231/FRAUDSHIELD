# Lessons Learned — FRAUDSHIELD

## LESSON-FS-001 — Automated Contrast & Focus Checks Catch Pre-G1 Prototype Regressions
Checking calculated sRGB contrast ratios across every semantic surface pair (`--raised`, `--selected`, `--surface`) and tracing DOM focus across re-renders prevents subtle WCAG AA regressions before formal moderated G1 testing.

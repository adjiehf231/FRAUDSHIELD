# Technical Debt — FRAUDSHIELD

- **TD-FS-001:** Executable OpenAPI/JSON Schema/Pydantic models (`packages/contracts/`), Alembic migrations (`migrations/`), and Playwright/Axe test suites (`tests/e2e/`) are deferred until `G0b` PASS and `G2` repository foundation.
- **TD-FS-002:** HTML prototypes use single-file DOM replacement (`app.innerHTML`) with focus restoration; production Next.js frontend (`apps/web/`) will use React component reconciliation and Radix primitives (`R03 §35`).

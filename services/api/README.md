# services/api

Python FastAPI scoring, workflow, and PostgreSQL persistence authority (`R03 §04, §23, §35`).

- **`fraudshield_serving/` (`G0b P1`):** Isolated native XGBoost PoC scoring package pinned in `requirements-serving.lock.txt` (`17` distributions, verified via `scripts/verify/verify-p1-serving.py`). **Do not mix DB drivers into `.venv`.**
- **`fraudshield_api/` (`G0b P2`):** `FastAPI` + `SQLAlchemy` + `PostgreSQL 16` (`NOBYPASSRLS` `fs_api_role`) control-plane implementing `API-005..014`, `API-036`, `API-042`, `API-052`, `API-079`, `API-091`, `API-093`, `IS-06..10`, `IS-14`, §36 lock ordering, and `FSC-02/03` enforcement (`requirements-p2-local.txt`).

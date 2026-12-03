# infra/local

Local Docker Compose profiles for FRAUDSHIELD:
- **Implemented (`G0b P2`):** `postgres` (`postgres:16-alpine` on `127.0.0.1:5433`, restricted `fs_api_role` `NOBYPASSRLS`, private schema `fs_private`) and `postgrest` (`public.ecr.aws/supabase/postgrest:v16.1` on `127.0.0.1:5434`, exposing `api_public` only for `TC-11` direct-DB isolation proof) in `docker-compose.yml`.
- **Deferred (`G2`/`G8`):** Valkey, Kafka KRaft, worker runtime, MLflow, and Prometheus/Grafana observability profiles remain deferred to downstream gates (`R03 §16, §35`).

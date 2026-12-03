# ADR-019: Penutupan Dokumen Sumber S2, Rekonsiliasi D01 & Integrasi AI Master Orchestrator

- **ID / Change Request:** `ADR-019` / `CR-FS-2026-001`
- **Status:** Accepted (Specification & Governance Level — Runtime `G0b` tetap `HOLD` / `NOT RUN`)
- **Date:** `2026-12-03`
- **Owner:** Product/Account Owner (`adjiehf231`)
- **Supersedes / Clarifies:** `D01` di `docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md` §12 dan selaras dengan `R03 §01` & `§37`

---

## 1. Konteks

Saat inisialisasi repositori FRAUDSHIELD, terdapat tiga hal yang memerlukan penutupan tata kelola resmi sesuai prosedur Change Control `R03 §01`:

1. **Dokumen Sumber S2 Tidak Hadir di Workspace:** `G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md` §12 merujuk `S2: G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md` (expected SHA-256 `a57299e5770ed7278c55a369065074aeb0b1c6281db9b828fd6c1fe80c370bee`), namun file fisik `S2` tersebut tidak ada pada direktori sumber awal maupun remote repository kosong.
2. **Discrepancy `D01` (R03 §37 vs G0b PLAN §05):**
   - `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` §37 baris 2041 menyebut *"Self-authored fixture + trained representative tabular artifact shape (not final restricted dataset)"*.
   - `G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md` §03 dan §12 (`D01`) mensyaratkan *"self-authored native two-tree artifact without training"*.
3. **Integrasi `AI-MASTER-ORCHESTRATOR-DEVELOPMENT`:** Mengikat sistem orkestrasi agen (`ai-orchestrator/`) agar selaras dengan stack FRAUDSHIELD (Next.js + FastAPI Python + SQLAlchemy/Alembic + PostgreSQL + Rp0 boundary) tanpa mengubah kontrak fungsional R03.

---

## 2. Keputusan

### 2.1 Penutupan Dokumen Sumber `S2` (Tanpa Pemalsuan Hash)
- **Integritas Baseline `R03` (`S1`) Dipertahankan:** `docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` tidak dimodifikasi secara byte agar checksum kanonik `1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45` tetap utuh dan terverifikasi.
- **Rekonstruksi Terkonsolidasi `S2`:** Karena seluruh spesifikasi normatif `S2` (fixture oracle `V01–V08`, temporal/replay/accounting fixtures, batas beban PoC, formula `U(r)/B(r)/c(r)`, dan matriks `AC01–AC12`, `AC-D1/D2`, `E01–E13`) telah dioperasionalkan secara eksplisit di `G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`, diterbitkan dokumen pendamping terkonsolidasi:
  - [`docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md`](../qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md) (`FS-G0B-PLAN-001-RECONCILED`).
- **Transparansi Provenance:** Dokumen pendamping ini secara eksplisit mencatat bahwa ia merupakan konsolidasi dari spesifikasi yang tertanam di `FS-G0B-EXEC-001` dan `R03`, **bukan** klaim pemulihan biner file lama ber-hash `a57299e5...`. Pada pemeriksaan `ENV-01` nanti, checksum yang dicatat adalah hash aktual file terkonsolidasi ini (atau file asli `a57299e5...` bila pemilik mengunggah salinan aslinya).

### 2.2 Rekonsiliasi `D01` (Batas No-Training pada G0b)
- **Keputusan Resmi Pemilik:** Menetapkan secara mengikat bahwa **G0b PoC menggunakan artefak native dua-pohon yang disusun manual (self-authored deterministic XGBoost atau LightGBM model artifact) TANPA proses training** untuk membuktikan kompatibilitas paket, ABI runtime, golden vector parity (`<= 1e-6`), dan eksekusi inferensi native aktual di free-tier cloud (`AC02`, `AC03`).
- **Batas Klarifikasi R03 §37:** Frasa *"trained representative tabular artifact shape"* pada R03 §37 dimaknai secara operasional sebagai *bentuk struktur artefak tabular representatif yang kompatibel dengan engine inferensi native*, bukan izin menjalankan *model training* di fase G0b. Training model tetap dikunci hingga fase `G3` (dataset admission) dan `G4` (champion research).
- **Guard Penolakan:** Diagnostic portabel murni (mis. evaluasi fungsi Python polos tanpa memuat serialisasi artefak engine native) tetap **tidak dapat meluluskan `AC02`**. Jika authoring artefak native tidak layak di free-tier, eksekusi wajib `HOLD` dan eskalasi ADR baru.

### 2.3 Integrasi `ai-orchestrator` (`PROJECT_CONTEXT.md`)
- Repositori `AI-MASTER-ORCHESTRATOR-DEVELOPMENT` (`0822520`) ditempatkan di `ai-orchestrator/` dengan `PROJECT_CONTEXT.md` yang diikat ke `PROJECT_ID: FS`, `DB_NAME: fraudshield_db`, `SRC_DIR: services/api`, dan `COMPONENTS_DIR: apps/web/src/components`.
- Living memory proyek diinisialisasi di `docs/memory/` dan check registry workspace di `orchestrator-checks.json`.

---

## 3. Konsekuensi & Kriteria Penerimaan

- **Positif:** `D01` dan status `S2` tertutup secara transparan dan dapat diaudit tanpa melanggar integritas checksum `S1` (`R03`) maupun prinsip anti-fabrikasi bukti.
- **Batasan yang Tetap Berlaku:** Keputusan ini **tidak** membuka izin implementasi kode aplikasi penuh, training model, maupun deployment berbayar. Seluruh `TC-01`–`TC-39` dan `AC01`–`AC12` tetap berstatus `NOT RUN`, dan gerbang `G0b` tetap `HOLD` hingga eksekusi `P0`–`P7` diotorisasi dan diverifikasi.

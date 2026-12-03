# G0b TECHNICAL FEASIBILITY PLAN (RECONCILED BASELINE)
**FRAUDSHIELD v1.0**  
Real-Time Financial Fraud Detection & Risk Intelligence Platform  
Consolidated Feasibility Parameters • Fixtures • Resource Quotas • Acceptance Criteria

**ID: FS-G0B-PLAN-001-RECONCILED | Version 1.0 | 03 December 2026**  
Reconciled via: [`docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md`](../adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md) (`CR-FS-2026-001`)  
Companion Baseline: [`docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md`](../architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md) (`FS-BP-001 v1.0 R03`) & [`docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](./G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md) (`FS-G0B-EXEC-001`)

> [!IMPORTANT]
> **Catatan Provenance Sumber S2:** Dokumen ini adalah konsolidasi resmi seluruh spesifikasi teknis `FS-G0B-PLAN-001` yang sebelumnya telah dituangkan ke dalam `G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md` (§02–§12) dan `MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md` (§36–§38), disusun untuk menutup absennya file sumber awal ber-hash `a57299e5770ed7278c55a369065074aeb0b1c6281db9b828fd6c1fe80c370bee` saat inisialisasi repositori. Dokumen ini **tidak mengklaim** memiliki checksum `a57299e5...`; verifikasi `ENV-01` wajib mencatat SHA-256 aktual dokumen ini (kecuali pemilik memulihkan file asli `a57299e5...`).

---

## 1. Tujuan & Batas Eksperimen (`Rp0` / No-Training)
1. Membuktikan bahwa satu jalur inferensi representatif *end-to-end* dapat berjalan secara **native** pada tier gratis publik (**Vercel Hobby + Supabase Free**, atau fallback bersyarat **Render Free**, serta **GitHub Pages** independen statis) dengan biaya layanan tambahan **Rp0**.
2. Membuktikan kontrol keamanan (`API-005` bootstrap verified-unscoped, isolasi `scope_id`, `non-BYPASSRLS`, pool context cleanup, revocation/polling), keandalan (`idempotency_requests`, lease/fencing, durable partial progress, canonical lock order), dan akuntansi resource (`FSC-02`).
3. **Batas Eksplisit (`D01` Reconciled via `ADR-019`):**
   - **Tidak ada model training** pada fase G0b (`AC02` menggunakan artefak native dua-pohon yang disusun manual/*self-authored* untuk XGBoost atau LightGBM).
   - **Tidak ada dataset eksternal terbatas** (`DS-A`/`DS-B`/`DS-C` menunggu G3); seluruh data uji adalah fixture sintetis buatan sendiri.
   - **Tidak ada pengembangan UI aplikasi penuh atau rilis produksi**.

---

## 2. Arsitektur Kandidat & Provider Planning Reference

| Komponen | Target Lokal (P1–P2) | Target Publik Gratis (P3–P6) | Batas Referensi Perencanaan (Belum Terverifikasi di Akun) |
|---|---|---|---|
| Frontend / API | Local Python + Next.js/CLI | Vercel Hobby (personal noncommercial) | 4 active CPU-h/bln, 360 GB-h/bln, 1M invocations/bln (guard 80%) |
| Database / Auth / Realtime | PostgreSQL lokal (restricted non-BYPASSRLS) | Supabase Free | 500 MB DB (guard 400 MB), 5 GB uncached + 5 GB cached egress, 2M Realtime msg/bln, 100 msg/s |
| Static Fallback Showcase | Local build verification | GitHub Pages (public repo) | Independen 100% dari Vercel/Supabase |
| Conditional Fallback API | — | Render Free (hanya jika jalur utama gagal) | 750 free instance-hours/workspace/bln (sleep setelah 15 menit idle) |

*Seluruh angka allowance di atas adalah referensi perencanaan dan wajib diverifikasi pada akun aktual saat `TC-01` (`E01`) sebelum provisioning.*

---

## 3. Spesifikasi Model Oracle & Native Two-Tree Candidate (`§05–§07`)
- **Fitur Terurut:** `[amount, prior_count_24h]`, preprocess identitas.
- **Fungsi Deterministik:**
  - $A = -1$ jika $\text{amount} < 100000$, selain itu $+1$
  - $B = 0$ jika $\text{prior\_count\_24h} < 3$, selain itu $+1$
  - $z = A + B$, $p = \frac{1}{1 + e^{-z}}$, kalibrator identitas, $S = 100p$ (tidak dibulatkan).
- **Matriks Biaya & Keputusan:** $\text{APPROVE} = 100p$, $\text{DECLINE} = 100(1-p)$, $\text{VERIFY} = 90$, $\text{REVIEW} = 80$; wajib `REVIEW` jika `prior_count_24h >= 3`. Band risiko: `LOW [0,30)`, `MEDIUM [30,60)`, `HIGH [60,90)`, `CRITICAL [90,100]`.
- **Golden Vectors (`V01`–`V08`):** Toleransi absolut margin/probabilitas $\le 10^{-6}$; bidang diskret eksak; `V05` -> `PAUSED_CAPACITY`; `V06` (amount negatif / NaN / Inf / label terlarang) -> `INVALID` karantina; `V07` (fault inferensi pada bundle dikenal) -> `UNSCORED REVIEW` jika slot tersedia; `V08` (hash mismatch) -> `PAUSED_UNAVAILABLE`.

---

## 4. Batas Beban PoC & Formula Akuntansi Resource (`§08–§12`)
- **Batas PoC Harian:** $\le 300$ offered source events/hari, $\le 150$ scoring requests (termasuk retry), $\le 300$ request API lain; alokasi eksperimen PoC $\le 5\%$ verified allowance; batas pengaman sistem `U(r) >= 0.8` menolak operasi berat (`429 RESOURCE_BUDGET_EXHAUSTED`).
- **Formula:**
  - $U(r) = \frac{O + E + R}{L}$, $B(r) = \max(0, 0.8L - O - E - R - H)$
  - $c(r) = \lceil 1.25 \times \max(\text{measured relevant cost}) \rceil$
  - Batas aditif harian $= \min\left(1000, \left\lfloor \frac{\min B(r)}{\text{remaining days} \times c(r)} \right\rfloor\right)$
- **Sampel Kinerja PoC:**
  - *Warm benchmark:* 30 batch sukses $\times$ 5 event (150 event dengan customer ID sintetis berbeda), `p95 <= 2000 ms`, 0 kegagalan tak terduga.
  - *Cold benchmark:* target 5 observasi cold start alami (tanpa keepalive/abuse redeploy).

---

## 5. Kriteria Penerimaan Mandatori & Diagnostik (`AC01–AC12`, `AC-D1/D2`)
Seluruh 12 kriteria wajib (`AC01`–`AC12`) dan 2 kriteria diagnostik opsional (`AC-D1` SHAP/native additivity, `AC-D2` graph/strategy/export bounds) yang dijabarkan pada [`G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md`](./G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md#L720-L738) berlaku penuh. Status saat ini: **NOT RUN (G0b Gate: HOLD)**.

# OpenBind Blind Challenge 1 — v2 Hybrid Method Report

- **Author:** Muhammad Abdullah Khan (`abdullah.khan.pharmd@gmail.com`) | Department of Pharmaceutics, Faculty of Pharmaceutical Sciences, Government College University Faisalabad (GCUF), Pakistan | ORCID: `0009-0009-8867-6526`
- **Generated:** 2026-12-04 15:35 UTC
- **Target:** Zika Virus (ZIKV) NS2B-NS3 Protease (400 blinded ligands; canonical closed-state reference `PDB: 29HN`)
- **Proprietary Data / Code / Weights:** None (100% open-source MIT/BSD/Apache tools + public RCSB PDB structures)

## 1. Method Summary

1. **Closed-State Protein Templating & Orthosteric Pocket Conditioning (Boltz-2 v2.2.1):**
   - All 400 blinded ligands were co-folded against ZIKV NS2B-NS3 using Boltz-2 (`--use_potentials`, cached MSAs, seed `101`) conditioned on closed-state `29HN.cif` (`threshold = 1.5 A`) and orthosteric active-site pocket residues (`A:39-40, B:42,120,121,126,142,152`, `max_distance = 6.0 A`).
   - `blind_challenge_001`–`025` used forced template/pocket conditioning (`10` diffusion samples, NVIDIA A100); `blind_challenge_026`–`050` (NVIDIA T4) and `blind_challenge_051`–`400` (NVIDIA L4) used soft template/pocket conditioning (`5` diffusion samples).
   - Candidate pools were combined with cached v1 Boltz-2 samples (`5` samples per ligand) for joint selection.

2. **Public RCSB ZIKV Holo Reference Bank (Zero Test Overlap):**
   - Queried public RCSB PDB (`>= 90%` NS3 sequence identity), yielding `209` holo complexes (`138` matched mmCIFs; `101` successfully aligned onto the canonical `29HN` NS3 C-alpha frame via Kabsch SVD), with strictly `0/400` exact-ligand overlap with the blinded test set.

3. **Adaptive Hybrid PoseBusters + Holo-MCS Selection & ConstrainedEmbed Refinement:**
   - Every candidate pose (`boltz2_v2` + `boltz2_v1`) was audited with the full `PoseBusters` (`config="redock"`) geometry/sterics/chirality suite and scored for symmetry-aware Maximum Common Substructure (MCS) heavy-atom core RMSD against the top aligned public RCSB holo analog (`Tanimoto >= 0.40`).
   - When a strong public holo analog existed (`Tanimoto >= 0.50`) and no PoseBusters-passing Boltz-2 pose achieved `MCS core RMSD <= 1.25 A`, an RDKit `ConstrainedEmbed` pose tethered onto the aligned public holo core (`MMFF94s` restrained relaxation + steric clash screening) was generated inside the best v2 Boltz-2 receptor frame and admitted **only** if it passed all PoseBusters checks (`pb_pass_all = True`).
   - Final selection strictly prioritized `pb_pass_all` -> `pb_pass_dock` -> `pb_checks_passed`, preferring Boltz-2 v2 whenever it nailed the holo MCS core (`<= 1.25 A`), otherwise picking the lowest MCS-RMSD PoseBusters-passing pose (for `Tanimoto >= 0.40` & `mcs_atoms >= 9`) or highest-confidence Boltz-2 v2 pose (for novel chemotypes `Tanimoto < 0.40`).

## 2. Quantitative Validation & Submission Metrics

Update, 19 December 2026. The blind result quoted below was read from the live leaderboard before the close. The OpenBind final leaderboard result is 47.5% pose success (190/400), with 398/400 poses passing PoseBusters validity, LDDT-PLI 0.6835, BiSyRMSD 3.0423 A, and rank 44 of 56 entries (51 teams and 5 organiser baselines).

| Metric | Result |
| :--- | :--- |
| **Official `validate_structure_submission`** | **PASS (`0` errors / 400 PDBs)** |
| **PoseBusters DOCK Pass Rate** | **`400 / 400` (`100.00%`)** |
| **PoseBusters ALL Pass Rate (incl. chirality)** | **`399 / 400` (`99.75%`)** (local PoseBusters run in our evaluation pipeline; the organisers' final-board PoseBusters evaluation below scored `398 / 400`) |
| **Selected Pose Source Breakdown** | `boltz2_v2`: `247` \| `holo_mcs_tether`: `79` \| `boltz2_v1`: `74` |
| **Blind Result (organisers' scoring, final board, closed 16 December 2026, all 400 ligands)** | `47.5%` pose success (`190 / 400`), `398 / 400` poses PoseBusters-valid, LDDT-PLI `0.6835`, BiSyRMSD `3.0423 A`, rank `44` of `56` entries (51 teams and 5 organiser baselines; ahead of the organisers' Boltz-2 baseline at `28.7%`, rank `48`). An earlier version of this table quoted `49%` (`98 / 200`) and `76 of 101`; that was a live reading taken before the close that scored about half of the ligands, and it is superseded. |
| **Mean Boltz-2 Confidence Metrics** | `confidence_score = 0.9589`, `ligand_iptm = 0.9752`, `iptm = 0.9748`, `ptm = 0.9804` |
| **LOPO 2025 RCSB Crystal Benchmark (`n = 14`, standalone tether-only)** | `3 / 14` (`21.4%`) `< 1.5 A` + PB (e.g., `9RM6`: `0.301 A`, `7I9S`: `0.499 A`, `7HOO`: `1.105 A`; median `2.31 A`; failed/clashing tethers are automatically rejected by the PoseBusters gate in favor of co-folded Boltz-2 v2 poses) |

## 3. Open-Source Code & Artifacts (This Directory)

- [`openbind_v2_core.py`](./openbind_v2_core.py) — Chunked resumable Boltz-2 v2 templating/pocket runner & public RCSB holo bank builder.
- [`openbind_v2_eval.py`](./openbind_v2_eval.py) — Parallel PoseBusters + Holo-MCS hybrid selector, LOPO crystal benchmark, and official submission packager.
- [`v2_selected.csv`](./v2_selected.csv) — Per-ligand selection audit across all 400 blinded ligands.
- [`lopo_2025_benchmark.csv`](./lopo_2025_benchmark.csv) — Leave-One-PDB-Out 2025 RCSB crystal benchmark table.

## 4. Reproducibility note (added 2026-12-16)

`openbind_v2_eval.py` cannot be run from this repository as published. It imports `openbind_core` and `openbind_eval`, and (inside the packaging step) the organisers' `structure_validation`; none of these three modules is published here. `openbind_v2_core.py`, `v2_selected.csv` and `lopo_2025_benchmark.csv` are published. The submitted selection is recorded per ligand in `v2_selected.csv`; the per-sample Boltz-2 structures it was chosen from are not published.

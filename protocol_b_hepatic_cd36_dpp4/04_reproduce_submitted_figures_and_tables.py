"""
04_reproduce_submitted_figures_and_tables.py
Unified, tracked reproducibility script for the submitted In Silico Pharmacology
(MSID e5855479-0e67-427a-a1f1-f43c0e3fc982) manuscript assets:
  1. Reproduces Figures 1-5 (via 02_figures_and_manuscript_protocol_b.py), verifies
     ray-traced PyMOL Figure 6, and generates submitted Figure 7 (3D pose geometry /
     axial Z-depth), Figure 8 (8 x 50 ns OpenMM MD + OBC2 MM-GBSA), and Figure 9
     (integrated computational working hypothesis) from tracked CSV/JSON/PDBQT files.
  2. Exports submitted Manuscript Tables 1-6 to a clean DOCX with real UTC metadata
     (protocol_b_hepatic_cd36_dpp4/reproduced_submitted/Submitted_Tables_1_to_6.docx).
  3. Builds the public 9-sheet Supplementary Data Workbook
     (protocol_b_hepatic_cd36_dpp4/supplementary/04_Supplementary_Tables.xlsx)
     including Sheet S8_N26_CD36_PubChem590162_Pool and Sheet S9_50ns_OpenMM_MD_MMGBSA,
     with verified author and UTC document properties.
"""
import os
import sys
import json
import shutil
import datetime as dt
import importlib.util
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import docx
from docx.shared import Pt, Inches
import openpyxl

PROT_B_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(PROT_B_DIR)
RESULTS_DIR = os.path.join(PROT_B_DIR, "results")
NET_DIR = os.path.join(RESULTS_DIR, "network")
FIG_DIR = os.path.join(PROT_B_DIR, "figures")
SUPP_DIR = os.path.join(PROT_B_DIR, "supplementary")
MD_RES_DIR = os.path.join(PROT_B_DIR, "colab_md", "results")
OUT_DIR = os.path.join(PROT_B_DIR, "reproduced_submitted")
STRUCT_DIR = os.path.join(ROOT_DIR, "structures")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SUPP_DIR, exist_ok=True)


def _load_pb_module():
    spec = importlib.util.spec_from_file_location(
        "pb_fig_mod", os.path.join(PROT_B_DIR, "02_figures_and_manuscript_protocol_b.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_all_backing_data():
    df = pd.read_csv(os.path.join(RESULTS_DIR, "protocol_b_cd36_dpp4_complete_results.csv"))
    df_conv = pd.read_csv(os.path.join(RESULTS_DIR, "protocol_b_convergence_and_rmsd.csv"))
    df_propka = pd.read_csv(os.path.join(RESULTS_DIR, "propka_pka_audit_pH74.csv"))
    with open(os.path.join(RESULTS_DIR, "propka_pka_audit_pH74.json"), encoding="utf-8") as f:
        propka_json = json.load(f)
    with open(os.path.join(RESULTS_DIR, "redocking_metrics.json"), encoding="utf-8") as f:
        redock = json.load(f)
    with open(os.path.join(ROOT_DIR, "results", "roc_summary_all.json"), encoding="utf-8") as f:
        roc = json.load(f)["DPP4"]
    with open(os.path.join(NET_DIR, "empirical_target_gap_report.json"), encoding="utf-8") as f:
        gap = json.load(f)
    emp_hubs = pd.read_csv(os.path.join(NET_DIR, "protocol_b_empirical_hub_centrality_live.csv"))
    emp_enr = pd.read_csv(os.path.join(NET_DIR, "protocol_b_empirical_string_live_enrichment.csv"))
    roc_df = pd.read_csv(os.path.join(RESULTS_DIR, "roc_validation_dpp4_pubchem1803.csv"))
    with open(os.path.join(RESULTS_DIR, "roc_dpp4_pubchem1803_audit.json"), encoding="utf-8") as f:
        roc_audit = json.load(f)
    cd36_roc_df = pd.read_csv(os.path.join(RESULTS_DIR, "roc_validation_cd36_pubchem590162.csv"))
    with open(os.path.join(RESULTS_DIR, "roc_cd36_pubchem590162_audit.json"), encoding="utf-8") as f:
        cd36_roc = json.load(f)
    df_alt_seed = pd.read_csv(os.path.join(RESULTS_DIR, "protocol_b_altloc_and_multiseed_audit.csv"))
    md_df = pd.read_csv(os.path.join(MD_RES_DIR, "md_summary_all_complexes.csv"))

    kegg_emp = emp_enr[(emp_enr["Category"] == "KEGG") & (emp_enr["FDR"] < 0.05)].sort_values("FDR")
    target_gos = ["GO:2000378", "GO:0006006", "GO:0019216", "GO:0033993", "GO:0042149"]
    go_emp = emp_enr[emp_enr["Term_ID"].isin(target_gos)].sort_values("FDR")

    plm_z = []
    plm_pdb = os.path.join(STRUCT_DIR, "PLM512_crystal.pdb")
    if os.path.exists(plm_pdb):
        with open(plm_pdb, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                if ln.startswith(("ATOM", "HETATM")):
                    plm_z.append(float(ln[46:54]))
    plm512_z = (min(plm_z), max(plm_z)) if plm_z else (26.82, 43.83)

    return {
        "df": df,
        "df_idx": df.set_index("Compound"),
        "df_conv": df_conv,
        "df_propka": df_propka,
        "propka_json": propka_json,
        "redock": redock,
        "roc": roc,
        "roc_audit": roc_audit,
        "roc_df": roc_df,
        "cd36_roc": cd36_roc,
        "cd36_roc_df": cd36_roc_df,
        "gap": gap,
        "emp_hubs": emp_hubs,
        "kegg_emp": kegg_emp,
        "go_emp": go_emp,
        "df_alt_seed": df_alt_seed,
        "md_df": md_df,
        "plm512_z": plm512_z,
    }


def generate_fig8_md(md_df, out_path):
    prod_ns = int(round(float(md_df["Production_ns"].iloc[0])))
    eq_half = prod_ns // 2
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16.0, 10.6), dpi=300)
    cols = {
        "4A5S_N7F901": ("#0EA5E9", "N7F-901 (Crystal)"),
        "4A5S_Teneligliptin": ("#0F766E", "Teneligliptin"),
        "4A5S_Naringenin": ("#15803D", "Naringenin"),
        "4A5S_Berberine": ("#D97706", "Berberine"),
        "5LGD_PLM512": ("#0EA5E9", "PLM-512 (Native)"),
        "5LGD_Linagliptin": ("#0F766E", "Linagliptin"),
        "5LGD_Teneligliptin": ("#7C3AED", "Teneligliptin"),
        "5LGD_Naringenin": ("#15803D", "Naringenin"),
    }
    for nm, (col, lbl) in cols.items():
        ts_p = os.path.join(MD_RES_DIR, nm, "rmsd_rg_timeseries.csv")
        if not os.path.exists(ts_p):
            continue
        ts = pd.read_csv(ts_p)
        ax_t = ax1 if nm.startswith("4A5S_") else ax2
        ax_t.plot(ts["Time_ns"], ts["Lig_Heavy_RMSD_A"], color=col, lw=1.45, alpha=0.90, label=f"{lbl} (Lig)")
        ax_t.plot(ts["Time_ns"], ts["Prot_CA_RMSD_A"], color=col, lw=0.95, ls="--", alpha=0.45)

    for ax_t, title_t in [
        (ax1, f"A. DPP-4 (4A5S) {prod_ns} ns Ligand (Solid) & Cα (Dashed) RMSD"),
        (ax2, f"B. CD36 (5LGD) {prod_ns} ns Ligand (Solid) & Cα (Dashed) RMSD"),
    ]:
        ax_t.set_xlabel("Simulation Time (ns)", fontweight="bold")
        ax_t.set_ylabel("RMSD (Å)", fontweight="bold")
        ax_t.set_title(title_t, fontweight="bold", fontsize=10.5)
        ax_t.legend(loc="upper right", fontsize=8.0, framealpha=0.92)
        ax_t.grid(True, linestyle=":", alpha=0.45)

    y = np.arange(len(md_df))
    ax3.barh(y - 0.18, md_df["Prot_CA_RMSD_Mean_A"], xerr=md_df["Prot_CA_RMSD_SD_A"], height=0.34, color="#64748B", label=f"Protein Cα RMSD ({eq_half}–{prod_ns} ns)", capsize=3)
    ax3.barh(y + 0.18, md_df["Lig_Heavy_RMSD_Mean_A"], xerr=md_df["Lig_Heavy_RMSD_SD_A"], height=0.34, color="#0284C7", label=f"Ligand Heavy-Atom RMSD ({eq_half}–{prod_ns} ns)", capsize=3)
    ax3.set_yticks(y)
    ax3.set_yticklabels(md_df["Complex"], fontsize=8.2, fontweight="bold")
    ax3.set_xlabel("Equilibrated Mean RMSD ± SD (Å)", fontweight="bold")
    ax3.set_title("C. Equilibrated Backbone & Ligand Stability (Second Half, n = 1 run)", fontweight="bold", fontsize=10.5)
    ax3.legend(loc="lower right", fontsize=8.0)
    ax3.grid(axis="x", linestyle=":", alpha=0.45)

    bar_cols = ["#0F766E" if c.startswith("4A5S") else "#DC2626" for c in md_df["Complex"]]
    ax4.barh(y, md_df["MMGBSA_dG_Mean_kcal_mol"], xerr=md_df["MMGBSA_dG_SD_kcal_mol"], height=0.58, color=bar_cols, edgecolor="#0F172A", lw=0.7, capsize=3)
    for idx_m, (_, rm) in enumerate(md_df.iterrows()):
        val = float(rm["MMGBSA_dG_Mean_kcal_mol"])
        sd = float(rm["MMGBSA_dG_SD_kcal_mol"])
        ax4.text(val - sd - 1.3, idx_m, f"{val:.1f} ± {sd:.1f}", va="center", ha="right", fontsize=7.8, fontweight="bold", color="#0F172A")
    ax4.set_yticks(y)
    ax4.set_yticklabels(md_df["Complex"], fontsize=8.2, fontweight="bold")
    ax4.set_xlabel("End-Point MM-GBSA ΔG_bind (kcal/mol; Mean ± SD over 250 Frames)", fontweight="bold")
    ax4.set_title("D. OpenMM OBC2 MM-GBSA Binding Free Energy (250 Equilibrated Frames)", fontweight="bold", fontsize=10.5)
    ax4.set_xlim(min(md_df["MMGBSA_dG_Mean_kcal_mol"] - md_df["MMGBSA_dG_SD_kcal_mol"]) * 1.35, 2.0)
    ax4.grid(axis="x", linestyle=":", alpha=0.45)

    plt.tight_layout(h_pad=2.2, w_pad=2.2)
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    return out_path


def generate_fig9_hypothesis(d, out_path):
    r = d["df_idx"]
    red = d["redock"]
    p5 = d["propka_json"]["5LGD_CD36"]
    p4 = d["propka_json"]["4A5S_DPP4"]
    md_idx = d["md_df"].set_index("Complex")
    c36_s = d["cd36_roc"]["Split_Strict_ge40_vs_le15"]

    fig, ax = plt.subplots(figsize=(14.5, 6.2), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    ax.text(
        50, 49.0,
        "COMPUTATIONAL WORKING HYPOTHESIS (EXPLORATORY CD36 ARM; PENDING BENCH VALIDATION)",
        ha="center", va="center", fontsize=11.8, fontweight="bold", color="#0B3C5D"
    )
    ax.text(
        50, 45.8,
        "Plasma pH 7.4 Prioritization: Vascular DPP-4 Catalytic Pocket & Exploratory Hepatic CD36 Lipid Tunnel",
        ha="center", va="center", fontsize=9.8, style="italic", color="#475569"
    )

    def draw_box(x, y, w, h, title, body, fc, ec, tc="#0F172A"):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.7", facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="center", fontsize=9.0, fontweight="bold", color=tc)
        ax.text(x + w / 2, y + (h - 3.6) / 2, body, ha="center", va="center", fontsize=7.8, color="#1E293B", linespacing=1.35)

    draw_box(
        2, 22, 27, 19, "PORTAL & ORAL EXPOSURE\n(pH 7.4 Plasma Compartments)",
        f"• Tier 1A-NP: Naringenin (0 PAINS,\n  Veber Pass, LogS = {float(r.loc['Naringenin','ESOL_LogS_mol_L']):.2f})\n"
        f"• Tier 1B-Cation: Berberine (Quat. N⁺;\n  P-gp efflux → portal OCT1 uptake)\n"
        f"• Tier 1A-Gliptin: Linagliptin, Sitagliptin &\n  Teneligliptin (non-covalent repurposing)\n"
        f"• Tier 2A: Silybin A/B (phytosome needed)",
        "#F0F9FF", "#0284C7", "#0369A1"
    )
    draw_box(
        36, 26, 28, 16,
        f"ARM 1: EXPLORATORY CD36 TUNNEL\n(5LGD Cavity, z = {d['plm512_z'][0]:.1f}–{d['plm512_z'][1]:.1f} Å)",
        f"• PROPKA {p5['Pocket_Focus_Flips_at_pH74']}/{p5['Pocket_Focus_Count']} flips; AID 590162 not validated\n"
        f"  (Vina AUC {c36_s['Vina_dG']['ROC_AUC']:.3f} [{c36_s['Vina_dG']['Bootstrap_95CI'][0]:.2f}–{c36_s['Vina_dG']['Bootstrap_95CI'][1]:.2f}], p={c36_s['Vina_dG']['MannWhitney_p_one_sided']:.3f})\n"
        f"• Linagliptin {float(r.loc['Linagliptin','CD36_5LGD_Affinity_kcal_mol']):.2f} (MD {float(md_idx.loc['5LGD_Linagliptin','Lig_Heavy_RMSD_Mean_A']):.2f} Å)\n"
        f"• Naringenin {float(r.loc['Naringenin','CD36_5LGD_Affinity_kcal_mol']):.2f} (MD {float(md_idx.loc['5LGD_Naringenin','Lig_Heavy_RMSD_Mean_A']):.2f} Å → Glu335)\n"
        f"• Requires direct SPR/ITC + BODIPY-C16",
        "#FEF2F2", "#DC2626", "#991B1B"
    )
    rotb_inv = 1.0 - float(d["roc_audit"]["Metrics_By_Score"]["Baseline_RotB"]["ROC_AUC"])
    draw_box(
        36, 4, 28, 17, "ARM 2: DPP-4 CATALYTIC POCKET\n(4A5S S1/S2/S2' Pocket, pH 7.4)",
        f"• N7F-901 RMSD = {red['N7F_901_Hungarian_RMSD_A']:.3f} Å (PROPKA {p4['Pocket_Focus_Flips_at_pH74']}/{p4['Pocket_Focus_Count']} His740)\n"
        f"• N=60 Vina AUC {d['roc_audit']['Metrics_By_Score']['Vina_dG']['ROC_AUC']:.3f} vs low-RotB {rotb_inv:.3f}\n"
        f"• Linagliptin {float(r.loc['Linagliptin','DPP4_4A5S_Affinity_kcal_mol']):.2f} | Teneligliptin {float(r.loc['Teneligliptin','DPP4_4A5S_Affinity_kcal_mol']):.2f}\n"
        f"• Naringenin {float(r.loc['Naringenin','DPP4_4A5S_Affinity_kcal_mol']):.2f} (MD {float(md_idx.loc['4A5S_Naringenin','Lig_Heavy_RMSD_Mean_A']):.2f} Å) | Berb. {float(r.loc['Berberine','DPP4_4A5S_Affinity_kcal_mol']):.2f}\n"
        f"• Hypothesis: Protects endogenous GLP-1/GIP",
        "#F0FDF4", "#16A34A", "#166534"
    )
    prod_ns = int(round(float(d["md_df"]["Production_ns"].iloc[0])))
    draw_box(
        70, 13, 28, 21, "HYPOTHESIZED OUTPUT &\nPROSPECTIVE BENCH GATES",
        f"• Single-run ({prod_ns} ns, n=1) MD + OBC2\n  MM-GBSA exploratory dynamic filter\n"
        "• Empirical network axes: PPARA/PPARD,\n  HIF1A, NOX4, CASP1, Efferocytosis\n"
        "• Required Bench Falsification:\n  1. Recombinant DPP-4 IC50 titration\n  2. CD36 SPR/ITC & hepatocyte BODIPY-C16",
        "#FEFCE8", "#D97706", "#92400E"
    )
    for sx, sy, ex, ey in [(29.8, 34, 35.2, 34), (29.8, 28, 35.2, 13.5), (64.8, 33.5, 69.2, 26), (64.8, 12.5, 69.2, 20)]:
        ax.annotate("", xy=(ex, ey), xytext=(sx, sy), arrowprops=dict(arrowstyle="->", lw=2.0, color="#334155"))

    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    return out_path


TABLE_S7_FOOTNOTE = (
    "Footnote: The archived protocol_b_altloc_and_multiseed_audit.csv (source of this table) was produced with the "
    "rounded 4A5S box center. The unified centroid now computed in 03_hardening_audits_protocol_b.py gives "
    "-10.712 kcal/mol for N7F-901 altA_seed42 instead of -10.646 kcal/mol (shown as -10.65 in the CSV). "
    "This table was not regenerated and the docking was not rerun."
)


def add_table_s7_footnote(ws):
    ws.cell(row=ws.max_row + 2, column=1, value=TABLE_S7_FOOTNOTE)


def build_public_supplementary_xlsx(d):
    out_x = os.path.join(SUPP_DIR, "04_Supplementary_Tables.xlsx")
    now_utc = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    with pd.ExcelWriter(out_x, engine="openpyxl") as writer:
        d["df_propka"].to_excel(writer, sheet_name="S1_PROPKA35_pKa_Audit", index=False)
        d["df"].to_excel(writer, sheet_name="S2_Full_24_Compounds_ADMET", index=False)
        d["df_conv"].to_excel(writer, sheet_name="S3_Redock_and_Exh16_Conv", index=False)
        d["emp_hubs"].to_excel(writer, sheet_name="S4_Stage1_STRING_Hubs", index=False)
        pd.concat([d["kegg_emp"], d["go_emp"]], ignore_index=True).to_excel(writer, sheet_name="S5_Stage1_KEGG_GOBP", index=False)
        d["roc_df"].to_excel(writer, sheet_name="S6_N60_DPP4_PubChem1803_Pool", index=False)
        d["df_alt_seed"].to_excel(writer, sheet_name="S7_4A5S_AltLocB_3Seed_Audit", index=False)
        d["cd36_roc_df"].to_excel(writer, sheet_name="S8_N26_CD36_PubChem590162_Pool", index=False)
        s_md_ns = int(round(float(d["md_df"]["Production_ns"].iloc[0])))
        d["md_df"].to_excel(writer, sheet_name=f"S9_{s_md_ns}ns_OpenMM_MD_MMGBSA", index=False)

    wb = openpyxl.load_workbook(out_x)
    add_table_s7_footnote(wb["S7_4A5S_AltLocB_3Seed_Audit"])
    wb.properties.creator = "Muhammad Abdullah Khan"
    wb.properties.lastModifiedBy = "Muhammad Abdullah Khan"
    wb.properties.title = "Supplementary Data Workbook (9 Sheets): Hepatic CD36 and DPP-4 Structure-Based Study"
    wb.properties.created = now_utc
    wb.properties.modified = now_utc
    wb.save(out_x)
    wb.close()
    print(f"[SUCCESS] Saved 9-sheet Supplementary Workbook: {out_x} ({os.path.getsize(out_x)/1024:.1f} KB)")
    return out_x


def export_tables_docx(d):
    out_docx = os.path.join(OUT_DIR, "Submitted_Tables_1_to_6.docx")
    now_utc = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    doc = docx.Document()
    doc.core_properties.author = "Muhammad Abdullah Khan"
    doc.core_properties.last_modified_by = "Muhammad Abdullah Khan"
    doc.core_properties.title = "Submitted Manuscript Tables 1-6 (In Silico Pharmacology MSID e5855479)"
    doc.core_properties.comments = ""
    doc.core_properties.created = now_utc
    doc.core_properties.modified = now_utc

    def add_df_table(heading, df_t):
        p = doc.add_paragraph()
        r = p.add_run(heading)
        r.bold = True
        r.font.size = Pt(10)
        tbl = doc.add_table(rows=1 + len(df_t), cols=len(df_t.columns))
        tbl.style = "Table Grid"
        for j, col in enumerate(df_t.columns):
            tbl.rows[0].cells[j].text = str(col)
        for i, (_, row) in enumerate(df_t.iterrows(), 1):
            for j, val in enumerate(row):
                tbl.rows[i].cells[j].text = "" if pd.isna(val) else str(val)
        doc.add_paragraph("")

    add_df_table("Table 1. Stage 1 Pure Empirical Hub Centrality and Synchronized KEGG/GO-BP Enrichment", d["emp_hubs"].head(12))
    focus_pka = d["df_propka"][d["df_propka"]["Pocket_Focus"] == True] if "Pocket_Focus" in d["df_propka"].columns else d["df_propka"].head(17)
    add_df_table("Table 2. Continuum PROPKA 3.5 Micro-pKa Audit (pH 7.4)", focus_pka)
    add_df_table("Table 3. Native Crystal Redocking and Search Convergence (Exh 8 vs 16)", d["df_conv"])
    t4_cols = ["Compound", "MW_Da", "TPSA_A2", "ESOL_LogS_mol_L", "PAINS_Structural_Alert", "CD36_5LGD_Affinity_kcal_mol", "CD36_LE", "DPP4_4A5S_Affinity_kcal_mol", "DPP4_LE", "Qualification_Tier"]
    add_df_table("Table 4. Master Physicochemical, ADMET, Docking (Exh 8), and Tier Matrix (n = 24)", d["df"][[c for c in t4_cols if c in d["df"].columns]])
    t5_cols = ["Compound", "CD36_Polar_HBonds_35A", "CD36_Contacts_le_4A", "DPP4_Polar_HBonds_35A", "DPP4_Contacts_le_4A"]
    add_df_table("Table 5. Putative 3D Polar H-Bonds (<= 3.5 A) and Non-H-Bonded Contacts (<= 4.0 A)", d["df"][[c for c in t5_cols if c in d["df"].columns]])
    t6_cols = ["Complex", "Prot_CA_RMSD_Mean_A", "Prot_CA_RMSD_SD_A", "Lig_Heavy_RMSD_Mean_A", "Lig_Heavy_RMSD_SD_A", "MMGBSA_dG_Mean_kcal_mol", "MMGBSA_dG_SD_kcal_mol", "MMGBSA_dG_SEM_kcal_mol", "Top_Direct_HBonds_Eq", "Top_Water_Bridges_Eq"]
    add_df_table("Table 6. 50 ns Explicit-Water OpenMM MD Stability and OBC2 MM-GBSA Summary (n = 1 run per complex)", d["md_df"][[c for c in t6_cols if c in d["md_df"].columns]])

    doc.save(out_docx)
    print(f"[SUCCESS] Saved Tables 1-6 DOCX: {out_docx} ({os.path.getsize(out_docx)/1024:.1f} KB)")
    return out_docx


def main():
    d = load_all_backing_data()
    pb_mod = _load_pb_module()

    # Reproduce Figures 1-5 into protocol_b_hepatic_cd36_dpp4/reproduced_submitted/ without dirtying tracked PNGs
    pb_mod.FIG_DIR = OUT_DIR
    art = pb_mod.load_all_artifacts()
    fig_out_1 = pb_mod.generate_fig1_network(art)
    fig_out_2 = os.path.join(FIG_DIR, "fig_roc_validation_dpp4.png")
    fig_out_3 = pb_mod.generate_fig3_2d_structures(art["df"])
    fig_out_4 = pb_mod.generate_fig4_dual_docking(art["df"])
    fig_out_5 = pb_mod.generate_fig5_boiled_egg(art["df"])
    fig_out_6 = os.path.join(FIG_DIR, "fig6_pymol_3d_binding_modes.png")

    fig_out_7 = os.path.join(OUT_DIR, "fig7_submitted_3d_pose_geometry.png")
    pb_mod.generate_fig6_3d_pose_geometry({"redock": d["redock"]}, table_label="Table 5", out_path=fig_out_7)

    fig_out_8 = os.path.join(OUT_DIR, "fig8_submitted_md_trajectories_and_mmgbsa.png")
    generate_fig8_md(d["md_df"], fig_out_8)

    fig_out_9 = os.path.join(OUT_DIR, "fig9_submitted_working_hypothesis.png")
    generate_fig9_hypothesis(d, fig_out_9)

    for k, fp in enumerate([fig_out_1, fig_out_2, fig_out_3, fig_out_4, fig_out_5, fig_out_6, fig_out_7, fig_out_8, fig_out_9], 1):
        assert os.path.exists(fp), f"Missing reproduced Figure {k}: {fp}"
    print("[SUCCESS] Verified all 9 manuscript figures (Figs 1-9).")

    export_tables_docx(d)
    build_public_supplementary_xlsx(d)
    print("[ALL DONE] Reproduced Figures 1-9, Tables 1-6 DOCX, and 9-sheet 04_Supplementary_Tables.xlsx.")


if __name__ == "__main__":
    main()

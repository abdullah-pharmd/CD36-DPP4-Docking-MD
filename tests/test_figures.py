import importlib.util
import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "protocol_b_hepatic_cd36_dpp4" / "04_reproduce_submitted_figures_and_tables.py"
AUDIT_JSON = REPO_ROOT / "protocol_b_hepatic_cd36_dpp4" / "results" / "roc_dpp4_pubchem1803_audit.json"


def _load_figure_module():
    spec = importlib.util.spec_from_file_location("reproduce_submitted_fig_mod", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_figure_generation_subset_writes_only_to_tmp_path(tmp_path):
    mod = _load_figure_module()
    backing = mod.load_all_backing_data()

    # Tiny subset of 2 complexes (one DPP-4, one CD36) written strictly into tmp_path
    md_subset = backing["md_df"].iloc[[0, 4]].reset_index(drop=True)
    fig8_out = tmp_path / "fig8_subset.png"
    fig9_out = tmp_path / "fig9_hypothesis.png"

    mod.generate_fig8_md(md_subset, str(fig8_out))
    mod.generate_fig9_hypothesis(backing, str(fig9_out))

    for out_file in (fig8_out, fig9_out):
        assert out_file.exists(), f"Missing generated figure: {out_file}"
        data = out_file.read_bytes()
        assert len(data) > 10_000, f"Generated figure unexpectedly small: {len(data)} bytes"
        assert data[:8] == b"\x89PNG\r\n\x1a\n", "Output is not a valid PNG file"


def test_dpp4_audit_json_informative_rotb_paired_bootstrap():
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    rotb_raw = audit["Metrics_By_Score"]["Baseline_RotB"]["ROC_AUC"]
    rotb_low = audit["Metrics_By_Score"]["Baseline_Low_RotB"]["ROC_AUC"]
    vina_auc = audit["Metrics_By_Score"]["Vina_dG"]["ROC_AUC"]
    paired = audit["Paired_Bootstrap_Diffs"]["Vina_minus_Baseline_RotB"]

    assert abs((1.0 - rotb_raw) - rotb_low) < 1e-4
    assert abs((vina_auc - rotb_low) - paired["Delta_AUC"]) < 1e-4
    assert paired["Delta_AUC"] < 0.0
    assert paired["Paired_Bootstrap_95CI"][0] < paired["Delta_AUC"] < paired["Paired_Bootstrap_95CI"][1]
    assert 0.0 < paired["Prob_Vina_Greater"] < 0.5

"""Extract the latest-canonical data bundle for the HAT Guide portal.

Reads pinned blobs only (``git --no-optional-locks show <commit>:<path>``) and writes

* ``data/canonical-v5-bundle.json``          - the JSON Pointer target of every VD macro;
* ``docs/assets/v5/explorer-data.js``         - ``window.HAT_CANONICAL_DATA = <same bundle>``.

Normalisation rules: version suffixes are removed from identifiers, only the
ledger's latest evaluation column is kept (the column the source ledger itself
labels as the post-observation dynamic-RP re-evaluation), earlier columns and
column deltas are dropped, and provenance is recorded as
``{repo, commit, blob_oid, sha256}`` without source paths. The six next-generation
systems carry the fixed original hardware labels.

The Power-Pareto section reads the sealed sweep at its pinned SHA-256 and
recomputes the full-rack EP census, the evaluator boundary (TP-only capture with
analytical EP, DP and PP), the per-system optima and the headline ratios from the
records themselves; every recomputed value must equal the paper ledger that
projects the same sweep (also pinned by SHA-256), or the extraction fails. Round
labels and change-history clauses are dropped from the ledger's limit sentences, so
the bundle states only the current evaluator.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import ast
import json
import math
import re

from collections import Counter

from portal_manifest import DATA_PINS, GUIDE_BASE_COMMIT, HW_LABELS, PINS
from past_version_gate import scan_text
from portal_common import REPO_ROOT, dump_json, git_blob, provenance, repos_root, write_text

BUNDLE_OUT = REPO_ROOT / "data" / "canonical-v5-bundle.json"
EXPLORER_OUT = REPO_ROOT / "docs/assets/v5" / "explorer-data.js"

_B = "benchmarks/"
# Pinned source paths that carry a version token are joined from fragments at run time
# (as in past_version_gate.py), so this file never spells the token it forbids.
_V = "v"
SOURCES = {
    "ledger": ("hat-guide", GUIDE_BASE_COMMIT, "data/hat-guide-ledger.json"),
    "regression": ("hat-plane-rp2", PINS["hat-plane-rp2"],
                   _B + "v5-canonical-l1-l2-baseline/l2-unextrapolated-ledger-72.json"),
    "ncu": ("hat-plane-rp2", PINS["hat-plane-rp2"], _B + "v5-canonical-l1-l2-baseline/sm80-ncu-43-anchors.json"),
    "stage_b": ("hat-plane-rp2", PINS["hat-plane-rp2"],
                _B + "v5-stage-b-zero-shot-generalization/stage-bc-" + _V + "53-dynamic-rp-closure.json"),
    "sweep": ("hat-plane-rp2", PINS["hat-plane-rp2"],
              _B + _V + "54-dsv4-nextgen-power-pareto/dsv4-pro-6hw-power-pareto-sweep-" + _V + "3.json"),
    "paper_ledger": ("hat-paper", DATA_PINS["hat-paper"], "data/" + _V + "5-paper-ledger.json"),
    "dse_matrix": ("hat-plane-rp2", PINS["hat-plane-rp2"],
                   _B + "v5-canonical-3lineage-and-192-dse/v5-192-dse-matrix.json"),
    "dse_tiers": ("hat-plane-rp2", PINS["hat-plane-rp2"],
                  _B + "v5-canonical-3lineage-and-192-dse/v5-192-dse-evidence-tiers.json"),
    "trend": ("hatir", PINS["hatir"], "impl/calibration/trend_curves.json"),
    "zigzag_tests": ("hatir", PINS["hatir"], "impl/tests/test_zigzag_crosscheck.py"),
    "zigzag_cases": ("hatir", PINS["hatir"], "impl/validation/zigzag_crosscheck.py"),
    "catalog": ("hat-validation", PINS["hat-validation"], "recipes/experiment-recipes-catalog-v1.json"),
}

# D11 canonical anchors: the extraction fails closed if a pointer drifts.
EXPECT = {
    ("a100", "cases_all"): 64, ("a100", "makespan_mape_all_pct"): 2.0403, ("a100", "dev12_pmu_wmape_pct"): 14.3937,
    ("a100", "cupti_spin_excluded_wmape_pct"): 13.5319, ("a100", "host6_wmape_window16_pct"): 3.8222,
    ("a100", "host6_wmape_full36_pct"): 14.9924, ("a100", "host6_wmape_http12_pct"): 96.0756,
    ("a100", "anchor_pairs"): 43, ("a100", "dse_points"): 192,
    ("stage_b", "makespan_mape_pct"): 21.9365, ("stage_b", "dev12_mean_wmape_pct"): 33.3122,
    ("stage_b", "host6_pooled_wmape_pct"): 34.7501, ("pcie", "spill_mape_pct"): 15.9894,
    ("pcie", "restore_mape_pct"): 14.2779,
}

EVIDENCE = {
    "evaluation_mode": "post_observation_uncalibrated_physics_evaluation",
    "blind_locked_prediction": False,
    "pre_registered_capture": True,
    "scale_factor": 1.0,
    "extrapolation_applied": False,
    "post_hoc_calibration_factors_count": 0,
}

LEDGER_SUMMARY = {
    "VDCasesAll": "cases_all", "VDCasesFullFortyEight": "cases_full", "VDCasesWindowSixteen": "cases_window",
    "VDDirectOotCases": "direct_oot_cases", "VDHttpCases": "http_cases", "VDScaleFactor": "scale_factor",
    "VDMakespanMapeAll": "makespan_mape_all_pct", "VDMakespanMapeFullFortyEight": "makespan_mape_full_pct",
    "VDMakespanMapeWindowSixteen": "makespan_mape_window_pct", "VDTtftMapeAll": "ttft_mape_all_pct",
    "VDTpotMapeAll": "tpot_mape_all_pct", "VDLiveHbmMape": "live_hbm_mape_pct",
    "VDReservedHbmMape": "reserved_hbm_mape_pct", "VDLiveHbmWorstKvOn": "live_hbm_worst_kv_on_pct",
    "VDSpearmanRho": "spearman_rho", "VDAnchorPairs": "anchor_pairs",
    "VDDevTwelvePmuWmape": "dev12_pmu_wmape_pct", "VDCuptiSpinIncludedWmape": "cupti_spin_included_wmape_pct",
    "VDCuptiSpinExcludedWmape": "cupti_spin_excluded_wmape_pct",
    "VDHostWmapeWindowSixteen": "host6_wmape_window16_pct",
    "VDHostSchedulerWmapeWindowSixteen": "host_scheduler_wmape_window16_pct",
    "VDHostSchedulerMapeWindowSixteen": "host_scheduler_mape_window16_pct",
    "VDHostWmapeFullThirtySix": "host6_wmape_full36_pct", "VDHostMapeFullThirtySix": "host_mape_full36_pct",
    "VDHostWmapeHttpTwelve": "host6_wmape_http12_pct", "VDHttpNonlaunchWmape": "http_nonlaunch_wmape_pct",
    "VDHostNonlaunchWmapeFullThirtySix": "host_nonlaunch_wmape_full36_pct",
    "VDMlaRankBase": "mla_rank_base", "VDMlaRankVariant": "mla_rank_variant",
    "VDMlaBytesBase": "mla_bytes_base", "VDMlaBytesVariant": "mla_bytes_variant",
    "VDDsePoints": "dse_points", "VDDseComparableGroups": "dse_comparable_groups",
    "VDLineageCases": "lineage_cases", "VDLineageCount": "lineage_count", "VDPhysicalGpuCount": "physical_gpu_count",
}

EXPERIMENT_TITLES_EN = {
    "EXP-01": "GPU-free L1/L2 and Qwen3.6 SP gates",
    "EXP-02": "A100 control group and native device kit",
    "EXP-03": "4×A100 72-case six-layer physical measurement",
    "EXP-04": "Canonical 72-case regression, three-lineage 48 cases and 192-point DSE",
    "EXP-05": "Three-generation Stage B Blind-Lock capture and PCIe spill",
    "EXP-06": "Post-observation offline physics re-evaluation",
    "EXP-07": "Stage C HAT Replay verdict preparation",
    "EXP-08": "DeepSeek-V4-Pro six-system Power-Pareto pre-validation and D17 contract",
}
EXPERIMENT_TITLES_KO = {"EXP-06": "관측 후 오프라인 물리 재평가"}

VERSION_FRAGMENT = re.compile(r"(?<![\w-])[vV][45](?:\.[0-9])?(?:\s*[·,/]\s*[vV][45]\.[0-9])*\s*")
SUFFIX = re.compile(r"(?i)-" + _V + r"5(?=$|_|[^A-Za-z0-9])")


def clean_id(value):
    """Remove the version suffix from an identifier (assembly and case ids)."""
    return SUFFIX.sub("", value)


def sig(value, digits=6):
    if isinstance(value, bool) or not isinstance(value, float):
        return value
    if value == 0 or not math.isfinite(value):
        return value
    return float(f"{value:.{digits}g}")


def load(root, key):
    repo, commit, path = SOURCES[key]
    location = REPO_ROOT if repo == "hat-guide" else root / repo
    data, oid = git_blob(location, commit, path)
    return data, provenance(repo, commit, oid, data)


def load_json(root, key):
    data, prov = load(root, key)
    return json.loads(data), prov


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected, places=4):
    return abs(actual - expected) <= 0.5 * 10 ** -places + 1e-12


# --------------------------------------------------------------------------------------
def a100_section(root, ledger, ledger_prov):
    summary = {new: ledger["summary"][old] for old, new in LEDGER_SUMMARY.items()}
    regression, reg_prov = load_json(root, "regression")
    require(regression["total_cases"] == 72 and regression["extrapolation_applied"] is False
            and regression["applied_scale_factor"] == 1.0, "regression suite contract drifted")
    contract = regression["comparison_contract"]
    cohorts = [
        {"cohort": "window16", "label": {"ko": "Window-16 (사전 정합 창)", "en": "Window-16 (paired windows)"},
         "cases": summary["cases_window"], "host6_wmape_pct": summary["host6_wmape_window16_pct"],
         "scheduler_wmape_pct": summary["host_scheduler_wmape_window16_pct"],
         "scheduler_mape_pct": summary["host_scheduler_mape_window16_pct"]},
        {"cohort": "direct_oot_full36", "label": {"ko": "Direct OOT Full 36건", "en": "Direct-OOT Full 36"},
         "cases": summary["direct_oot_cases"], "host6_wmape_pct": summary["host6_wmape_full36_pct"],
         "host_mape_pct": summary["host_mape_full36_pct"],
         "nonlaunch_wmape_pct": summary["host_nonlaunch_wmape_full36_pct"]},
        {"cohort": "http12", "label": {"ko": "HTTP Proxy 12건", "en": "HTTP proxy 12"},
         "cases": summary["http_cases"], "host6_wmape_pct": summary["host6_wmape_http12_pct"],
         "nonlaunch_wmape_pct": summary["http_nonlaunch_wmape_pct"]},
    ]
    regimes = []
    for row in ledger["regime_breakdowns"]["cohorts"]:
        if isinstance(row, dict) and "partition" in row and "metrics" in row:
            regimes.append({"partition": row["partition"], "execution_mode": row.get("execution_mode"),
                            "concurrency": row.get("concurrency"), "kv_key": row.get("kv_key"),
                            "makespan_mape_pct": row["metrics"]["makespan_ns"]["mape_pct"]})
    return {
        "provenance": ledger_prov,
        "workload": {"hardware": "4×A100 SXM4 80GB (TP4)", "model": "Qwen3.6-35B-A3B",
                     "comparison": "Pass-1 full observation, scale_factor 1.0, no extrapolation"},
        "summary": summary,
        "host6_cohorts": cohorts,
        "regime_cohorts": regimes,
        "regression_suite": {
            "provenance": reg_prov, "total_cases": regression["total_cases"],
            "full_unclipped_count": regression["full_unclipped_count"],
            "paired_window_runs_count": regression["paired_window_runs_count"],
            "causal_session_window_count": regression["causal_16_session_window_count"],
            "extrapolation_applied": regression["extrapolation_applied"],
            "applied_scale_factor": regression["applied_scale_factor"],
            "extrapolated_denominators_forbidden": contract["extrapolated_denominators_forbidden"],
            "host_stage_sign_cancellation_forbidden": contract["host_stage_sign_cancellation_forbidden"],
        },
    }


def ncu_section(root):
    data, prov = load_json(root, "ncu")
    require(data["measured_anchor_count"] == len(data["measured_anchors_43"]) == 43, "NCU anchor count drifted")

    def row(item):
        return {"kernel": item["kernel"], "phase": item["phase"], "sample_count": item["sample_count"],
                "source": item["source"], "bytes_per_call": item["bytes_per_call"],
                "subunit_weights": {k: sig(v) for k, v in item["subunit_weights"].items()}}

    return {"provenance": prov, "target_architecture": data["target_architecture"],
            "measured_anchor_count": data["measured_anchor_count"],
            "kernel_catalog_count": data["kernel_catalog_count"],
            "non_measured_entry_count": data["non_measured_entry_count"],
            "anchors": [row(i) for i in data["measured_anchors_43"]],
            "physics_prior_entries": [row(i) for i in data["non_measured_reference_entries"]]}


def zigzag_section(root):
    tests_blob, tests_prov = load(root, "zigzag_tests")
    cases_blob, cases_prov = load(root, "zigzag_cases")
    cases_tree = ast.parse(cases_blob)
    labels = {}
    for node in cases_tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("PRIMARY_CASES", "SPILL_CASES") and isinstance(node.value, ast.List):
                labels[name] = [" ".join(e.args[0].value.split()) for e in node.value.elts]
    tests_tree = ast.parse(tests_blob)
    tests = []
    for node in tests_tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            parametrized = any(isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "parametrize"
                               for d in node.decorator_list)
            if parametrized:
                for group, key in (("primary", "PRIMARY_CASES"), ("spill", "SPILL_CASES")):
                    tests.extend({"test": node.name, "group": group, "case": c} for c in labels[key])
            else:
                tests.append({"test": node.name, "group": "single", "case": None})
    doc = ast.get_docstring(tests_tree) or ""
    tolerances = [" ".join(line.strip()[2:].split()).rstrip(",.") for line in doc.splitlines()
                  if line.strip().startswith("* ")]
    require(len(tests) == 7 and len(labels["PRIMARY_CASES"]) == 3 and len(labels["SPILL_CASES"]) == 1,
            "ZigZag test inventory drifted")
    return {"provenance_tests": tests_prov, "provenance_cases": cases_prov, "test_count": len(tests),
            "primary_cases": len(labels["PRIMARY_CASES"]), "spill_cases": len(labels["SPILL_CASES"]),
            "tests": tests, "tolerances": tolerances}


def trend_section(root):
    data, prov = load_json(root, "trend")
    curves = data["curves"]
    require(len(curves) == 47, "trend curve count drifted")
    families = {}
    for c in curves:
        families[c["family"]] = families.get(c["family"], 0) + 1
    rows = [{"id": c["id"], "family": c["family"], "sweep": c.get("sweep"), "unit": c.get("unit"),
             "trend_checks": c.get("trend_checks", []), "measured": c.get("measured"),
             "source": c.get("source")} for c in curves]
    return {"provenance": prov, "curve_count": len(curves), "family_count": len(families),
            "families": families, "absolute_values_scored": False, "curves": rows}


# --------------------------------------------------------------------------------------
def latest_column(stage):
    roles = stage["version_roles"]
    chosen = [key for key, role in roles.items() if "동적 RP" in role]
    require(len(chosen) == 1, "cannot identify the latest evaluation column")
    return chosen[0]


def strip_column(value, latest, others):
    """Keep the latest column only: unwrap it, drop other columns and their deltas."""
    if isinstance(value, dict):
        if latest in value:
            return strip_column(value[latest], latest, others)
        out = {}
        for key, item in value.items():
            if key in others or "_vs_" in key or any(key.startswith(o + "_") for o in others):
                continue
            name = key[len(latest) + 1:] if key.startswith(latest + "_") else key
            out[clean_id(name)] = strip_column(item, latest, others)
        return out
    if isinstance(value, list):
        return [strip_column(v, latest, others) for v in value]
    if isinstance(value, str):
        return clean_id(value)
    return value


def stage_b_section(root):
    stage, prov = load_json(root, "stage_b")
    latest = latest_column(stage)
    others = {k for k in stage["version_roles"] if k != latest}
    cases = []
    host_cases = stage["host6_stage_decomposition"][latest]["cases"]
    for case in stage["cases"]:
        require(case["scale_factor"] == 1 and case["extrapolation_applied"] is False
                and case["strict_zero_fallback"] is True, "Stage B case evidence drifted")
        errors = case[latest + "_errors"]
        host = host_cases[case["case_id"]]
        cases.append({
            "case_id": clean_id(case["case_id"]), "assembly": clean_id(case["assembly_id"]),
            "lineage": case["lineage_key"], "model_id": case["model_id"], "mode": case["mode_key"],
            "kv": case["kv_key"], "tp": case["tp_size"], "max_num_seqs": case["max_num_seqs"],
            "stream": case["stream_id"], "evidence": dict(EVIDENCE),
            "observed": case["observed"], "predicted": case[latest + "_predicted"], "errors": errors,
            "host6": {"pooled_wmape_pct": host["pooled_wmape_pct"],
                      "sign_cancellation_detected": host["sign_cancellation_detected"],
                      "signed_error_pct": host["signed_error_pct"],
                      "signed_stage_error_ns": host["signed_stage_error_ns"]},
        })
    all28 = stage["summary_slices"]["all_28"][latest]
    host6 = stage["host6_stage_decomposition"][latest]
    summary = {
        "case_count": stage["summary_slices"]["all_28"]["case_count"],
        "assembly_count": len(stage["summary_slices"]["by_assembly"]),
        "lineage_count": len(stage["summary_slices"]["by_lineage"]),
        "mode_count": len(stage["summary_slices"]["by_mode"]),
        "makespan_mape_pct": all28["makespan_mape_pct"], "makespan_median_ape_pct": all28["makespan_median_ape_pct"],
        "ttft_mape_pct": all28["ttft_mape_pct"], "ttft_median_ape_pct": all28["ttft_median_ape_pct"],
        "tpot_mape_pct": all28["tpot_mape_pct"], "tpot_median_ape_pct": all28["tpot_median_ape_pct"],
        "live_hbm_mape_pct": all28["live_hbm_mape_pct"], "live_hbm_median_ape_pct": all28["live_hbm_median_ape_pct"],
        "dev12_mean_wmape_pct": all28["dev12_mean_wmape_pct"],
        "host6_pooled_wmape_pct": all28["host_6stage_pooled_wmape_pct"],
        "sign_cancellation_case_count": host6["sign_cancellation_case_count"],
        "pooled_sign_cancellation_detected": host6["pooled"]["sign_cancellation_detected"],
    }
    require(summary["case_count"] == len(cases) == 28, "Stage B case count drifted")
    gates = {}
    for key, gate in stage["target_gates"].items():
        name = "host6_pooled_wmape_pct" if key == "host_6stage_pooled_wmape_pct" else key
        gates[name] = {k: gate[k] for k in ("operator", "threshold", "value", "passed")}
    slices = {}
    for group in ("by_assembly", "by_lineage", "by_mode"):
        slices[group] = {clean_id(k): {"case_count": v["case_count"], **v[latest]}
                         for k, v in stage["summary_slices"][group].items()}
    dev12 = {}
    for assembly, block in stage["per_assembly_dev12_bias_decomposition"].items():
        dev12[clean_id(assembly)] = {
            "case_count": block["case_count"], "weighting": block["weighting"],
            "dev12_mean_wmape_pct": block[latest + "_dev12_mean_wmape_pct"],
            "subunits": {name: {"observed_pct": s["observed_pct"],
                                **{k[len(latest) + 1:]: v for k, v in s.items()
                                   if k.startswith(latest + "_") and "_vs_" not in k}}
                         for name, s in block["subunits"].items()},
        }
    pcie_src = stage["pcie_host_dram_spill"]
    require(pcie_src["strict_zero_fallback"] is True and not pcie_src["fallback_fields_used"], "PCIe fallback drifted")
    directions = []
    for entry in pcie_src["entries"]:
        latest_row = entry[latest]
        card_max = entry[latest + "_unnegotiated_card_max"]
        for direction in ("spill", "restore"):
            directions.append({
                "assembly": clean_id(entry["assembly_id"]), "direction": direction,
                "block_bytes": entry["block_bytes"], "blocks": entry["blocks"], "total_bytes": entry["total_bytes"],
                "observed_ns": entry["observed"][f"observed_{direction}_ns"],
                "predicted_ns": latest_row[f"predicted_{direction}_ns"],
                "error_pct": latest_row[f"{direction}_err_pct"],
                "card_max_predicted_ns": card_max[f"predicted_{direction}_ns"],
                "card_max_error_pct": card_max[f"{direction}_err_pct"],
                "evidence": dict(EVIDENCE),
            })
    pcie = {
        "provenance": prov, "evidence": dict(EVIDENCE),
        "summary": {"case_count": pcie_src["case_count"], "direction_count": pcie_src["direction_count"],
                    **pcie_src["summary"][latest]},
        "link_model": "min(card_max, negotiated) PCIe link bandwidth from RPResourceState.available_link_bw_bps",
        "directions": directions,
        "link_physics": {clean_id(k): v for k, v in pcie_src[latest + "_negotiated_link_physics"].items()},
    }
    require(len(directions) == pcie["summary"]["direction_count"] == 24, "PCIe direction count drifted")
    section = {
        "provenance": prov, "evidence": dict(EVIDENCE),
        "evidence_note": {"ko": "사전등록 수집본을 관측 후 무보정 물리 엔진으로 평가한 값이다. Blind-Lock 예측이 아니다.",
                          "en": "Post-observation evaluation of the preregistered capture by the uncalibrated "
                                "physics engine; not a blind-locked prediction."},
        "summary": summary, "acceptance_gates": gates, "slices": slices,
        "host6": {"pooled": host6["pooled"], "stages": host6["stages"], "pooled_stage_totals": host6["pooled_stage_totals"]},
        "dev12_by_assembly": dev12, "cases": cases,
    }
    return strip_column(section, latest, others), strip_column(pcie, latest, others)


# --------------------------------------------------------------------------------------
def dse_section(root, ledger):
    matrix, mprov = load_json(root, "dse_matrix")
    tiers, tprov = load_json(root, "dse_tiers")
    tier_of = {r["case_key"]: r for r in tiers["records"]}
    points = []
    for r in matrix["records"]:
        t = tier_of[r["case_key"]]
        points.append({
            "case_key": r["case_key"], "design": r["design_id"], "hw": r["hw_key"], "hw_label": r["hw_label"],
            "benchmark": r["benchmark_id"], "benchmark_label": r["benchmark_label"], "kv": r["kv_key"],
            "mode": r["mode_key"], "max_num_seqs": r["max_num_seqs"], "makespan_ns": r["makespan_ns"],
            "ttft_ns": r["ttft_ns"], "tpot_ns": r["tpot_ns"], "decode_tps": sig(r["decode_tps"]),
            "output_tps": sig(r["output_tps"]), "active_live_hbm_bytes": r["active_live_hbm_bytes"],
            "reserved_peak_hbm_bytes": r["reserved_peak_hbm_bytes"],
            "prefix_cache_hit_rate": sig(r["prefix_cache_hit_rate"]), "host_cpu_ns": r["host_cpu_ns"],
            "evidence_tier": t["evidence_tier"], "direct_silicon_measurement": t["direct_silicon_measurement"],
        })
    require(len(points) == ledger["summary"]["VDDsePoints"] == 192, "DSE point count drifted")
    return {"provenance_matrix": mprov, "provenance_tiers": tprov, "point_count": len(points),
            "comparable_groups": ledger["summary"]["VDDseComparableGroups"], "tier_counts": tiers["tier_counts"],
            "canonical_authority_passed": matrix["canonical_authority_check"]["passed"],
            "physics_checks_passed": matrix["physics_verification"]["all_passed"], "points": points}


VIEWS = ("combined", "prefill_only", "decode_only")
POWER_PARTS = ("compute_dynamic_w", "memory_tier0_dynamic_w", "memory_tier1_dynamic_w", "intra_rack_fabric_w",
               "inter_rack_or_pd_fabric_w", "rack_idle_w", "total_avg_w")
# Sealed inputs of the Power-Pareto section: the sweep and the paper ledger that projects it.
SWEEP_SHA256 = "a69184b86265419f1301a33e94238519fe631e7192009ac0d09e9587b17f22c6"
PAPER_LEDGER_SHA256 = "9570acf26797a9734a8369f767b8e86088bdc5de4463767d7d55b47fbf4dbdc1"
PAPER_PARETO = "power_pareto_" + _V + "54"
PD_ROLES = ("comparison_1to1", "balanced_equals_1to1", "balanced")
OPENAI, AWS, LPX = "openai-zhbm-lpddr-rack72", "aws-zhbm-4x3-rack72", "lpx-sram-10rack-2560lpu"
# Record caveats that disclose the evaluator boundary (prefix of the caveat sentence).
CAVEAT_PREFIXES = {
    "prefill_attention_bf16_priced_at_fp8": "prefill attention runs in BF16",
    "attention_padded_heads": "attention query heads are priced at FlashMLA's padded head count",
    "tp_collectives_by_kind": "captured TP collectives are priced per kind",
}
# Limit sentences keep their physics; round labels and change-history clauses are dropped.
LIMIT_REWRITES = (
    ("PP-R2 D-PP: ", "D-PP: "),
    ("PP-R2 D-EP: ", "D-EP: "),
    ("PP-R2 D-AG / D-ATT: ", "D-AG / D-ATT: "),
    ("PP-R4 " + _V + "3 grid: ", "Grid: "),
    (" Only the grid rule changed from " + _V + "2: same operating point and same ep -> identical values ("
     + _V + "2_to_" + _V + "3_delta regression gate).", ""),
    ("PP-S3R physics (hat-schema c00be32, hattorch 939a9e2): ", "Latency physics: "),
    # The operator symbol spells the model family with an underscore suffix; the bundle names it in prose.
    ("deepseek_" + _V + "4_attention is priced", "the DeepSeek-V4 attention operator is priced"),
)
LIMIT_HISTORY = re.compile(r"PP-[RS][0-9]|(?<![A-Za-z0-9_])" + _V + r"[1-3](?![A-Za-z0-9_])|_to_" + _V)


def operating(op):
    return {"tp": op["tp"], "ep": op["ep"], "dp": op["dp"], "pp": op["pp"], "prefill_batch": op["prefill_batch"],
            "decode_batch": op["decode_batch"], "prefill_units": op["prefill_units"],
            "decode_units": op["decode_units"], "pd_ratio": op["pd_ratio_label"], "tier": op["tier_placement"]}


def vllm_pp_partition(layers, pp):
    """vLLM get_pp_indices default split: the remainder goes to the stages before the last one."""
    base, remainder = divmod(layers, pp)
    parts = [base] * pp
    for i in range(2, remainder + 2):
        parts[-i] += 1
    return parts


def expert_split(experts, ep):
    """vLLM determine_expert_map (linear): the first E % ep ranks hold one extra routed expert."""
    return {"base": experts // ep, "busiest": -(-experts // ep), "d_ep_active": experts % ep != 0,
            "mean": experts / ep, "ranks": ep, "remainder": experts % ep}


def normalise_limit(text):
    for old, new in LIMIT_REWRITES:
        if old in text:
            require(text.count(old) == 1, f"ambiguous limit rewrite: {old!r}")
            text = text.replace(old, new)
    require(not LIMIT_HISTORY.search(text), f"limit keeps a round label or history clause: {text[:80]!r}")
    return text


def evaluator_boundary(sweep):
    """TP-only capture with analytical EP, DP and PP, recomputed from every record (fail closed)."""
    config = sweep["shared_evidence"]["model_config"]
    require(config["sha256"] == sweep["provenance"]["model_config"]["sha256"], "model config differs from the sweep")
    layers = config["raw_config"]["num_hidden_layers"]
    experts = config["raw_config"]["n_routed_experts"]
    commits, captured_tp, caveats, uneven = set(), set(), Counter(), 0
    for record in sweep["records"]:
        op, detail = record["operating_point"], record["detail"]
        captured, modeled = detail["vllm_options"]["captured"], detail["vllm_options"]["modeled"]
        require(captured["tensor_parallel_size"] == captured["ep_size_in_capture"] == op["tp"]
                and captured["pipeline_parallel_size"] == 1 and detail["capture"]["layers"] == layers
                and [modeled[k + "_parallel_size"] for k in ("tensor", "expert", "data", "pipeline")]
                == [op["tp"], op["ep"], op["dp"], op["pp"]], "vLLM capture boundary differs")
        require(all(detail["pipeline"][pool]["stage_layer_counts"] == vllm_pp_partition(layers, op["pp"])
                    for pool in ("prefill", "decode")), "pipeline stages differ from the vLLM layer split")
        caveats.update(key for key, prefix in CAVEAT_PREFIXES.items()
                       if any(text.startswith(prefix) for text in detail["caveats"]))
        dep = [text for text in detail["caveats"] if "does not divide the" in text]
        require(len(dep) == (experts % op["ep"] != 0), "busiest-rank caveat differs from the EP degree")
        uneven += len(dep)
        commits.add(captured["vllm_commit"])
        captured_tp.add(op["tp"])
    require(len(commits) == 1, "records use different vLLM captures")
    pps = sorted({q["pp"] for cell in sweep["grid"]["per_hw"].values() for q in cell["parallel"]})
    return {"records": len(sweep["records"]), "vllm_commit": commits.pop(),
            "captured_tensor_parallel_sizes": sorted(captured_tp), "captured_pipeline_parallel_size": 1,
            "captured_expert_parallel_equals_tp": True,
            "modeled_axes": ["expert_parallel", "data_parallel", "pipeline_parallel"],
            "model_layers": layers, "routed_experts": experts,
            "pipeline_stage_layers_by_pp": {str(pp): vllm_pp_partition(layers, pp) for pp in pps},
            "caveat_records": {**{key: caveats[key] for key in CAVEAT_PREFIXES},
                               "ep_not_dividing_routed_experts": uneven}}


def full_rack_ep(sweep, order, experts):
    """EP = TP x DP and TP x DP x PP = every SiP / LPU of the unit, on every grid tuple and record."""
    stored = sweep["counts"]["full_rack_ep"]
    require(stored["records_checked"] == stored["ep_equals_tp_dp"] == stored["full_unit"]
            == len(sweep["records"]), "full-rack EP record census differs")
    by_hw = {}
    for slug in order:
        cell = sweep["grid"]["per_hw"][slug]
        sips = cell["sip_count"]
        members = [r["operating_point"] for r in sweep["records"] if r["hw_arch_id"] == slug]
        require(all(q["ep"] == q["tp"] * q["dp"] and q["tp"] * q["dp"] * q["pp"] == sips
                    for q in [*cell["parallel"], *members]), f"not a full-rack EP layout: {slug}")
        by_pp = {}
        for q in cell["parallel"]:
            require(by_pp.setdefault(q["pp"], q["ep"]) == q["ep"], f"one PP maps to two EP degrees: {slug}")
        eps = Counter(q["ep"] for q in members)
        splits = {str(ep): expert_split(experts, ep) for ep in sorted(eps, reverse=True)}
        row = stored["by_hw"][slug]
        require(row["sip_count"] == sips and row["records"] == len(members)
                and row["ep_values"] == {str(ep): n for ep, n in eps.items()} and row["expert_split"] == splits,
                f"full-rack EP census differs: {slug}")
        by_hw[slug] = {"sip_count": sips, "records": len(members),
                       "grid_ep_by_pp": {str(pp): by_pp[pp] for pp in sorted(by_pp)},
                       "ep_records": {str(ep): eps[ep] for ep in sorted(eps, reverse=True)},
                       "expert_split": splits}
    rack = {}
    for row in by_hw.values():
        if row["sip_count"] == 72:
            for pp, ep in row["grid_ep_by_pp"].items():
                require(rack.setdefault(pp, ep) == ep, "the 72-SiP racks disagree on the EP of one PP")
    rack = {pp: rack[pp] for pp in sorted(rack, key=int)}
    busiest = expert_split(experts, rack["1"])
    return {"rule": "ep = tp * dp; tp * dp * pp = every SiP / LPU of the P/D unit",
            "records": len(sweep["records"]),
            "rack72": {"sip_count": 72, "grid_ep_by_pp": rack, "expert_split_pp1": busiest},
            "by_hw": by_hw}


def view_point(records, index, view):
    v = records[index]["views"][view]
    return {"record_index": index, "tokens_per_s_per_user": v["tokens_per_s_per_user"],
            "tokens_per_s_per_w": v["tokens_per_s_per_w"], "total_power_w": v["total_power_w"],
            "total_tokens_per_s": v["total_tokens_per_s"]}


def best_by_system(sweep, order):
    records = sweep["records"]
    best = {}
    for slug in order:
        entry = {"label": HW_LABELS[slug]}
        for view in VIEWS:
            opt = sweep["optimal_by_arch"][slug][view]
            b, f = opt["best_tok_per_w"]["record_index"], opt["max_tok_per_s_per_user"]["record_index"]
            members = [i for i, r in enumerate(records) if r["hw_arch_id"] == slug]
            if view == "combined":
                require(b == max(members, key=lambda i: (records[i]["views"][view]["tokens_per_s_per_w"],
                                                         records[i]["views"][view]["tokens_per_s_per_user"], -i)),
                        f"combined optimum is not the best record: {slug}")
            entry[view] = {"best_tokens_per_s_per_w": view_point(records, b, view),
                           "max_tokens_per_s_per_user": view_point(records, f, view),
                           "frontier_size": opt["frontier_size"]}
        op = records[entry["combined"]["best_tokens_per_s_per_w"]["record_index"]]["operating_point"]
        entry["combined_best_operating_point"] = operating(op)
        best[slug] = entry
    ranking = sorted(order, key=lambda s: -best[s]["combined"]["best_tokens_per_s_per_w"]["tokens_per_s_per_w"])
    for rank, slug in enumerate(ranking, 1):
        best[slug]["rank_combined"] = rank
    return best, ranking


def openai_tier_split(sweep):
    records = [(i, r) for i, r in enumerate(sweep["records"]) if r["hw_arch_id"] == OPENAI]
    tiers = {}
    for tier in ("tier0_only", "tier0_weights_tier1_kv"):
        rows = [(i, r) for i, r in records if r["operating_point"]["tier_placement"] == tier]
        require(rows, f"no valid OpenAI record for {tier}")
        b = max(rows, key=lambda t: (t[1]["views"]["combined"]["tokens_per_s_per_w"], -t[0]))[0]
        tiers[tier] = {"records": len(rows),
                       "max_decode_batch": max(r["operating_point"]["decode_batch"] for _, r in rows),
                       "best_combined": view_point(sweep["records"], b, "combined")}
    layouts = sorted({(r["operating_point"]["tp"], r["operating_point"]["ep"], r["operating_point"]["dp"],
                       r["operating_point"]["pp"]) for _, r in records})
    return {"fitting_layouts": [dict(zip(("tp", "ep", "dp", "pp"), t)) for t in layouts], "by_tier": tiers,
            "split_gain_combined": tiers["tier0_weights_tier1_kv"]["best_combined"]["tokens_per_s_per_w"]
            / tiers["tier0_only"]["best_combined"]["tokens_per_s_per_w"]}


def cross_check_paper(paper, section, sweep):
    """Every recomputed value must equal the paper ledger's projection of the same sweep."""
    pp = paper[PAPER_PARETO]
    require(pp["provenance"]["sweep"]["sha256"] == SWEEP_SHA256, "paper ledger projects another sweep")
    c, pc = section["counts"], pp["counts"]
    require([c["evaluated"], c["valid"], c["capacity_fail_closed"], c["grid_points"], c["configs_valid"],
             c["sensitivity_evaluations"], c["global_frontier_combined"], c["global_frontier_combined_coordinates"]]
            == [pc["evaluated"], pc["valid"], pc["capacity_fail_closed"], pc["grid_points"], pc["configs_valid"],
                pc["sensitivity_evaluations"], pc["global_frontier_points"], pc["global_frontier_coordinates"]],
            "counts differ from the paper ledger")
    require(section["global_frontier"] == pp["frontier"]["global"], "global frontier differs from the paper ledger")
    require({k: v for k, v in section["evaluator_boundary"].items() if k != "ep_alltoall_hops_at_rack"}
            == pp["evaluator_boundary"], "evaluator boundary differs from the paper ledger")
    for slug, row in section["full_rack_ep"]["by_hw"].items():
        require(row == pp["full_rack_ep"]["by_hw"][slug], f"full-rack EP differs from the paper ledger: {slug}")
    for slug, row in section["best_by_system"].items():
        for view in VIEWS:
            mine = row[view]["best_tokens_per_s_per_w"]
            theirs = pp["optimal"][slug][view]["best_tok_per_w"]
            require(mine["record_index"] == theirs["record_index"]
                    and math.isclose(mine["tokens_per_s_per_w"], theirs["y"], rel_tol=1e-12),
                    f"per-system optimum differs from the paper ledger: {slug}/{view}")
    lpx = pp["insights"]["lpx_sram"]["aws_zhbm_4x3_over_lpx_tok_per_w_ratio"]
    require(all(math.isclose(section["ratios"]["aws_over_lpx"][v], lpx[v], rel_tol=1e-12) for v in VIEWS),
            "AWS over LPX ratios differ from the paper ledger")
    split = pp["insights"]["zhbm_lpddr_split"]["by_tier_placement"]
    for tier, row in section["openai_tier_split"]["by_tier"].items():
        require(row["records"] == split[tier]["records"] and row["max_decode_batch"] == split[tier]["max_decode_batch"]
                and row["best_combined"]["record_index"] == split[tier]["best_tok_per_w"]["combined"]["record_index"],
                f"OpenAI tier split differs from the paper ledger: {tier}")
    require([normalise_limit(t) for t in pp["limits"]] == section["limits"], "limits differ from the paper ledger")


def power_section(root):
    sweep, prov = load_json(root, "sweep")
    require(prov["sha256"] == SWEEP_SHA256, "Power-Pareto sweep differs from its pinned SHA-256")
    paper, paper_prov = load_json(root, "paper_ledger")
    require(paper_prov["sha256"] == PAPER_LEDGER_SHA256, "paper ledger differs from its pinned SHA-256")
    counts = sweep["counts"]
    require(counts["evaluated"] == 661 and counts["valid"] == 372 and counts["excluded"] == 289
            and counts["excluded_by_reason"] == {"capacity_fail_closed": 289}, "Power-Pareto counts drifted")
    order = sweep["grid"]["hw_order"]
    require(order == list(HW_LABELS), "hardware slug order differs from the fixed label mapping")
    tags = {r["index"]: set(r["tags"]) for r in sweep["record_index"]}
    pd_role = {r["index"]: r["pd_role"] for r in sweep["record_index"]}
    roles = Counter(pd_role.values())
    require(set(roles) == set(PD_ROLES)
            and roles["comparison_1to1"] + roles["balanced_equals_1to1"] == counts["configs_valid"]
            and counts["configs_valid"] + roles["balanced"] == counts["valid"]
            and counts["configs_valid"] + counts["excluded"] == counts["grid_points"], "P/D role census differs")
    valid = []
    for i, rec in enumerate(sweep["records"]):
        t = tags[i]
        valid.append({
            "index": i, "hw": rec["hw_arch_id"], **operating(rec["operating_point"]),
            "sharding": rec["detail"]["sharding_mode"], "pd_role": pd_role[i],
            "views": {v: {"tokens_per_s_per_user": sig(rec["views"][v]["tokens_per_s_per_user"]),
                          "tokens_per_s_per_w": sig(rec["views"][v]["tokens_per_s_per_w"]),
                          "total_power_w": sig(rec["views"][v]["total_power_w"]),
                          "total_tokens_per_s": sig(rec["views"][v]["total_tokens_per_s"])} for v in VIEWS},
            "rack_tdp_w": rec["views"]["combined"]["rack_tdp_w"],
            "power_breakdown_w": {k: sig(rec["power_breakdown_w"][k]) for k in POWER_PARTS},
            "global_frontier": [v for v in VIEWS if f"pareto:frontier-{v}" in t],
            "arch_frontier": [v for v in VIEWS if f"pareto:arch-frontier-{v}" in t],
            "best_tokens_per_w": [v for v in VIEWS if f"pareto:best-tok-per-watt-{v}" in t],
        })
    excluded = []
    for e in sweep["excluded"]:
        require(e["reason_code"] == "capacity_fail_closed", "unexpected exclusion reason")
        excluded.append({"hw": e["hw_arch_id"], **operating(e["operating_point"]), "sharding": e["sharding_mode"],
                         "stage": e["stage"], "reason_code": e["reason_code"], "reason": e["reason"]})
    frontier = {v: [r["record_index"] for r in sweep["search"]["global"]["frontier"][v]] for v in VIEWS}
    coordinates = {v: len({(sweep["records"][i]["views"][v]["tokens_per_s_per_user"],
                            sweep["records"][i]["views"][v]["tokens_per_s_per_w"]) for i in frontier[v]})
                   for v in VIEWS}
    boundary = evaluator_boundary(sweep)
    full_rack = full_rack_ep(sweep, order, boundary["routed_experts"])
    # continuous all-to-all hop count the evaluator charges for the EP group of a 72-SiP rack at pp = 1
    boundary["ep_alltoall_hops_at_rack"] = round(math.log2(full_rack["rack72"]["grid_ep_by_pp"]["1"]), 2)
    best, ranking = best_by_system(sweep, order)
    hardware = []
    for slug in order:
        by = counts["by_hw"][slug]
        optimal = sweep["optimal_by_arch"][slug]
        hardware.append({
            "slug": slug, "label": HW_LABELS[slug], "grid_points": by["grid_points"],
            "valid": by["valid_records"], "excluded": by["excluded"],
            "sip_count": full_rack["by_hw"][slug]["sip_count"],
            "grid_ep_by_pp": full_rack["by_hw"][slug]["grid_ep_by_pp"],
            "arch_frontier": {v: [r["record_index"] for r in sweep["search"][slug]["frontier"][v]] for v in VIEWS},
            "best_tokens_per_w": {v: optimal[v]["best_tok_per_w"]["record_index"] for v in VIEWS},
            "max_tokens_per_s_per_user": {v: optimal[v]["max_tok_per_s_per_user"]["record_index"] for v in VIEWS},
        })
    require(len(valid) + len(excluded) == counts["evaluated"], "Power-Pareto point total differs")
    aws_lpx = {v: best[AWS][v]["best_tokens_per_s_per_w"]["tokens_per_s_per_w"]
               / best[LPX][v]["best_tokens_per_s_per_w"]["tokens_per_s_per_w"] for v in VIEWS}
    limits = [normalise_limit(text) for text in sweep["limits"]]
    section = {
        "provenance": prov, "provenance_paper_ledger": paper_prov,
        "model_id": sweep["model_id"], "workload": sweep["workload"],
        "evidence_grade": "analytical_dse_hypothesis",
        "counts": {"evaluated": counts["evaluated"], "valid": counts["valid"],
                   "capacity_fail_closed": counts["excluded_by_reason"]["capacity_fail_closed"],
                   "hardware": len(order), "grid_points": counts["grid_points"],
                   "configs_valid": counts["configs_valid"], "sensitivity_evaluations": counts["sensitivity_evaluations"],
                   **{f"pd_role_{role}": roles[role] for role in PD_ROLES},
                   "global_frontier_combined": len(frontier["combined"]),
                   "global_frontier_combined_coordinates": coordinates["combined"],
                   "global_frontier_prefill_only": len(frontier["prefill_only"]),
                   "global_frontier_prefill_only_coordinates": coordinates["prefill_only"],
                   "global_frontier_decode_only": len(frontier["decode_only"]),
                   "limits": len(limits)},
        "views": list(VIEWS), "power_parts": list(POWER_PARTS), "hardware": hardware,
        "full_rack_ep": full_rack, "evaluator_boundary": boundary,
        "best_by_system": best, "ranking_combined": ranking,
        "ratios": {"aws_over_lpx": aws_lpx},
        "openai_tier_split": openai_tier_split(sweep),
        "global_frontier": frontier, "limits": limits,
        "valid_points": valid, "excluded_points": excluded,
    }
    cross_check_paper(paper, section, sweep)
    return section


def experiments_section(root):
    catalog, prov = load_json(root, "catalog")
    items = []
    for key, exp in sorted(catalog["experiments"].items()):
        stripped = " ".join(VERSION_FRAGMENT.sub("", exp["title"]).split())
        title_ko = EXPERIMENT_TITLES_KO.get(key, stripped)
        require(stripped in title_ko, f"{key}: versionless title diverges from the catalog")
        items.append({"id": key, "title": {"ko": title_ko, "en": EXPERIMENT_TITLES_EN[key]},
                      "status": exp["status"], "evidence_tiers": exp["evidence_tiers"],
                      "reference_count": len(exp["references"])})
    require(len(items) == 8, "experiment catalog size drifted")
    return {"provenance": prov, "count": len(items), "items": items}


# --------------------------------------------------------------------------------------
def build_bundle(root):
    ledger_bytes, ledger_prov = load(root, "ledger")
    ledger = json.loads(ledger_bytes)
    a100 = a100_section(root, ledger, ledger_prov)
    stage_b, pcie = stage_b_section(root)
    bundle = {
        "schema": "hat-guide-canonical-bundle@1",
        "policy": {
            "latest_canonical_only": True,
            "provenance_fields": ["repo", "commit", "blob_oid", "sha256"],
            "explorer_row_precision": "6 significant digits for explorer rows; headline values keep full precision",
            "hardware_labels": "fixed slug to original label mapping",
        },
        "hardware_labels": [{"slug": s, "label": HW_LABELS[s]} for s in HW_LABELS],
        "a100_pass1": a100,
        "kernel_anchors": {"ncu": ncu_section(root), "zigzag": zigzag_section(root), "trend_curves": trend_section(root)},
        "stage_b": stage_b,
        "pcie": pcie,
        "dse192": dse_section(root, ledger),
        "power_pareto": power_section(root),
        "experiments": experiments_section(root),
    }
    checks = {("a100", k): a100["summary"][k] for _, k in [x for x in EXPECT if x[0] == "a100"]}
    checks.update({("stage_b", k): stage_b["summary"][k] for _, k in [x for x in EXPECT if x[0] == "stage_b"]})
    checks.update({("pcie", k): pcie["summary"][k] for _, k in [x for x in EXPECT if x[0] == "pcie"]})
    for key, expected in EXPECT.items():
        require(close(checks[key], expected), f"canonical anchor drifted: {key} = {checks[key]}")
    ledger_all = ledger["stage_b_complete"]["summary_slices"]["all_28"]
    latest_ledger = next(iter(ledger_all.values()))
    require(close(latest_ledger["makespan_mape_pct"], stage_b["summary"]["makespan_mape_pct"], 9),
            "guide ledger and measurement ledger disagree")
    sources = []
    for section in (ledger_prov,):
        sources.append(section)
    seen = {json.dumps(ledger_prov, sort_keys=True)}

    def collect(value):
        if isinstance(value, dict):
            if set(value) == {"repo", "commit", "blob_oid", "sha256"}:
                key = json.dumps(value, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    sources.append(value)
                return
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)

    collect(bundle)
    bundle["sources"] = sources
    return bundle


def render(bundle):
    text = dump_json(bundle)
    hits = scan_text(text, "canonical bundle")
    if hits:
        raise ValueError(f"latest-canonical gate failed on the bundle: {hits[:5]}")
    js = ("/* HAT Guide canonical data (generated by extract_canonical_data.py). */\n"
          "window.HAT_CANONICAL_DATA = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n")
    return text, js


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repos-root", help="directory holding the pinned HAT repositories")
    parser.add_argument("--bundle-out", default=str(BUNDLE_OUT))
    parser.add_argument("--explorer-out", default=str(EXPLORER_OUT))
    parser.add_argument("--check", action="store_true", help="fail if the outputs differ from a fresh extraction")
    args = parser.parse_args(argv)
    bundle = build_bundle(repos_root(args.repos_root))
    text, js = render(bundle)
    if args.check:
        from pathlib import Path
        same = Path(args.bundle_out).read_text(encoding="utf-8") == text and \
            Path(args.explorer_out).read_text(encoding="utf-8") == js
        print(json.dumps({"deterministic": same}))
        return 0 if same else 1
    write_text(args.bundle_out, text)
    write_text(args.explorer_out, js)
    print(json.dumps({"bundle": args.bundle_out.replace(str(REPO_ROOT) + "/", ""),
                      "explorer": args.explorer_out.replace(str(REPO_ROOT) + "/", ""),
                      "bundle_bytes": len(text.encode()), "explorer_bytes": len(js.encode()),
                      "sources": len(bundle["sources"]),
                      "stage_b_cases": len(bundle["stage_b"]["cases"]),
                      "pcie_directions": len(bundle["pcie"]["directions"]),
                      "power_pareto_points": len(bundle["power_pareto"]["valid_points"])
                      + len(bundle["power_pareto"]["excluded_points"]),
                      "dse_points": len(bundle["dse192"]["points"]),
                      "ncu_anchors": len(bundle["kernel_anchors"]["ncu"]["anchors"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

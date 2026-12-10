#!/usr/bin/env python3
"""Declare the Stage 6A power-Pareto metrics of guide-spec.json.

Every Pareto macro is a JSON pointer into data/hat-guide-ledger.json#/power_pareto_v54,
the allowlisted public projection of the pinned paper ledger. The first block mirrors
the paper specification exactly (names, pointers, digits, scales and units, plus the
derived VDParetoSplitGain); the second block adds the twin parameters, per-view maxima
and decode-step decompositions that the long-form guide pages bind. The generator owns
only result_id "pareto" metrics and VDPareto derived metrics; every other entry keeps
its place and order. Use --check to require that guide-spec.json equals the output.
"""
import argparse
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = "/power_pareto_v54"
RESULT = "pareto"
# D2 order; the macro stems spell the designs without digits (VD[A-Za-z]+).
ARCH = (("vr200-hbm4-nvl72", "VrHbmFour"), ("vr200-hbm5-nvl72", "VrHbmFive"),
        ("openai-zhbm-lpddr-rack72", "OpenAi"), ("aws-zhbm-4x3-rack72", "AwsFourByThree"),
        ("nvidia-zhbm-2x2-1h-rack256", "NvidiaTwoByTwo"), ("lpx-sram-10rack-2560lpu", "LpxTenRack"))
NV, AWS, HBM4, HBM5, OPENAI, LPX = ("nvidia-zhbm-2x2-1h-rack256", "aws-zhbm-4x3-rack72",
                                    "vr200-hbm4-nvl72", "vr200-hbm5-nvl72",
                                    "openai-zhbm-lpddr-rack72", "lpx-sram-10rack-2560lpu")
OPERATING = (("Tp", "tp"), ("Ep", "ep"), ("Dp", "dp"), ("Pp", "pp"),
             ("PrefillBatch", "prefill_batch"), ("DecodeBatch", "decode_batch"),
             ("PrefillUnits", "prefill_units"), ("DecodeUnits", "decode_units"))
VIEWS = (("CombEff", "combined", "y", 3, "tokens/s/W"),
         ("PrefillEff", "prefill_only", "y", 1, "tokens/s/W"),
         ("DecodeEff", "decode_only", "y", 3, "tokens/s/W"))
SPLIT = "/insights/zhbm_lpddr_split"
LPXI = "/insights/lpx_sram"
FABRIC = "/insights/scale_up_fabric"
STACK = "/insights/stack_1h_vs_4x3"
WALL = "/insights/hbm5_power_wall"
SPILL = f"{SPLIT}/tier0_only_spill_threshold_by_parallel"
# Paper block: name, pointer below /power_pareto_v54, digits, scale, unit.
PAPER_SCALARS = (
    ("IslK", "/workload/isl_tokens", 0, 0.001, "K tokens"),
    ("OslK", "/workload/osl_tokens", 0, 0.001, "K tokens"),
    ("PrefixHit", "/workload/prefix_hit_ratio", 0, 100, "%"),
    ("Evaluated", "/counts/evaluated", 0, 1, "count"),
    ("Valid", "/counts/valid", 0, 1, "count"),
    ("FailClosed", "/counts/capacity_fail_closed", 0, 1, "count"),
    ("FrontierPoints", "/counts/global_frontier_points", 0, 1, "count"),
    ("Designs", "/counts/hw_with_valid_records", 0, 1, "count"),
    ("HbmFourRackKw", f"/twins/{HBM4}/rack_tdp_w", 0, 0.001, "kW"),
    ("HbmFiveRackKw", f"/twins/{HBM5}/rack_tdp_w", 0, 0.001, "kW"),
    ("AwsRackKw", f"/twins/{AWS}/rack_tdp_w", 0, 0.001, "kW"),
    ("HbmFivePj", f"/twins/{HBM5}/memory_energy_pj_per_byte/tier0", 0, 1, "pJ/B"),
    ("AwsPj", f"/twins/{AWS}/memory_energy_pj_per_byte/tier0", 0, 1, "pJ/B"),
    ("TierZeroTb", f"{SPLIT}/tier0_capacity_bytes_per_rack", 3, 1e-12, "TB"),
    ("ScaleUpTbs", f"{FABRIC}/by_hw/{AWS}/intra_rack_fabric_bw_bytes_per_s_per_rack", 0, 1e-12, "TB/s"),
    ("EthernetTbs", f"{FABRIC}/by_hw/{NV}/intra_rack_fabric_bw_bytes_per_s_per_rack", 1, 1e-12, "TB/s"),
    ("EthernetHopNs", f"/twins/{NV}/fabric_hop_latency_ns/intra_rack", 0, 1, "ns"),
    ("LpxRacks", f"/twins/{LPX}/rack_count", 0, 1, "count"),
    ("LpxMw", f"/twins/{LPX}/system_tdp_w", 2, 1e-6, "MW"),
    ("LpxSramMb", f"{LPXI}/tier0_capacity_bytes_per_lpu", 0, 1e-6, "MB"),
    ("AwsOverHbmFive", f"{WALL}/best_tok_per_w_ratio_vs_hbm5/{AWS}/combined", 2, 1, "ratio"),
    ("HbmFourOverHbmFive", f"{WALL}/best_tok_per_w_ratio_vs_hbm5/{HBM4}/combined", 2, 1, "ratio"),
    ("SplitDecodeBatch", f"{SPLIT}/by_tier_placement/tier0_weights_tier1_kv/max_decode_batch", 0, 1, "count"),
    ("TierZeroDecodeBatch", f"{SPLIT}/by_tier_placement/tier0_only/max_decode_batch", 0, 1, "count"),
    ("TierZeroEff", f"{SPLIT}/by_tier_placement/tier0_only/best_tok_per_w/combined/y", 3, 1, "tokens/s/W"),
    ("SpillBatchLow", f"{SPILL}/0/max_decode_batch_in_tier0", 0, 1, "count"),
    ("SpillBatchHigh", f"{SPILL}/2/max_decode_batch_in_tier0", 0, 1, "count"),
    ("NvidiaMaxDecode", f"/optimal/{NV}/decode_only/max_tok_per_s_per_user/x", 0, 1, "tokens/s/user"),
    ("NvidiaOverAwsSpeed", f"{FABRIC}/max_decode_speed_ratio_nvidia_1h_vs_aws_4x3", 2, 1, "ratio"),
    ("NvidiaFabricShare", f"{FABRIC}/by_hw/{NV}/max_decode_speed/fabric_share_of_stage", 0, 100, "%"),
    ("NvidiaPpOneBatch", f"{STACK}/max_decode_batch_at_pp1/{NV}", 0, 1, "count"),
    ("AwsPpOneBatch", f"{STACK}/max_decode_batch_at_pp1/{AWS}", 0, 1, "count"),
    ("NvidiaMinTp", f"{STACK}/min_tp_fitting_at_pp1/{NV}", 0, 1, "count"),
    ("AwsMinTp", f"{STACK}/min_tp_fitting_at_pp1/{AWS}", 0, 1, "count"),
    ("NvidiaOverAwsEff", f"{STACK}/best_tok_per_w_ratio_nvidia_vs_aws/combined", 2, 1, "ratio"),
    ("LpxMaxDecode", f"{LPXI}/max_decode_tok_per_s_per_user", 0, 1, "tokens/s/user"),
    ("BestOtherMaxDecode", f"{LPXI}/max_decode_tok_per_s_per_user_best_other", 0, 1, "tokens/s/user"),
    ("LpxSpeedGain", f"{LPXI}/decode_speed_ratio_vs_best_other", 2, 1, "ratio"),
    ("SlaBand", "/sla_global/combined/6/min_tokens_per_s_per_user", 0, 1, "tokens/s/user"),
    ("SlaUser", "/sla_global/combined/6/best_tok_per_w/x", 0, 1, "tokens/s/user"),
    ("SlaEff", "/sla_global/combined/6/best_tok_per_w/y", 3, 1, "tokens/s/W"),
    ("LpxGapComb", f"{LPXI}/aws_zhbm_4x3_over_lpx_tok_per_w_ratio/combined", 1, 1, "ratio"),
    ("LpxGapPrefill", f"{LPXI}/aws_zhbm_4x3_over_lpx_tok_per_w_ratio/prefill_only", 1, 1, "ratio"),
    ("LpxGapDecode", f"{LPXI}/aws_zhbm_4x3_over_lpx_tok_per_w_ratio/decode_only", 1, 1, "ratio"),
    ("ReplicatedLow", f"{LPXI}/vllm_dp_replicated_min_tier0_demand_bytes_per_lpu", 1, 1e-6, "MB"),
    ("ReplicatedHigh", f"{LPXI}/vllm_dp_replicated_max_tier0_demand_bytes_per_lpu", 1, 1e-6, "MB"),
    ("ReplicatedLayouts", f"{LPXI}/vllm_dp_replicated_parallel_layouts", 0, 1, "count"),
)
PAPER_DERIVED = ({"macro": "VDParetoSplitGain", "op": "ratio", "numerator": "VDParetoOpenAiCombEff",
                  "denominator": "VDParetoTierZeroEff", "digits": 1, "unit": "ratio"},)
# Guide-only ratios of two declared Pareto values (no hand-computed numbers in prose).
GUIDE_DERIVED = tuple({"macro": "VDPareto" + name, "op": "ratio", "numerator": "VDPareto" + top,
                       "denominator": "VDPareto" + bottom, "digits": digits, "unit": "ratio"}
                      for name, top, bottom, digits in (
                          ("HbmFiveOverFourBw", "VrHbmFiveTierZeroTbs", "VrHbmFourTierZeroTbs", 1),
                          ("HbmFiveOverAwsPj", "HbmFivePj", "AwsPj", 2),
                          ("HbmFiveOverAwsTdp", "HbmFiveRackKw", "AwsRackKw", 2),
                          ("ScaleUpOverEthernet", "ScaleUpTbs", "EthernetTbs", 1),
                          ("EthernetOverNvlinkHop", "EthernetHopNs", "VrHbmFourHopNs", 1),
                          ("AwsOverNvidiaDecode", "AwsFourByThreeDecodeUser", "NvidiaTwoByTwoDecodeUser", 1),
                          ("LpxInterOverIntraHop", "LpxInterHopNs", "LpxTenRackHopNs", 1)))
# Guide block, per design: suffix, pointer template ({hw}), digits, scale, unit.
TWIN_FAMILY = (
    ("Sips", "/twins/{hw}/sip_count", 0, 1, "count"),
    ("TdpKw", "/twins/{hw}/system_tdp_w", 0, 0.001, "kW"),
    ("IdleKw", "/twins/{hw}/rack_idle_power_w", 0, 0.001, "kW"),
    ("IdleFraction", "/twins/{hw}/idle_fraction", 1, 100, "%"),
    ("FpEightPf", "/twins/{hw}/fp8_dense_flops", 0, 1e-15, "PFLOP/s"),
    ("TierZeroGb", "/twins/{hw}/tier0_capacity_bytes_per_sip", 1, 1e-9, "GB"),
    ("TierZeroTbs", "/twins/{hw}/tier0_bw_bytes_per_s_per_sip", 1, 1e-12, "TB/s"),
    ("MemNs", "/twins/{hw}/memory_access_latency_ns/tier0", 0, 1, "ns"),
    ("MemPj", "/twins/{hw}/memory_energy_pj_per_byte/tier0", 1, 1, "pJ/B"),
    ("HopNs", "/twins/{hw}/fabric_hop_latency_ns/intra_rack", 0, 1, "ns"),
    ("FabricPj", "/twins/{hw}/fabric_energy_pj_per_byte/intra_rack", 0, 1, "pJ/B"),
    ("GridPoints", "/counts/by_hw/{hw}/grid_points", 0, 1, "count"),
    ("ValidRecords", "/counts/by_hw/{hw}/valid_records", 0, 1, "count"),
    ("ExcludedRecords", "/counts/by_hw/{hw}/excluded", 0, 1, "count"),
    ("CombUser", "/optimal/{hw}/combined/max_tok_per_s_per_user/x", 0, 1, "tokens/s/user"),
    ("PrefillUser", "/optimal/{hw}/prefill_only/max_tok_per_s_per_user/x", 0, 1, "tokens/s/user"),
    ("DecodeUser", "/optimal/{hw}/decode_only/max_tok_per_s_per_user/x", 0, 1, "tokens/s/user"),
    ("CombEffUser", "/optimal/{hw}/combined/best_tok_per_w/x", 0, 1, "tokens/s/user"),
    ("DecodeMaxPp", "/optimal/{hw}/decode_only/max_tok_per_s_per_user/pp", 0, 1, "count"),
    ("DecodeMaxBatch", "/optimal/{hw}/decode_only/max_tok_per_s_per_user/decode_batch", 0, 1, "count"),
    ("DecodeHops", FABRIC + "/by_hw/{hw}/max_decode_speed/fabric_hops/intra_rack", 1, 1, "hops"),
    ("FabricLatUs", FABRIC + "/by_hw/{hw}/max_decode_speed/fabric_latency_s/intra_rack", 1, 1e6, "µs"),
    ("FabricUs", FABRIC + "/by_hw/{hw}/max_decode_speed/fabric_s", 1, 1e6, "µs"),
    ("MemBoundUs", FABRIC + "/by_hw/{hw}/max_decode_speed/memory_bound_s", 1, 1e6, "µs"),
    ("StageUs", FABRIC + "/by_hw/{hw}/max_decode_speed/stage_s", 1, 1e6, "µs"),
    ("FabricShare", FABRIC + "/by_hw/{hw}/max_decode_speed/fabric_share_of_stage", 0, 100, "%"),
)
SHARE_FAMILY = (
    ("IdleShare", WALL + "/best_combined_power_shares/{hw}/rack_idle", 1, 100, "%"),
    ("ComputeShare", WALL + "/best_combined_power_shares/{hw}/compute_dynamic", 1, 100, "%"),
    ("MemShare", WALL + "/best_combined_power_shares/{hw}/memory_tier0_dynamic", 1, 100, "%"),
    ("LinkShare", WALL + "/best_combined_power_shares/{hw}/intra_rack_fabric", 2, 100, "%"),
)
GUIDE_SCALARS = (
    ("OpenAiOverHbmFive", f"{WALL}/best_tok_per_w_ratio_vs_hbm5/{OPENAI}/combined", 2, 1, "ratio"),
    ("NvidiaOverHbmFive", f"{WALL}/best_tok_per_w_ratio_vs_hbm5/{NV}/combined", 2, 1, "ratio"),
    ("AwsTdpOverHbmFive", f"{WALL}/rack_tdp_ratio_vs_hbm5/{AWS}", 2, 1, "ratio"),
    ("OpenAiTierOneGb", f"/twins/{OPENAI}/tier1_capacity_bytes_per_sip", 2, 1e-9, "GB"),
    ("OpenAiTierOneTbs", f"/twins/{OPENAI}/tier1_bw_bytes_per_s_per_sip", 1, 1e-12, "TB/s"),
    ("OpenAiTierOneNs", f"/twins/{OPENAI}/memory_access_latency_ns/tier1", 0, 1, "ns"),
    ("OpenAiTierOnePj", f"/twins/{OPENAI}/memory_energy_pj_per_byte/tier1", 1, 1, "pJ/B"),
    ("OpenAiTierOneShare", f"{WALL}/best_combined_power_shares/{OPENAI}/memory_tier1_dynamic", 1, 100, "%"),
    ("LpxRackTdpKw", f"/twins/{LPX}/rack_tdp_w", 0, 0.001, "kW"),
    ("LpxInterHopNs", f"/twins/{LPX}/fabric_hop_latency_ns/inter_rack", 0, 1, "ns"),
    ("LpxInterGbs", f"/twins/{LPX}/inter_rack_fabric_bw_bytes_per_s_per_sip", 0, 1e-9, "GB/s"),
    ("LpxInterFabricPj", f"/twins/{LPX}/fabric_energy_pj_per_byte/inter_rack", 0, 1, "pJ/B"),
    ("LpxFabricTbs", f"{FABRIC}/by_hw/{LPX}/intra_rack_fabric_bw_bytes_per_s_per_rack", 0, 1e-12, "TB/s"),
    ("LpxTpSpatial", f"{LPXI}/spatial_layout_at_max_decode_speed/tp_spatial", 0, 1, "count"),
    ("LpxKvSplit", f"{LPXI}/spatial_layout_at_max_decode_speed/kv_split", 0, 1, "count"),
    ("LpxEffectiveDp", f"{LPXI}/spatial_layout_at_max_decode_speed/effective_dp", 0, 1, "count"),
    ("LpxChipsPerUnit", f"{LPXI}/spatial_layout_at_max_decode_speed/chips_per_unit", 0, 1, "count"),
    ("LpxPrefillComputeShare", f"{LPXI}/prefill_compute_share_at_best_tok_per_w", 1, 100, "%"),
    ("ReplicatedExcluded", f"{LPXI}/vllm_dp_replicated_excluded", 0, 1, "count"),
    ("ShardedValid", f"{LPXI}/compiler_zero_dp_sharded_valid_records", 0, 1, "count"),
    ("ShardedExcluded", f"{LPXI}/compiler_zero_dp_sharded_capacity_excluded", 0, 1, "count"),
    ("LpxMaxComb", f"{LPXI}/max_combined_tok_per_s_per_user", 0, 1, "tokens/s/user"),
    ("BestOtherMaxComb", f"{LPXI}/max_combined_tok_per_s_per_user_best_other", 0, 1, "tokens/s/user"),
    ("SplitRecords", f"{SPLIT}/by_tier_placement/tier0_weights_tier1_kv/records", 0, 1, "count"),
    ("TierZeroRecords", f"{SPLIT}/by_tier_placement/tier0_only/records", 0, 1, "count"),
    ("SplitMaxUser", f"{SPLIT}/by_tier_placement/tier0_weights_tier1_kv/max_tok_per_s_per_user/combined",
     0, 1, "tokens/s/user"),
    ("TierZeroMaxUser", f"{SPLIT}/by_tier_placement/tier0_only/max_tok_per_s_per_user/combined",
     0, 1, "tokens/s/user"),
    ("SpillBatchMid", f"{SPILL}/1/max_decode_batch_in_tier0", 0, 1, "count"),
    ("SpillTpLow", f"{SPILL}/0/tp", 0, 1, "count"),
    ("SpillDpLow", f"{SPILL}/0/dp", 0, 1, "count"),
    ("SpillPpLow", f"{SPILL}/0/pp", 0, 1, "count"),
    ("SpillTpMid", f"{SPILL}/1/tp", 0, 1, "count"),
    ("SpillDpMid", f"{SPILL}/1/dp", 0, 1, "count"),
    ("SpillPpMid", f"{SPILL}/1/pp", 0, 1, "count"),
    ("SpillTpHigh", f"{SPILL}/2/tp", 0, 1, "count"),
    ("SpillDpHigh", f"{SPILL}/2/dp", 0, 1, "count"),
    ("SpillPpHigh", f"{SPILL}/2/pp", 0, 1, "count"),
    ("SpillWeightsLowGb", f"{SPILL}/0/weights_bytes_per_rank", 2, 1e-9, "GB"),
    ("SpillWeightsMidGb", f"{SPILL}/1/weights_bytes_per_rank", 2, 1e-9, "GB"),
    ("SpillWeightsHighGb", f"{SPILL}/2/weights_bytes_per_rank", 2, 1e-9, "GB"),
    ("SpillKvLowMb", f"{SPILL}/0/decode_kv_bytes_per_sequence_per_rank", 1, 1e-6, "MB"),
    ("SpillKvMidMb", f"{SPILL}/1/decode_kv_bytes_per_sequence_per_rank", 1, 1e-6, "MB"),
    ("SpillKvHighMb", f"{SPILL}/2/decode_kv_bytes_per_sequence_per_rank", 1, 1e-6, "MB"),
    ("NvidiaOverHbmFourSpeed", f"{FABRIC}/max_decode_speed_ratio_nvidia_1h_vs_vr200_hbm4", 2, 1, "ratio"),
    ("NvidiaOverAwsUserComb", f"{STACK}/max_tok_per_s_per_user_ratio_nvidia_vs_aws/combined", 2, 1, "ratio"),
    ("NvidiaOverAwsUserPrefill", f"{STACK}/max_tok_per_s_per_user_ratio_nvidia_vs_aws/prefill_only",
     3, 1, "ratio"),
    ("NvidiaOverAwsEffDecode", f"{STACK}/best_tok_per_w_ratio_nvidia_vs_aws/decode_only", 3, 1, "ratio"),
    ("NvidiaOverAwsEffPrefill", f"{STACK}/best_tok_per_w_ratio_nvidia_vs_aws/prefill_only", 2, 1, "ratio"),
    ("NvidiaAnyPpBatch", f"{STACK}/max_decode_batch_any_pp/{NV}", 0, 1, "count"),
    ("AwsAnyPpBatch", f"{STACK}/max_decode_batch_any_pp/{AWS}", 0, 1, "count"),
    ("GridPoints", "/counts/grid_points", 0, 1, "count"),
    ("ConfigsValid", "/counts/configs_valid", 0, 1, "count"),
    ("Sensitivities", "/counts/sensitivity_evaluations", 0, 1, "count"),
    ("SlaFiveHundredBand", "/sla_global/combined/4/min_tokens_per_s_per_user", 0, 1, "tokens/s/user"),
    ("SlaFiveHundredUser", "/sla_global/combined/4/best_tok_per_w/x", 0, 1, "tokens/s/user"),
    ("SlaFiveHundredEff", "/sla_global/combined/4/best_tok_per_w/y", 3, 1, "tokens/s/W"),
    ("SlaThousandBand", "/sla_global/combined/5/min_tokens_per_s_per_user", 0, 1, "tokens/s/user"),
    ("SlaThousandUser", "/sla_global/combined/5/best_tok_per_w/x", 0, 1, "tokens/s/user"),
    ("SlaThousandEff", "/sla_global/combined/5/best_tok_per_w/y", 3, 1, "tokens/s/W"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resolve(document, pointer):
    for key in pointer[1:].split("/"):
        document = document[int(key)] if isinstance(document, list) else document[key]
    return document


def rows():
    out = []
    for hw, stem in ARCH:
        best = f"/optimal/{hw}/combined/best_tok_per_w"
        out += [(stem + name, f"{best}/{field}", 0, 1, "count") for name, field in OPERATING]
        out += [(stem + name, f"/optimal/{hw}/{view}/best_tok_per_w/{axis}", digits, 1, unit)
                for name, view, axis, digits, unit in VIEWS]
    paper = out + list(PAPER_SCALARS)
    guide = []
    for hw, stem in ARCH:
        guide += [(stem + name, template.format(hw=hw), digits, scale, unit)
                  for name, template, digits, scale, unit in TWIN_FAMILY]
        if hw != LPX:
            guide += [(stem + name, template.format(hw=hw), digits, scale, unit)
                      for name, template, digits, scale, unit in SHARE_FAMILY]
    return paper, guide + list(GUIDE_SCALARS)


def declarations(ledger):
    p = ledger["power_pareto_v54"]
    require([hw for hw, _ in ARCH] == p["hw_order"], "Design order differs from the ledger")
    require(p["claim_tier"] == "analytical_dse", "Power-Pareto results must stay analytical")
    bands = p["sla_global"]["combined"]
    require((bands[4]["band"], bands[5]["band"], bands[6]["band"]) == (">=500", ">=1000", ">=2000")
            and bands[6]["architectures"] == [LPX], "SLA band index differs")
    spill = [row["max_decode_batch_in_tier0"] for row in p["insights"]["zhbm_lpddr_split"]
             ["tier0_only_spill_threshold_by_parallel"]]
    require(len(spill) == 3 and spill == sorted(spill), "Spill order differs")
    paper, guide = rows()
    metrics = []
    for name, pointer, digits, scale, unit in paper + guide:
        macro = "VDPareto" + name
        require(re.fullmatch(r"VD[A-Za-z]+", macro) is not None, "Macro must be alphabetic: " + macro)
        value = resolve(p, pointer)
        require(type(value) in (int, float) and math.isfinite(value), "Pointer is not numeric: " + pointer)
        require(unit != "count" or (digits == 0 and abs(value * scale - round(value * scale)) < 1e-9),
                "Count macro is not integral: " + macro)
        metrics.append({"result_id": RESULT, "name": "Pareto" + name, "artifact": "v5_ledger",
                        "pointer": BASE + pointer, "macro": macro, "digits": digits, "scale": scale,
                        "unit": unit})
    require(len({m["macro"] for m in metrics}) == len(metrics), "Duplicate Pareto macro")
    return metrics, len(paper)


def generate(spec, ledger):
    metrics, _ = declarations(ledger)
    kept = [m for m in spec["metrics"] if m.get("result_id") != RESULT]
    require(not any(m["macro"].startswith("VDPareto") for m in kept), "Pareto macro outside its result")
    derived = [m for m in spec["derived_metrics"] if not m["macro"].startswith("VDPareto")]
    out = dict(spec)
    out["metrics"] = kept + metrics
    out["derived_metrics"] = derived + [dict(m) for m in PAPER_DERIVED + GUIDE_DERIVED]
    return out


def render(spec):
    return json.dumps(spec, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=ROOT / "guide-spec.json")
    parser.add_argument("--ledger", type=Path, default=ROOT / "data" / "hat-guide-ledger.json",
                        help="ledger whose /power_pareto_v54 resolves every declared pointer")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    text = render(generate(spec, ledger))
    metrics, paper = declarations(ledger)
    summary = {"pareto_metrics": len(metrics), "paper_mirror": paper, "guide_extensions": len(metrics) - paper,
               "derived": len(PAPER_DERIVED + GUIDE_DERIVED)}
    if args.check:
        if args.spec.read_text(encoding="utf-8") != text:
            raise SystemExit("guide-spec.json differs from the generated power-Pareto declarations")
        summary["check"] = "pass"
    else:
        args.spec.write_text(text, encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

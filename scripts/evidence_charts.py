#!/usr/bin/env python3
"""Render the public evidence charts from compile-guide metrics."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
from matplotlib.lines import Line2D
import matplotlib.pyplot as plt
import matplotlib.text
import matplotlib.ticker
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


INK = "#1c2c34"
MUTED = "#61727b"
GRID = "#dce4e6"
PAPER = "#fbfcfa"
TEAL = "#137c70"
BLUE = "#547b9c"
CORAL = "#cf6a50"
GOLD = "#d59b36"
VIOLET = "#795d9b"
PALETTE = [TEAL, BLUE, CORAL, GOLD, VIOLET]


def value(metrics, name):
    if name not in metrics:
        raise ValueError(f"missing metric: {name}")
    number = float(metrics[name]["value"])
    if not np.isfinite(number):
        raise ValueError(f"non-finite metric: {name}")
    return number


def formatted(metrics, name):
    row = metrics[name]
    return (row["formatted"] + (" " + row["unit"] if row["unit"] else "")).strip()


def style_ax(ax):
    ax.set_facecolor(PAPER)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for edge in ("top", "right", "left"):
        ax.spines[edge].set_visible(False)
    ax.spines["bottom"].set_color(GRID)


def label_bars(ax, bars, values, suffix="", decimals=2):
    limit = max(values) if values else 1
    pad = max(limit * 0.025, 0.025)
    for bar, number in zip(bars, values):
        ax.text(number + pad, bar.get_y() + bar.get_height() / 2,
                f"{number:,.{decimals}f}{suffix}", va="center", ha="left",
                fontsize=8.5, color=INK)


def fig1(metrics, ledger):
    direct = value(metrics, "VDDirectOotCases")
    http = value(metrics, "VDHttpCases")
    full48 = value(metrics, "VDCasesFullFortyEight")
    window16 = value(metrics, "VDCasesWindowSixteen")
    all64 = value(metrics, "VDCasesAll")
    stage_b1 = value(metrics, "VDTransferCases")
    if direct + http != full48 or full48 + window16 != all64:
        raise ValueError("Full48/Window16 case partition differs from the public ledger")
    canonical = ledger["stage_b1"]["audit"]["canonical_4xa100_72case_non_regression"]
    if (canonical["zero_bit_sections"]["kpi_gates"] is not True
            or canonical["zero_bit_sections"]["cases"] is not True
            or canonical["full_file_exact_match"] is not False):
        raise ValueError("canonical regression scope differs from the public ledger")

    fig, ax = plt.subplots(figsize=(9.6, 5.3), facecolor=PAPER, constrained_layout=True)
    y_full, y_window, y_stage = 2, 1, 0
    ax.barh(y_full, direct, color=BLUE, height=0.60, label="Direct OOT")
    ax.barh(y_full, http, left=direct, color=GOLD, height=0.60, label="HTTP")
    ax.barh(y_window, window16, color=TEAL, height=0.60, label="Window16")
    ax.barh(y_stage, stage_b1, color=CORAL, height=0.60, label="Stage B.1")
    ax.set_yticks([y_full, y_window, y_stage],
                  ["Full48 physical", "Window16 physical", "Stage B.1 transfer slice"])
    style_ax(ax)
    ax.set_xlim(0, max(all64, stage_b1) * 1.52)
    ax.set_xlabel("Cases")
    ax.set_title("Physical accuracy and Stage B.1 scopes", loc="left", color=INK,
                 fontsize=16, fontweight="bold", pad=14)
    for y, total in ((y_full, full48), (y_window, window16), (y_stage, stage_b1)):
        ax.text(total + max(all64 * 0.025, 0.4), y, f"{int(total)}", va="center", color=INK, fontsize=9)
    ax.text(direct / 2, y_full, f"{int(direct)}", ha="center", va="center", color="white", fontsize=9, fontweight="bold")
    ax.text(direct + http / 2, y_full, f"{int(http)}", ha="center", va="center", color=INK, fontsize=8.5, fontweight="bold")
    ax.legend(frameon=False, ncol=4, loc="lower right", fontsize=8.5)
    ax.text(0, -0.19,
            "Full48 = Direct OOT + HTTP; Window16 is a separate physical slice; Stage B.1 is separate.\n"
            "Separate guard: canonical_4xa100_72case_non_regression · KPI/cases bit-exact; full-file exact match is false.",
            transform=ax.transAxes, color=MUTED, fontsize=8.2)
    return fig, "Physical and Stage B.1 evidence scopes"


def fig2(metrics):
    keys = ["VDMakespanMapeAll", "VDMakespanMapeFullFortyEight", "VDMakespanMapeWindowSixteen",
            "VDTtftMapeAll", "VDTpotMapeAll", "VDLiveHbmMape", "VDReservedHbmMape"]
    labels = ["Makespan · all", "Makespan · Full48", "Makespan · Window16",
              "TTFT · all", "TPOT · all", "Live HBM · all", "Reserved HBM · all"]
    numbers = [value(metrics, key) for key in keys]
    fig, ax = plt.subplots(figsize=(9.2, 5.2), facecolor=PAPER, constrained_layout=True)
    bars = ax.barh(labels, numbers, color=[TEAL, BLUE, BLUE, CORAL, GOLD, VIOLET, VIOLET], height=0.66)
    style_ax(ax)
    ax.invert_yaxis()
    ax.set_xlim(0, max(numbers) * 1.24)
    ax.set_xlabel("Mean absolute percentage error (%)")
    ax.set_title("V5 physical prediction error", loc="left", color=INK,
                 fontsize=16, fontweight="bold", pad=14)
    label_bars(ax, bars, numbers, "%")
    ax.text(0, -0.18, f"Physical accuracy corpus: {int(value(metrics, 'VDCasesAll'))} cases. Scope follows the source metric for each row.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5)
    return fig, "V5 physical accuracy metrics"


def fig3(metrics):
    keys = ["VDDevTwelvePmuWmape", "VDHostSchedulerWmapeWindowSixteen", "VDHostWmapeWindowSixteen",
            "VDHostWmapeFullThirtySix", "VDHostWmapeHttpTwelve"]
    labels = ["Device stages · PMU", "Host scheduler · Window16", "Host six-stage · Window16",
              "Host six-stage · Full36 OOT", "Host six-stage · HTTP12 proxy"]
    numbers = [value(metrics, key) for key in keys]
    fig, ax = plt.subplots(figsize=(9.2, 4.8), facecolor=PAPER, constrained_layout=True)
    bars = ax.barh(labels, numbers, color=[TEAL, BLUE, BLUE, CORAL, GOLD], height=0.64)
    style_ax(ax)
    ax.invert_yaxis()
    ax.set_xlim(0, max(numbers) * 1.25)
    ax.set_xlabel("Weighted mean absolute percentage error (%)")
    ax.set_title("Error by attribution boundary", loc="left", color=INK,
                 fontsize=16, fontweight="bold", pad=14)
    label_bars(ax, bars, numbers, "%")
    ax.text(0, -0.18, "Cohorts and host sources differ. Large stage errors remain visible; totals do not certify every stage.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5)
    return fig, "Device and host attribution error"


def fig4(metrics):
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8), facecolor=PAPER, constrained_layout=True)
    for ax in axes:
        style_ax(ax)
    left_names = ["Lineages", "Lineage-indexed cases"]
    left_keys = ["VDLineageCount", "VDLineageCases"]
    left_values = [value(metrics, key) for key in left_keys]
    bars = axes[0].barh(left_names, left_values, color=[TEAL, BLUE], height=0.58)
    axes[0].invert_yaxis()
    axes[0].set_title("Canonical execution coverage", loc="left", color=INK, fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Count")
    axes[0].set_xlim(0, max(left_values) * 1.35)
    label_bars(axes[0], bars, left_values, decimals=0)

    right_names = ["Analytical DSE points", "Comparable groups"]
    right_keys = ["VDDsePoints", "VDDseComparableGroups"]
    right_values = [value(metrics, key) for key in right_keys]
    bars = axes[1].barh(right_names, right_values, color=[VIOLET, GOLD], height=0.58)
    axes[1].invert_yaxis()
    axes[1].set_title("Analytical design space", loc="left", color=INK, fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Count")
    axes[1].set_xlim(0, max(right_values) * 1.35)
    label_bars(axes[1], bars, right_values, decimals=0)
    fig.suptitle("Canonical execution coverage and design space", x=0.04, ha="left",
                 color=INK, fontsize=16, fontweight="bold")
    fig.text(0.04, -0.01, f"DSE results are simulated: {formatted(metrics, 'VDDseMeasured')} directly measured, "
             f"{formatted(metrics, 'VDDseModeled')} on the validated A100 twin, "
             f"{formatted(metrics, 'VDDseHypothesis')} HBF/LPX hypotheses.",
             color=MUTED, fontsize=8.5)
    return fig, "Lineage and design-space coverage"


def fig5(metrics, ledger):
    cohort_rows = ledger["regime_breakdowns"]["cohorts"]
    cohort_indices = (6, 7, 14, 15)
    rows = [cohort_rows[index] for index in cohort_indices]
    if ([row["kv_key"] for row in rows] != ["kv_off", "kv_on", "kv_off", "kv_on"]
            or [row["partition"] for row in rows] != ["Full48"] * 4
            or [row["execution_mode"] for row in rows] != ["cg_decode", "cg_decode", "eager", "eager"]):
        raise ValueError("regime labels differ from the public cohort source")
    c_cap = int(value(metrics, "VDHighLimit"))
    if any(int(row["concurrency"]) != c_cap for row in rows):
        raise ValueError("cohort C cap differs from the public metrics")
    categories = [f"CUDA Graph\nFull48 · C={c_cap}", f"Eager\nFull48 · C={c_cap}"]
    off = [value(metrics, "VDGraphOff"), value(metrics, "VDEagerOff")]
    on = [value(metrics, "VDGraphOn"), value(metrics, "VDEagerOn")]
    positions = np.arange(len(categories))
    width = 0.32
    fig, ax = plt.subplots(figsize=(8.4, 4.6), facecolor=PAPER, constrained_layout=True)
    bars_a = ax.bar(positions - width / 2, off, width, color=BLUE, label="Prefix cache off")
    bars_b = ax.bar(positions + width / 2, on, width, color=TEAL, label="Prefix cache on")
    style_ax(ax)
    ax.set_xticks(positions, categories)
    ax.set_ylabel("Makespan MAPE (%)")
    ax.set_title("Execution-regime summaries", loc="left", color=INK,
                 fontsize=16, fontweight="bold", pad=14)
    ax.set_ylim(0, max(off + on) * 1.42)
    ax.legend(frameon=False, ncol=2, loc="upper right")
    for bars in (bars_a, bars_b):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.12,
                    f"{bar.get_height():.2f}%", ha="center", va="bottom", color=INK, fontsize=9)
    ax.text(0, -0.18, "Off/on denotes prefix caching. Descriptive cohorts only; mode and concurrency do not isolate a causal effect.",
            transform=ax.transAxes, color=MUTED, fontsize=8.5)
    return fig, "Execution regime summaries"


def fig6(metrics):
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.8), facecolor=PAPER, constrained_layout=True)
    for ax in axes:
        style_ax(ax)
    ranks = [value(metrics, "VDMlaRankBase"), value(metrics, "VDMlaRankVariant")]
    rank_bars = axes[0].barh(["Base latent rank", "Variant latent rank"], ranks,
                             color=[BLUE, TEAL], height=0.58)
    axes[0].invert_yaxis()
    axes[0].set_title("MLA mutation", loc="left", color=INK, fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Rank")
    axes[0].set_xlim(0, max(ranks) * 1.35)
    label_bars(axes[0], rank_bars, ranks, decimals=0)
    axes[0].text(0, -0.22,
                 f"Bytes/token/rank: {value(metrics, 'VDMlaBytesBase'):,.0f} → {value(metrics, 'VDMlaBytesVariant'):,.0f}",
                 transform=axes[0].transAxes, color=MUTED, fontsize=8)

    delta = value(metrics, "VDPilotDelta")
    axes[1].barh(["Joint 12/02-A1 sensitivity"], [delta], color=CORAL, height=0.42)
    axes[1].set_xlim(0, delta * 1.6)
    axes[1].set_yticks([0], ["Joint 12/02-A1 sensitivity"])
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Simulated makespan delta (ms)")
    axes[1].set_title("Bridge + staged-SMEM intervention", loc="left", color=INK,
                      fontsize=11, fontweight="bold")
    axes[1].text(delta + delta * 0.04, 0, formatted(metrics, "VDPilotDelta"),
                 va="center", color=INK, fontsize=9)
    axes[1].text(0, -0.22,
                 f"Change {value(metrics, 'VDPilotChange'):.2f}% · staged SMEM {value(metrics, 'VDPilotSmem'):,.0f} bytes",
                 transform=axes[1].transAxes, color=MUTED, fontsize=8)
    fig.suptitle("State representation and joint sensitivity", x=0.04, ha="left",
                 color=INK, fontsize=16, fontweight="bold")
    fig.text(0.04, -0.01, "The A1 intervention changes bridge latency and staged SMEM together; the delta cannot be assigned to one factor.",
             color=MUTED, fontsize=8.5)
    return fig, "State representation and joint sensitivity"


def fig7(metrics, ledger):
    assemblies = [
        ("1×A100", "AOne", "a100-sxm4-80gb-1gpu-v5"),
        ("1×H100", "HOne", "h100-pcie-80gb-1gpu-v5"),
        ("4×L40S", "LFour", "l40s-pcie-4gpu-v5"),
    ]
    lineages = [
        ("DeepSeek", "DeepSeek", "DeepSeek-V2-Lite"),
        ("Llama", "Llama", "Meta-Llama-3.1-8B-Instruct"),
        ("Qwen3.6", "Qwen", "Qwen3.6-35B-A3B"),
    ]
    missing = {(item["assembly_id"], item["model_short_name"])
               for item in ledger["stage_b1"]["unobserved_cells"]}
    matrix = np.full((len(assemblies), len(lineages)), np.nan)
    cell_text = {}
    observed_cases = 0
    observed_count = 0
    for row_index, (_, generation, assembly_id) in enumerate(assemblies):
        for col_index, (_, lineage, model_id) in enumerate(lineages):
            base = f"VDStage{generation}{lineage}"
            blind_key, repair_key, cases_key = base + "Blind", base + "Repair", base + "Cases"
            available = all(key in metrics for key in (blind_key, repair_key, cases_key))
            if not available:
                if (assembly_id, model_id) not in missing:
                    raise ValueError("matrix cell is missing without a source unobserved marker")
                cell_text[(row_index, col_index)] = "unobserved"
                continue
            blind, repair, cases = (value(metrics, key) for key in (blind_key, repair_key, cases_key))
            matrix[row_index, col_index] = repair
            observed_cases += int(cases)
            observed_count += 1
            cell_text[(row_index, col_index)] = f"{blind:.2f} → {repair:.2f}\nn={int(cases)}"

    if observed_count + len(missing) != len(assemblies) * len(lineages):
        raise ValueError("observed and unobserved matrix cells do not cover the 3×3 grid")
    if observed_cases != int(value(metrics, "VDTransferCases")):
        raise ValueError("matrix case counts do not sum to the Stage B.1 case total")

    fig, ax = plt.subplots(figsize=(9.4, 5.8), facecolor=PAPER, constrained_layout=True)
    cmap = plt.get_cmap("YlGnBu").copy()
    cmap.set_bad("#e9eeee")
    masked = np.ma.masked_invalid(matrix)
    image = ax.imshow(masked, cmap=cmap, vmin=0, vmax=max(float(np.nanmax(matrix)), 1.0), aspect="auto")
    ax.set_facecolor("#e9eeee")
    ax.set_xticks(np.arange(len(lineages)), [item[0] for item in lineages])
    ax.set_yticks(np.arange(len(assemblies)), [item[0] for item in assemblies])
    ax.set_xlabel("Model lineage")
    ax.set_ylabel("Hardware generation")
    ax.set_title("Stage B.1: v5.1 blind → v5.2 physical closure", loc="left", color=INK,
                 fontsize=16, fontweight="bold", pad=14)
    ax.set_xticks(np.arange(-0.5, len(lineages), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(assemblies), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", bottom=False, left=False)
    for (row_index, col_index), label in cell_text.items():
        color = INK if label == "unobserved" or matrix[row_index, col_index] < np.nanmax(matrix) * 0.58 else "white"
        ax.text(col_index, row_index, label, ha="center", va="center", color=color,
                fontsize=8.5, fontweight="bold" if label != "unobserved" else "normal")
    colorbar = fig.colorbar(image, ax=ax, pad=0.025, shrink=0.82)
    colorbar.set_label("v5.2 makespan MAPE (%)", color=MUTED)
    colorbar.ax.tick_params(colors=MUTED, labelsize=8)
    current = (f"v5.3 ({formatted(metrics, 'VDTransferCases')} cases): "
               f"makespan MAPE {formatted(metrics, 'VDFinalSpan')}%, "
               f"mean Dev12 WMAPE {formatted(metrics, 'VDFinalDev')}%, "
               f"pooled Host6 WMAPE {formatted(metrics, 'VDFinalHost')}%.")
    ax.text(0, -0.19, current + "\nQwen3.6 on 1×A100 and 1×H100 is unobserved.",
            transform=ax.transAxes, color=MUTED, fontsize=8.2)
    return fig, "Stage B.1 three-generation by three-lineage closure"


def fig8(metrics):
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 5.0), facecolor=PAPER, constrained_layout=True)
    for ax in axes:
        style_ax(ax)

    spill = [value(metrics, key) for key in
             ("VDBlindSpill", "VDRepairSpill", "VDFinalSpill", "VDFinalRestore")]
    bars = axes[0].barh(["v5.1 · combined", "v5.2 · combined", "v5.3 · spill", "v5.3 · restore"],
                        spill, color=[CORAL, TEAL, BLUE, GOLD], height=0.56)
    axes[0].invert_yaxis()
    axes[0].set_title("PCIe transfer error", loc="left", color=INK, fontsize=10, fontweight="bold")
    axes[0].set_xlabel("Mean APE (%)")
    axes[0].set_xlim(0, max(spill) * 1.45)
    label_bars(axes[0], bars, spill, "%")

    rates = [value(metrics, "VDSpillLow"), value(metrics, "VDSpillHigh"),
             value(metrics, "VDRestoreLow"), value(metrics, "VDRestoreHigh")]
    rate_labels = ["Spill · lower", "Spill · higher", "Restore · lower", "Restore · higher"]
    rate_colors = [BLUE, BLUE, GOLD, GOLD]
    bars = axes[1].barh(rate_labels, rates, color=rate_colors, height=0.56)
    line_rate = value(metrics, "VDLineRate")
    axes[1].axvline(line_rate, color=INK, linestyle="--", linewidth=1.3)
    axes[1].invert_yaxis()
    axes[1].set_title(f"Observed transfer rates · line {line_rate:.3f} GB/s", loc="left",
                      color=INK, fontsize=9.5, fontweight="bold")
    axes[1].set_xlabel("Payload throughput (GB/s)")
    axes[1].set_xlim(0, line_rate * 1.38)
    for bar, number, color in zip(bars, rates, rate_colors):
        axes[1].text(number - 0.25, bar.get_y() + bar.get_height() / 2,
                     f"{number:.2f}", va="center", ha="right",
                     color="white" if color == BLUE else INK, fontsize=8, fontweight="bold")

    hbm_keys = ["VDBlindHbm", "VDRepairHbm", "VDOrphanAll", "VDProcessAll"]
    hbm_labels = ["Official · v5.1", "Official · v5.2", "Orphan excess removed · all", "vLLM-only · all"]
    hbm = [value(metrics, key) for key in hbm_keys]
    bars = axes[2].barh(hbm_labels, hbm, color=[BLUE, TEAL, CORAL, GOLD], height=0.56)
    axes[2].invert_yaxis()
    axes[2].set_title("Live-HBM denominators", loc="left", color=INK, fontsize=10, fontweight="bold")
    axes[2].set_xlabel("MAPE (%)")
    axes[2].set_xlim(0, max(hbm) * 1.42)
    for bar, number in zip(bars, hbm):
        axes[2].text(number + max(hbm) * 0.025, bar.get_y() + bar.get_height() / 2,
                     f"{number:.4f}%", va="center", color=INK, fontsize=7.5)
    axes[2].text(0, -0.25, f"Separate H100-only diagnostics: orphan {formatted(metrics, 'VDOrphanHopper')}; vLLM-only {formatted(metrics, 'VDProcessHopper')}.",
                 transform=axes[2].transAxes, color=MUTED, fontsize=7.5)

    fig.suptitle("Transfer boundaries and separate HBM diagnostics", x=0.035, ha="left",
                 color=INK, fontsize=16, fontweight="bold")
    fig.text(0.035, -0.02, f"Spill evidence: {int(value(metrics, 'VDSpillCases'))} cases / {int(value(metrics, 'VDSpillDirections'))} directions. Stage C replay remains outside this analytical boundary.",
             color=MUTED, fontsize=8)
    return fig, "Transfer boundaries and HBM diagnostics"


# Stage 6A next-generation designs in ledger order: id, macro stem, display name, color,
# marker and label offset in points. The LPX name takes its rack count from the ledger.
PARETO = (("vr200-hbm4-nvl72", "VrHbmFour", "VR200 + HBM4", BLUE, "o", (-30, 12)),
          ("vr200-hbm5-nvl72", "VrHbmFive", "VR200 + HBM5", VIOLET, "s", (18, -14)),
          ("openai-zhbm-lpddr-rack72", "OpenAi", "OpenAI zHBM + LPDDR", GOLD, "D", (14, -24)),
          ("aws-zhbm-4x3-rack72", "AwsFourByThree", "AWS zHBM 4×3", TEAL, "^", (16, 12)),
          ("nvidia-zhbm-2x2-1h-rack256", "NvidiaTwoByTwo", "NVIDIA zHBM 2×2 1H", "#46525d", "v", (-14, -28)),
          ("lpx-sram-10rack-2560lpu", "LpxTenRack", "LPX SRAM · {racks} racks", CORAL, "P", (18, 26)))


def max_front(points):
    """Maximize tokens/s/user and tokens/s/W; exact ties both survive."""
    front = [(x, i) for i, x, y in points
             if not any(a >= x and b >= y and (a > x or b > y) for _, a, b in points)]
    return [i for _, i in sorted(front)]


def pareto_names(metrics):
    racks = formatted(metrics, "VDParetoLpxRacks").split()[0]
    return [name.format(racks=racks) for _, _, name, _, _, _ in PARETO]


def fig9(metrics, ledger):
    p = ledger["power_pareto_v54"]
    if p["claim_tier"] != "analytical_dse" or p["hw_order"] != [row[0] for row in PARETO]:
        raise ValueError("power-Pareto grade or design order differs from the public ledger")
    points = p["points"]
    if len(points) != int(value(metrics, "VDParetoValid")):
        raise ValueError("power-Pareto census differs from the public metrics")
    combined = []
    for index, point in enumerate(points):
        x, y = point["views"]["combined"]["x"], point["views"]["combined"]["y"]
        if point["index"] != index or point["hw_arch_id"] not in p["hw_order"] or not (
                np.isfinite(x) and np.isfinite(y) and x > 0 and y > 0):
            raise ValueError("invalid public power-Pareto point")
        combined.append((index, x, y))
    if max_front([(0, 1, 2), (1, 2, 1), (2, 1, 1), (3, 1, 2)]) != [0, 3, 1]:
        raise ValueError("maximizing Pareto self-check failed")
    front = max_front(combined)
    if front != p["frontier"]["global"]["combined"] or len(front) != int(value(metrics, "VDParetoFrontierPoints")):
        raise ValueError("stored global frontier disagrees with recomputation")
    best = {}
    for hw, stem, *_ in PARETO:
        rows = [(x, y) for i, x, y in combined if points[i]["hw_arch_id"] == hw]
        x, y = value(metrics, f"VDPareto{stem}CombEffUser"), value(metrics, f"VDPareto{stem}CombEff")
        top = max(rows, key=lambda row: row[1])
        if top != (x, y):
            raise ValueError("per-design best efficiency differs from the ledger: " + hw)
        best[hw] = (x, y, formatted(metrics, f"VDPareto{stem}CombEff").split()[0])

    fig, ax = plt.subplots(figsize=(10.2, 6.6), facecolor=PAPER)
    fig.subplots_adjust(left=0.085, right=0.885, top=0.79, bottom=0.165)
    style_ax(ax)
    ax.grid(axis="both", which="major", color=GRID, linewidth=0.8)
    ax.spines["left"].set_visible(True)
    ax.spines["left"].set_color(GRID)
    names = pareto_names(metrics)
    for number, ((hw, _, _, color, marker, _), name) in enumerate(zip(PARETO, names), 1):
        rows = [(x, y) for i, x, y in combined if points[i]["hw_arch_id"] == hw]
        ax.scatter([r[0] for r in rows], [r[1] for r in rows], s=17, marker=marker, color=color,
                   alpha=0.55, linewidths=0, zorder=2, label=f"#{number} {name}")
    line = [points[i]["views"]["combined"] for i in front]
    ax.plot([r["x"] for r in line], [r["y"] for r in line], color=INK, lw=1.3, ls="--", zorder=3,
            label=f"Global Pareto frontier · {len(front)} points")
    labels = []
    for number, (hw, _, _, color, marker, offset) in enumerate(PARETO, 1):
        x, y, text = best[hw]
        ax.scatter([x], [y], s=72, marker=marker, facecolors=color, edgecolors=INK, linewidths=0.9, zorder=4)
        labels.append(ax.annotate(f"#{number}  {text}", (x, y), xytext=offset, textcoords="offset points",
                                  fontsize=9, color=INK, zorder=5,
                                  bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "none", "alpha": 0.9},
                                  arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.7,
                                              "shrinkA": 0, "shrinkB": 3.5}))
    band = value(metrics, "VDParetoSlaBand")
    ax.axvline(band, color=MUTED, lw=0.9, ls=":", zorder=1)
    xs, ys = [x for _, x, _ in combined], [y for _, _, y in combined]
    ax.set(xscale="log", yscale="log", xlim=(min(xs) / 1.5, max(xs) * 1.9), ylim=(min(ys) / 2.2, max(ys) * 2.6))
    labels.append(ax.text(band * 0.93, ax.get_ylim()[0] * 1.35, f"≥{formatted(metrics, 'VDParetoSlaBand')}",
                          rotation=90, ha="right", va="bottom", fontsize=8.5, color=MUTED))
    ax.set_xlabel("Interactivity: tokens/s per user (log)")
    ax.set_ylabel("Efficiency: tokens/s per W (log)")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda number, _: f"{number:,.0f}" if number >= 1 else f"{number:g}"))
        axis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.xaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    megawatt = ax.secondary_yaxis("right", functions=(lambda y: y * 1e6, lambda y: y / 1e6))
    megawatt.set_ylabel("tokens/s per MW (log)", color=MUTED)
    megawatt.tick_params(colors=MUTED, labelsize=9)
    megawatt.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda number, _: next((f"{number / scale:g}{unit}" for scale, unit in ((1e6, "M"), (1e3, "k"))
                                if number >= scale), f"{number:g}")))
    megawatt.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    megawatt.spines["right"].set_visible(False)
    handles, legend_names = ax.get_legend_handles_labels()
    handles.append(Line2D([], [], marker="o", color="none", markerfacecolor="white", markeredgecolor=INK,
                          markeredgewidth=0.9, markersize=7))
    legend_names.append("Per-design maximum tokens/s/W (labeled)")
    legend = ax.legend(handles, legend_names, loc="lower left", bbox_to_anchor=(0, 1.02), ncols=3,
                       frameon=False, fontsize=8.6, handletextpad=0.35, columnspacing=1.1, borderaxespad=0,
                       markerscale=1.2)
    fig.text(0.085, 0.975, "Power-Pareto of six next-generation rack designs", color=INK,
             fontsize=16, fontweight="bold", ha="left", va="top")
    fig.text(0.085, 0.035,
             f"Combined prefill+decode view · {formatted(metrics, 'VDParetoValid').split()[0]} valid of "
             f"{formatted(metrics, 'VDParetoEvaluated').split()[0]} evaluated operating points · ISL "
             f"{formatted(metrics, 'VDParetoIslK').split()[0]}K / OSL {formatted(metrics, 'VDParetoOslK').split()[0]}K / "
             f"prefix hit {formatted(metrics, 'VDParetoPrefixHit').split()[0]}%.\n"
             "Analytical forward prediction on declared twins (analytical_dse); no silicon of these systems was measured.",
             color=MUTED, fontsize=8.6, ha="left", va="bottom")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = [text.get_window_extent(renderer) for text in labels]
    keep_out = [legend.get_window_extent(renderer)]
    axes_box = ax.get_window_extent(renderer)
    for i, box in enumerate(boxes):
        if not (axes_box.x0 <= box.x0 and box.x1 <= axes_box.x1 and axes_box.y0 <= box.y0 and box.y1 <= axes_box.y1):
            raise ValueError("power-Pareto label leaves the plot: " + labels[i].get_text())
        for other in boxes[i + 1:] + keep_out:
            if box.overlaps(other):
                raise ValueError("power-Pareto label bounding boxes overlap: " + labels[i].get_text())
    hidden = set()
    for axes in (ax, megawatt):
        # Matplotlib keeps Text objects for logarithmic ticks it does not draw.
        for axis in (axes.xaxis, axes.yaxis):
            low, high = sorted(axis.get_view_interval())
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if not low <= tick.get_loc() <= high:
                    hidden.update((tick.label1, tick.label2))
    for text in fig.findobj(matplotlib.text.Text):
        if text in hidden or not text.get_visible() or not text.get_text():
            continue
        box = text.get_window_extent(renderer)
        if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.x1 + 1 or box.y1 > fig.bbox.y1 + 1:
            raise ValueError("text extends beyond the canvas: " + text.get_text())
    fig.label_boxes = len(boxes)
    return fig, "Power-Pareto of six next-generation rack designs"


def save_vector(figure, path, title, ledger_sha):
    subject = "HAT guide figure generated from projected public metrics; ledger SHA-256 " + ledger_sha
    with plt.rc_context({"pdf.fonttype": 42}):
        figure.savefig(path.with_suffix(".pdf"), bbox_inches="tight", facecolor=PAPER,
                       metadata={"Title": title, "Author": None, "Creator": "HAT guide evidence charts",
                                 "Subject": subject, "CreationDate": None, "ModDate": None})
    with plt.rc_context({"svg.hashsalt": "hat-guide-" + path.stem, "svg.fonttype": "path"}):
        figure.savefig(path.with_suffix(".svg"), bbox_inches="tight", facecolor=PAPER,
                       metadata={"Title": title, "Date": None, "Creator": "HAT guide evidence charts",
                                 "Description": subject, "Format": None, "Type": None})
    text = path.with_suffix(".svg").read_text(encoding="utf-8")
    if "<dc:date>" in text or ledger_sha not in text:
        raise SystemExit("SVG metadata must be undated and ledger-bound: " + path.stem)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    ledger_bytes = args.ledger.read_bytes()
    ledger_sha = hashlib.sha256(ledger_bytes).hexdigest()
    ledger = json.loads(ledger_bytes)
    metrics = json.loads(args.metrics.read_bytes())
    figures = [lambda m: fig1(m, ledger), fig2, fig3, fig4,
               lambda m: fig5(m, ledger), fig6, lambda m: fig7(m, ledger), fig8,
               lambda m: fig9(m, ledger)]
    vector = {9}
    patterns = [re.compile(pattern) for pattern in
                json.loads((ROOT / "guide-spec.json").read_text(encoding="utf-8"))["forbid_patterns"]]
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"ledger_sha256": ledger_sha, "dpi": 300, "figures": []}
    for index, render in enumerate(figures, 1):
        figure, title = render(metrics)
        path = args.output / f"fig{index}.png"
        figure.savefig(path, dpi=300, bbox_inches="tight", facecolor=PAPER,
                       metadata={"Title": title, "Description": "HAT guide figure generated from projected public metrics.",
                                 "figure_id": f"fig{index}", "ledger_sha256": ledger_sha})
        extra = {}
        if index in vector:
            save_vector(figure, path, title, ledger_sha)
            for suffix in (".pdf", ".svg"):
                raw = path.with_suffix(suffix).read_bytes()
                text = raw.decode("latin1")
                if any(pattern.search(text) for pattern in patterns):
                    raise SystemExit(f"forbidden public text in {path.with_suffix(suffix).name}")
                extra[suffix[1:] + "_sha256"] = hashlib.sha256(raw).hexdigest()
            extra["label_boxes_checked"] = figure.label_boxes
            extra["label_bbox_overlaps"] = 0
            extra["frontier_recomputed"] = True
        plt.close(figure)
        with Image.open(path) as image:
            dpi = image.info.get("dpi", (0, 0))
            if image.info.get("ledger_sha256") != ledger_sha or tuple(round(x) for x in dpi) != (300, 300):
                raise SystemExit(f"PNG metadata or resolution check failed: {path.name}")
            item = {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "width": image.width, "height": image.height,
                    "dpi": [round(dpi[0]), round(dpi[1])], "ledger_sha256": image.info["ledger_sha256"], **extra}
        report["figures"].append(item)
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()

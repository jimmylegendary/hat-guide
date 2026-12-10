#!/usr/bin/env python3
"""Project the approved public fields from a pinned HAT paper ledger."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def tokens(pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError(f"invalid JSON pointer: {pointer!r}")
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer[1:].split("/")]


def get_pointer(value, pointer):
    for part in tokens(pointer):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def leaves(value, pointer=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, pointer + "/" + str(key).replace("~", "~0").replace("/", "~1"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from leaves(child, pointer + "/" + str(index))
    else:
        yield pointer, value


def set_pointer(root, source, pointer, value):
    parts = tokens(pointer)
    current = root
    source_current = source
    for offset, part in enumerate(parts):
        last = offset == len(parts) - 1
        if isinstance(source_current, dict):
            source_child = source_current[part]
            if not isinstance(current, dict):
                raise ValueError(f"source object became a non-object at {pointer}")
            if last:
                if part in current and current[part] != value:
                    raise ValueError(f"conflicting allowlist value at {pointer}")
                current[part] = value
            else:
                wanted = list if isinstance(source_child, list) else dict
                if part not in current:
                    current[part] = wanted()
                elif not isinstance(current[part], wanted):
                    raise ValueError(f"incompatible allowlist paths at {pointer}")
                current = current[part]
            source_current = source_child
        elif isinstance(source_current, list):
            if not part.isdigit():
                raise ValueError(f"expected array index at {pointer}")
            index = int(part)
            source_child = source_current[index]
            if not isinstance(current, list):
                raise ValueError(f"source array became a non-array at {pointer}")
            while len(current) <= index:
                current.append(None)
            if last:
                if current[index] is not None and current[index] != value:
                    raise ValueError(f"conflicting allowlist value at {pointer}")
                current[index] = value
            else:
                wanted = list if isinstance(source_child, list) else dict
                if current[index] is None:
                    current[index] = wanted()
                elif not isinstance(current[index], wanted):
                    raise ValueError(f"incompatible allowlist paths at {pointer}")
                current = current[index]
            source_current = source_child
        else:
            raise ValueError(f"incompatible allowlist paths at {pointer}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="JSON exported with git show at the approved commit")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--expected-source-sha256", required=True)
    parser.add_argument("--proof", type=Path, help="write the private source digest and equality count outside the repo")
    args = parser.parse_args()

    source_bytes = args.source.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    if source_sha != args.expected_source_sha256.lower():
        raise SystemExit("source ledger SHA-256 does not match the approved receipt")
    source = json.loads(source_bytes)
    spec = json.loads(args.spec.read_bytes())
    if source.get("schema_version") != "hat-paper-v5-ledger/v1":
        raise SystemExit("unexpected source ledger schema")
    ledger_artifact_ids = {item["id"] for item in spec.get("artifacts", [])
                           if item.get("path") == args.output.as_posix() or item.get("path") == "data/hat-guide-ledger.json"}
    if len(ledger_artifact_ids) != 1:
        raise SystemExit("spec must declare one projected ledger artifact")
    artifact_id = next(iter(ledger_artifact_ids))

    projected = {"schema_version": "hat-guide-public-ledger/v1"}
    checked = []
    for binding in spec.get("metrics", []):
        if binding.get("artifact") != artifact_id:
            raise SystemExit(f"metric uses undeclared projected artifact: {binding.get('macro')}")
        destination = binding["pointer"]
        source_pointer = binding.get("source_pointer", destination)
        value = get_pointer(source, source_pointer)
        set_pointer(projected, source, destination, value)
        if get_pointer(projected, destination) != value:
            raise SystemExit(f"allowlisted value changed: {binding['macro']}")
        checked.append((binding["macro"], source_pointer, destination))

    extra_pointers = [
        "/stage_b1/audit/canonical_4xa100_72case_non_regression/zero_bit_sections/kpi_gates",
        "/stage_b1/audit/canonical_4xa100_72case_non_regression/zero_bit_sections/cases",
        "/stage_b1/audit/canonical_4xa100_72case_non_regression/full_file_exact_match",
        "/stage_b1/unobserved_cells",
        "/stage_b_complete/provenance/measurement",
        "/stage_b_complete/provenance/publication",
        "/dse_evidence/sources/matrix",
        "/dse_evidence/sources/tiers",
    ]
    for family in ("dense_gqa", "hybrid_gdn_moe", "mla_rank512", "mla_rank256"):
        base = f"/state_scaling_laws/curves/{family}"
        for field in ("tokens_per_page", "kv_bytes_per_token_per_rank", "aligned_page_bytes", "active_recurrent_bytes"):
            extra_pointers.append(f"{base}/{field}")
        for index, point in enumerate(get_pointer(source, base + "/points")):
            for field in ("tokens", "pages"):
                extra_pointers.append(f"{base}/points/{index}/{field}")
    for cohort_index in (6, 7, 14, 15):
        for field in ("execution_mode", "concurrency", "kv_key", "partition"):
            extra_pointers.append(f"/regime_breakdowns/cohorts/{cohort_index}/{field}")
    # Stage 6A power-Pareto (analytical_dse): grade, design ids, combined-view chart
    # coordinates, global frontiers and each optimum's record index and enumerated cells.
    pareto = "/power_pareto_v54"
    extra_pointers += [f"{pareto}/{field}" for field in (
        "claim_tier", "evidence_boundary", "model_id", "workload/mtp_enabled",
        "hw_order", "views", "enumerations/tier_placement", "enumerations/sharding_mode")]
    views = get_pointer(source, pareto + "/views")
    for index, _ in enumerate(get_pointer(source, pareto + "/points")):
        extra_pointers += [f"{pareto}/points/{index}/{field}" for field in
                           ("index", "hw_arch_id", "views/combined/x", "views/combined/y")]
    for view in views:
        extra_pointers.append(f"{pareto}/frontier/global/{view}")
        extra_pointers += [f"{pareto}/optimal/global/{view}/best_tok_per_w/{field}"
                           for field in ("record_index", "hw_arch_id")]
        for hw in get_pointer(source, pareto + "/hw_order"):
            extra_pointers += [f"{pareto}/optimal/{hw}/{view}/best_tok_per_w/{field}" for field in
                               ("record_index", "pd_ratio_label", "tier_placement", "sharding_mode")]
    for band in (4, 5, 6):
        extra_pointers += [f"{pareto}/sla_global/combined/{band}/{field}" for field in
                           ("band", "architectures", "best_tok_per_w/hw_arch_id")]
    for pointer in extra_pointers:
        value = get_pointer(source, pointer)
        set_pointer(projected, source, pointer, value)
        if get_pointer(projected, pointer) != value:
            raise SystemExit(f"allowlisted evidence changed: {pointer}")

    payload = (json.dumps(projected, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    public_text = payload.decode("utf-8")
    forbidden = (
        r"(?i)/h\x6fme/", r"100\x2e103\x2e147\x2e31",
        r"(?i)\bw\x6b\x73_[a-z0-9_-]+", r"(?i)\bs\x72v_[a-z0-9_-]+",
        r"(?i)[a-z0-9._%+-]+@[a-z0-9.-]+\x2e[a-z]{2,}",
        r"(?i)(?:fonts\x2egoogleapis\x2ecom|fonts\x2egstatic\x2ecom|cdn\x2e[a-z0-9.-]+)",
    )
    if any(re.search(pattern, public_text) for pattern in forbidden):
        raise SystemExit("projected ledger contains a forbidden public string")
    source_numbers = {pointer: value for pointer, value in leaves(source)
                      if isinstance(value, (int, float)) and not isinstance(value, bool)}
    projected_numbers = {pointer: value for pointer, value in leaves(projected)
                         if isinstance(value, (int, float)) and not isinstance(value, bool)}
    if any(pointer not in source_numbers or source_numbers[pointer] != value
           for pointer, value in projected_numbers.items()):
        raise SystemExit("projected numeric leaf differs from its exact source pointer")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(payload)

    report = {
        "source_sha256": source_sha,
        "projected_sha256": hashlib.sha256(payload).hexdigest(),
        "direct_metric_bindings": len(checked),
        "extra_evidence_pointers": len(extra_pointers),
        "exact_value_matches": len(checked) + len(extra_pointers),
        "allowlist_pointer_count": len(checked) + len(extra_pointers),
        "numeric_leaf_paths": len(projected_numbers),
        "numeric_leaf_exact_matches": len(projected_numbers),
        "output_bytes": len(payload),
    }
    if args.proof:
        args.proof.parent.mkdir(parents=True, exist_ok=True)
        args.proof.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

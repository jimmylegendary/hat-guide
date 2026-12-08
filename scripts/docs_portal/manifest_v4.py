"""Canonical authoring contract for the twelve deep-documentation shards."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
PACKS = [json.loads((HERE / f"pack_{letter}.json").read_text()) for letter in "ab"]
LEGACY = {p["slug"]: p for pack in PACKS for p in pack["pages"]}

# Grouped in publication order. A slash starts a group for the following leaves.
SHARD_PATHS = (
    "index getting-started/ overview quickstart ecosystem-map",
    "concepts/ multi-fidelity canonical-execution-path two-number-resource-model epistemic-hygiene glossary",
    "design/ vllm-oot-integration privateuse1-meta-capture ir-lowering-pipeline host-v1-cpu-model",
    "design/ cuda-graph-eager-and-cupti collectives-and-parallelism granularity-providers hardware/ hw-schema-overview",
    "hardware/ sm-alu-isa-fields hat-graph-and-composition pcie-nvlink-fabric-negotiation l2-and-scratchpad-pools plausibility-committee",
    "hardware/ catalog-and-custom-silicon resource-plane/ architecture two-number-invariants-and-oom-proof hbm-accounting-and-kv-sizing event-ledger-and-snapshots",
    "kernels/ folded-tiling-and-roofline zigzag-oracle-and-mac-proofs service-work-and-unfolded-trace dense-attention-and-gdn",
    "kernels/ deepseek-mla moe-and-deepep custom-kernel-tutorial sequence/ lineage-state-laws hma-528-token-hybrid-derivation",
    "sequence/ kv-manager-and-vllm26-connector agentic-multiturn-scheduling four-tier-memory-spill pcie-24dir-spill-physics benchmarks/ hat-plane-workbench",
    "benchmarks/ hat-validation-harness v5-a100-corpus stage-b1-cross-generation blind-lock-v51-to-v52-postmortem codesign-studies-and-roadmap",
    "reference/ python-api api-hat-schema api-hat-rp-and-ports api-hatir api-hattorch",
    "reference/ api-hat-sequence-and-validation schemas-and-configs cli-and-operations evidence-explorer publications-and-downloads",
)
NEW = {
    "cuda-graph-eager-and-cupti": ("hattorch", "L2", "host_v1_lanes"),
    "pcie-nvlink-fabric-negotiation": ("hat-schema", "L2", "hw_level_graph"),
    "two-number-invariants-and-oom-proof": ("hat-rp", "L1", "two_number_os"),
    "zigzag-oracle-and-mac-proofs": ("hatir", "L2", "folded_unfolded_chakra"),
    "hma-528-token-hybrid-derivation": ("hat-sequence", "L1 / L2", "lineage_state_hma"),
    "pcie-24dir-spill-physics": ("hat-sequence", "L2", "four_tier_spill"),
    "blind-lock-v51-to-v52-postmortem": ("hat-validation", "L2", "validation_4arm"),
    "api-hat-schema": ("hat-schema", "L2", "schema_layers"),
    "api-hat-rp-and-ports": ("hat-rp", "L1", "two_number_os"),
    "api-hatir": ("hatir", "L2", "ir_lowering"),
    "api-hattorch": ("hattorch", "L1 / L2", "capture_meta"),
    "api-hat-sequence-and-validation": ("hat-sequence · hat-validation", "L1 / L2", "validation_4arm"),
}


def manifest():
    pages = {}
    for shard, paths in enumerate(SHARD_PATHS, 1):
        prefix = ""
        for leaf in paths.split():
            if leaf.endswith("/"):
                prefix = leaf
                continue
            slug = prefix + leaf
            if slug in LEGACY:
                meta = {k: LEGACY[slug][k] for k in
                        ("group", "zoom", "package", "fidelity", "diagram_id", "charts", "walkthrough")}
            else:
                package, fidelity, diagram_id = NEW[leaf]
                meta = dict(group=prefix[:-1], zoom="Z3", package=package, fidelity=fidelity,
                            diagram_id=diagram_id, charts=[], walkthrough=None)
            tier = "full"
            if leaf in ("index", "publications-and-downloads"):
                tier = "hub"
            elif leaf == "evidence-explorer":
                tier = "explorer"
            pages[slug] = dict(slug=slug, shard=shard, is_new=slug not in LEGACY, depth_tier=tier, **meta)
    return pages


PAGES = manifest()
TIER_LIMITS = {
    "full": dict(ko_chars=16500, ko_words=2900, en_chars=23000, en_words=3200,
                 min_h2=6, min_h3=12, min_tables=3, min_math=2, min_code=3, min_callouts=2),
    "hub": dict(ko_chars=12000, ko_words=2100, en_chars=16500, en_words=2300,
                min_h2=5, min_h3=6, min_tables=2, min_math=0, min_code=1, min_callouts=1),
    "explorer": dict(ko_chars=6000, ko_words=1050, en_chars=8200, en_words=1100,
                     min_h2=3, min_h3=4, min_tables=1, min_math=0, min_code=1, min_callouts=1),
}
PINNED_COMMITS = {
    "../hat-plane-rp2": "dc39a6381b74611234b6a64093dff6eb86f3e698",
    "../hat-rp": "4f9c1569cc35c516161ce2431dbdeecff1738c66",
    "../hat-schema": "c89f1940eb86b6e4b281bea702f67c9dbe9a6e44",
    "../hat-sequence": "02aa6957181043854f6ac7c66f04f29930ebb75e",
    "../hat-system": "d6204be05dde90148b7cd223e7b02d2659d930bb",
    "../hat-validation": "511b7b1ecb470439fcf8ac79f3cfd0b8e91e9e2c",
    "../hatir": "9c399f0157476295e255d6767ed73ef0e4f325af",
    "../hattorch": "da64c6808aac72f629cd33fc8b298504b5f4192f",
}
PHASE43_COMMITS = {
    "../hat-plane-rp2": "a8651d9ffa776dc7118548b5a579cf9c5eadffb6",
    "../hat-rp": "58788c360076bbdbbe4dac6d9ae02689761453de",
    "../hat-schema": "c89f1940eb86b6e4b281bea702f67c9dbe9a6e44",
    "../hat-sequence": "02aa6957181043854f6ac7c66f04f29930ebb75e",
    "../hat-system": "cca191f8086ff0fcf482f5c0ce8908eeeeb0558d",
    "../hat-validation": "1b534ed697d73810c43414af6e1dd499e4429590",
    "../hatir": "4de90eafcc584fd1919ee22050be239f2b818f90",
    "../hattorch": "69d9c67bdbf07c830a434254b6ccfc558ff3d305",
}
PREFIXES = {n: f"s{n:02}." for n in range(1, 13)}
# Source packages assigned to each authoring shard. The Python API hub spans all eight.
ALLOWED_REPOS = {
    n: frozenset("../" + name for name in names.split())
    for n, names in enumerate((
        "hat-system hat-schema hattorch hatir",
        "hat-validation hattorch hat-rp hatir hat-schema",
        "hattorch hatir",
        "hattorch hatir hat-schema",
        "hat-schema hatir",
        "hat-schema hat-rp",
        "hatir",
        "hatir hat-sequence",
        "hat-sequence hattorch hat-plane-rp2",
        "hat-validation hat-plane-rp2",
        "hat-system hat-schema hat-rp hat-sequence hatir hattorch hat-validation hat-plane-rp2",
        "hat-sequence hat-validation hat-plane-rp2 hat-schema hatir hattorch",
    ), 1)
}
SPEC = json.loads((ROOT / "guide-spec.json").read_text())
BASE_REFS = {r["id"]: r for r in SPEC["code_refs"] if not r["id"].startswith(tuple(PREFIXES.values()))}
MACROS = {r["macro"] for r in SPEC["metrics"] + SPEC["derived_metrics"]}


def symbol_keys(record):
    return {(record["repo"], record["commit"], record["path"], s) for s in record["symbols"]}


BASE_SYMBOLS = set().union(*(symbol_keys(r) for r in BASE_REFS.values()))


def existing_bindings(slug):
    raw = json.dumps(LEGACY.get(slug, {}), ensure_ascii=False)
    return (set(re.findall(r'"code_ref": "([^"]+)"', raw)),
            set(re.findall(r'\[\[(VD\w+)\]\]', raw)))

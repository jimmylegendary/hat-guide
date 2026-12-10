"""Evaluate one MLA and one MoE example on the pinned 4×A100 system twin.

Pass the examples directory of the pinned hat-schema checkout. The system twin
defaults to the canonical 4×A100 HGX twin of that directory; ``--twin`` selects
another twin relative to the same directory. Use the HATIR environment matching
the guide specification and its native math pin. The printed times are
analytical examples, not measurements.
"""

import argparse
import json
from pathlib import Path

from hat_schema.composition import resolve_twin_bundle
from hatir.builders.deepep import (
    DeepEPUnsupportedBoundary,
    derive_deep_ep_contract,
    k_deep_ep,
)
from hatir.builders.mla import k_mla_decode_latent_attn
from hatir.builders.moe import k_fused_moe
from hatir.canonical_graph_evaluator import resolve_rank_hardware


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="hat-schema examples directory")
    parser.add_argument("--twin", default="systems/hgx-a100-4gpu.hw",
                        help="system twin relative to the examples directory")
    args = parser.parse_args()
    bundle = args.bundle
    twin = resolve_twin_bundle(bundle / args.twin, bundle_root=bundle).to_dict()
    ranks, _, _ = resolve_rank_hardware(twin, tp_size=4)
    hardware = ranks[0]

    mla = k_mla_decode_latent_attn(
        hardware, [1, 16, 576], [128, 1, 576], num_splits=1
    )
    moe = k_fused_moe(
        hardware,
        hidden_shape=[1, 2048],
        w1_shape=[64, 1024, 2048],
        w2_shape=[64, 2048, 512],
        topk_weights_shape=[1, 2],
        topk_ids_shape=[1, 2],
        top_k=2,
    )
    report = {}
    for name, plan in [("MLA", mla), ("MoE", moe)]:
        assert plan.derived.kernel_time_us > 0 and plan.derived.total_backing_bytes > 0
        report[name] = {
            "stages": [stage.stage_id for stage in plan.stages],
            "analytical_us": plan.derived.kernel_time_us,
            "backing_bytes": plan.derived.total_backing_bytes,
        }

    attrs = dict(
        path="ht",
        direction="dispatch",
        ep_size=1,
        num_experts=64,
        top_k=2,
        use_fp8_dispatch=False,
        dtype_bytes=2,
    )
    shape = [4, 2048]
    contract = derive_deep_ep_contract(hardware, shape, **attrs)
    try:
        k_deep_ep(hardware, shape, **attrs)
    except DeepEPUnsupportedBoundary as exc:
        assert exc.contract == contract
        report["DeepEP"] = {"boundary": exc.boundary, "layout": contract.layout}
    else:
        raise AssertionError("DeepEP returned a cost")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

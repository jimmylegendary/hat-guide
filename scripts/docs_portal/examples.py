"""Small, independently reproducible examples for the portal's code panels."""

# Each pair shows the same contract in two forms. Example inputs are synthetic.
EXAMPLES = {
    "capture": [
        ("Python", 'invocation = {"op": "attention", "shape": [1, 16, 576], "dtype": "bf16"}\nassert invocation["shape"][-1] == 576'),
        ("JSON", '{"op": "attention", "shape": [1, 16, 576], "dtype": "bf16"}'),
    ],
    "kernel": [
        ("CLI", "python docs/examples/kernel_costs.py ../hat-schema/examples"),
        ("Python", 'plan = k_mla_decode_latent_attn(\n    hardware, [1, 16, 576], [128, 1, 576], num_splits=1\n)\nprint(plan.derived.total_backing_bytes)'),
    ],
    "resource": [
        ("Python", 'capacity = 8 * 2**30\nnominal = 2 * 2**30\nphysical = 0\nblocks = (capacity - nominal) // (512 * 2**10)\nassert blocks == 12288'),
        ("JSON", '{"tier": "HBM", "capacity_GiB": 8, "nominal_GiB": 2, "physical_B": 0, "block_KiB": 512}'),
    ],
    "host": [
        ("Python", "host_ready_us, device_free_us = 12, 18\nstart_us = max(host_ready_us, device_free_us)\nexposed_host_us = max(0, host_ready_us - device_free_us)"),
        ("JSON", '{"host_ready_us": 12, "device_free_us": 18, "start_us": 18}'),
    ],
    "hardware": [
        (".hw · YAML", "target: example-core\ncapacity_bytes:\n  l2: 4194304\n  l1_per_scheduler: 16384\nsm_count: 8\nschedulers_per_sm: 4"),
        ("Python", "l2_bytes = 4 * 2**20\nreserved = 8 * 4 * (16 * 2**10)\npersistent = max(0, l2_bytes - reserved)"),
    ],
    "state": [
        ("Python", "tokens, page_tokens, page_bytes = 33, 16, 4096\npages = (tokens + page_tokens - 1) // page_tokens\nassert pages * page_bytes == 12288"),
        ("JSON", '{"tokens": 33, "page_tokens": 16, "page_bytes": 4096, "pages_per_rank": 3}'),
    ],
    "residual": [
        ("Python", "observed = [12, 8]\npredicted = [10, 10]\nresiduals = [p - o for p, o in zip(predicted, observed)]\nwmape = sum(map(abs, residuals)) / sum(observed)\nassert sum(residuals) == 0 and wmape == 0.2"),
        ("JSON", '{"observed_us": [12, 8], "predicted_us": [10, 10], "signed_total_us": 0, "WMAPE": 0.2}'),
    ],
    "spill": [
        ("Python", "payload_B, rate_Bps = 64 * 2**20, 16 * 10**9\ntransfer_s = payload_B / rate_Bps\n# Add setup time for the selected direction."),
        ("JSON", '{"direction": "D2H", "payload_MiB": 64, "assumed_GBps": 16}'),
    ],
    "evidence": [
        ("CLI", "python -m json.tool data/hat-guide-ledger.json"),
        ("Python", 'import json\nfrom pathlib import Path\nspec = json.loads(Path("guide-spec.json").read_text())\nprint([(r["id"], r["symbols"]) for r in spec["code_refs"]])'),
    ],
    "moe": [
        ("Python", "expert_ids = [[0, 2], [0, 1], [0, 2]]\ncounts = [sum(e in route for route in expert_ids) for e in range(3)]\nassert counts == [3, 1, 2]"),
        ("JSON", '{"top_k": 2, "tokens": 3, "assignments": 6, "expert_counts": [3, 1, 2]}'),
    ],
}

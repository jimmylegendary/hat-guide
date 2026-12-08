# HAT Guide

A bilingual field guide to the Hardware Abstraction Toolkit for LLM serving and silicon co-design. Follow a vLLM request through the hardware twin, then inspect the kernel and state contracts behind the timing estimate.

[한국어 기술 문서](https://jimmylegendary.github.io/hat-guide/) · [English documentation](https://jimmylegendary.github.io/hat-guide/en/) · [웹 프레젠터](https://jimmylegendary.github.io/hat-guide/deck/) · [English presentation](https://jimmylegendary.github.io/hat-guide/deck/en.html)

The v5.3 static site in `docs/` contains 56 documents in each language (112 documents and two web presentations in total) across nine sections, with a full-text index, code and metric references, Python API, schema and CLI references, editable PowerPoint slides, slide PDFs and whitepaper PDFs in both languages. Reading levels Z0–Z3 move from an overview to implementation contracts. Fidelity levels L1–L3 specify the evidence required for a model claim. L3 causal replay is planned.

## Run the kernel example

In the pinned HATIR environment, run the following command from this repository with the matching hat-schema checkout alongside it. The example resolves the A100 twin and compares the stages, backing traffic and analytical times of MLA and fused MoE. It also checks the explicit DeepEP cost exception.

```sh
python docs/examples/kernel_costs.py ../hat-schema/examples
```

## Evidence

The public projection is in `data/hat-guide-ledger.json`. The Veridraft contract in `guide-spec.json` binds display values to JSON pointers and code references to fixed Git commits. Full48 and Window16 make up the 4×A100 physical error cohort. The canonical regression set and Stage B transfer study have separate denominators. The v5.1 blind prediction and v5.2/v5.3 post-observation revisions use the same Stage B receipts.

With Veridraft 0.7.0 and the pinned source repositories available as siblings, use the metrics-only build to regenerate both documentation editions from the twelve tracked chapter shards in `scripts/docs_portal/shards/`. The two web decks are preserved during regeneration. Commit the rendered site and inputs before the sealed build. Set BUILD_DIR to a writable directory outside the checkout.

```sh
python3 -m veridraft compile-guide guide-spec.json --data-dir "$BUILD_DIR/bootstrap" --worktree --emit-metrics-only
python3 scripts/docs_portal/build.py "$BUILD_DIR/bootstrap/metrics.json" --shards-dir scripts/docs_portal/shards
# Review and commit the generated site before sealing.
python3 -m veridraft compile-guide guide-spec.json --data-dir "$BUILD_DIR/sealed"
```

Run `python3 scripts/publication_check.py` to inspect decoded text, PNG metadata, PDF text and metadata, and Office XML including embedded workbooks. The scanner distinguishes the original illustration’s signed C2PA manifest and Office template fields from cloud instance identifiers. It checks the location of every permitted Office GUID.

The sealed build checks local navigation, zoom transitions, bilingual evidence parity, publication filters and the length of each downloadable edition. It writes the provenance report and an offline gallery into the build directory.

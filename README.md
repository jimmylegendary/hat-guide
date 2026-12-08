# HAT Guide

A bilingual field guide to the Hardware Abstraction Toolkit for LLM serving and silicon co-design. Follow a vLLM request through the hardware twin, then inspect the kernel and state contracts behind the timing estimate.

[한국어 웹북](https://jimmylegendary.github.io/hat-guide/) · [English webbook](https://jimmylegendary.github.io/hat-guide/en/) · [웹 프레젠터](https://jimmylegendary.github.io/hat-guide/deck/) · [English presentation](https://jimmylegendary.github.io/hat-guide/deck/en.html)

The static site in `docs/` includes five design guides, editable PowerPoint slides and print PDFs in both languages. Reading levels Z0–Z3 move from an overview to implementation contracts. Fidelity levels L1–L3 specify the evidence required for a model claim. L3 causal replay is planned.

## Run the kernel example

In the pinned HATIR environment, run the following command from this repository with the matching hat-schema checkout alongside it. The example resolves the A100 twin and compares the stages, backing traffic and analytical times of MLA and fused MoE. It also checks the explicit DeepEP cost exception.

```sh
python docs/examples/kernel_costs.py ../hat-schema/examples
```

## Evidence

The public projection is in `data/hat-guide-ledger.json`. The Veridraft contract in `guide-spec.json` binds display values to JSON pointers and code references to fixed Git commits. Full48 and Window16 make up the 4×A100 physical error cohort. The canonical regression set and Stage B.1 transfer study have separate denominators.

With Veridraft installed and the source repositories available as sibling directories, regenerate both webbook editions and verify the assembled editions with these commands.

```sh
python3 -m veridraft compile-guide guide-spec.json --data-dir build/bootstrap --worktree --emit-metrics-only
python3 scripts/book.py build/bootstrap/metrics.json
python3 scripts/guides_build.py build/bootstrap/metrics.json guide-spec.json
python3 -m veridraft compile-guide guide-spec.json --data-dir build/sealed
```

Run `python3 scripts/publication_check.py` to inspect decoded text, PNG metadata, PDF text and metadata, and Office XML including embedded workbooks. The scanner distinguishes the original illustration’s signed C2PA manifest and Office template fields from cloud instance identifiers. It checks the location of every permitted Office GUID.

The sealed build checks local navigation, zoom transitions, bilingual evidence parity, publication filters and the length of each downloadable edition. It writes the provenance report and an offline gallery into the build directory.

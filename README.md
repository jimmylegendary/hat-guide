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

### Stage 6A power-Pareto (analytical)

The guide also projects the Stage 6A design-space study under `power_pareto_v54`: DeepSeek-V4-Pro served on six declared next-generation rack twins. These values carry the `analytical_dse` grade. They are uncalibrated forward predictions of the canonical evaluator, not silicon measurements, and the Stage B errors are not their error band. `scripts/pareto_guide_spec.py` declares the `VDPareto…` metrics (the paper's declarations plus the guide's twin, per-view and decode-step values); `--check` fails if `guide-spec.json` differs from the generator. Figure 9 (`docs/assets/charts/fig9.png`, with vector `fig9.pdf` and undated `fig9.svg`) plots the combined prefill+decode view with the recomputed global frontier.

### Regenerate evidence, charts and downloads

`PAPER_LEDGER` is the paper ledger exported with `git show` at the approved commit, and `PAPER_LEDGER_SHA256` is its approved digest. Point the five cache variables `PYTHONPYCACHEPREFIX`, `TMPDIR`, `TEXMFVAR`, `TEXMFCACHE` and `MPLCONFIGDIR` outside the checkout; the whitepaper build refuses to run without them.

```sh
python3 scripts/evidence_project.py --source "$PAPER_LEDGER" --spec guide-spec.json \
  --output data/hat-guide-ledger.json --expected-source-sha256 "$PAPER_LEDGER_SHA256"
python3 scripts/pareto_guide_spec.py --check
python3 -m veridraft compile-guide guide-spec.json --data-dir "$BUILD_DIR/bootstrap" --worktree --emit-metrics-only
python3 scripts/evidence_charts.py --metrics "$BUILD_DIR/bootstrap/metrics.json" \
  --ledger data/hat-guide-ledger.json --output docs/assets/charts
HAT_GUIDE_METRICS_TEX="$BUILD_DIR/bootstrap/metrics.tex" HAT_GUIDE_PDF_BUILD_DIR="$BUILD_DIR/pdf" \
  scripts/whitepaper-build.sh
python3 scripts/deck_build.py --metrics "$BUILD_DIR/bootstrap/metrics.json" \
  --job-ko "$BUILD_DIR/job-ko" --job-en "$BUILD_DIR/job-en"
for lang in ko en; do
  slidesmith render-document "slides/hat-overview-$lang.json" --assets "$BUILD_DIR/job-$lang" \
    --out "$BUILD_DIR/deck-$lang" --name "hat-overview-$lang" --deadline-ms 900000
  cp "$BUILD_DIR/deck-$lang/hat-overview-$lang.pptx" "$BUILD_DIR/deck-$lang/hat-overview-$lang.pdf" docs/downloads/
done
```

The whitepaper build copies both PDFs into `docs/downloads/` after checking page counts, Overfull boxes and the publication filters. The deck builder refuses chart PNGs whose embedded ledger digest differs from `data/hat-guide-ledger.json`.

Run `python3 scripts/publication_check.py` to inspect decoded text, PNG metadata, PDF text and metadata, and Office XML including embedded workbooks. The scanner distinguishes the original illustration’s signed C2PA manifest and Office template fields from cloud instance identifiers. It checks the location of every permitted Office GUID.

The sealed build checks local navigation, zoom transitions, bilingual evidence parity, publication filters and the length of each downloadable edition. It writes the provenance report and an offline gallery into the build directory.

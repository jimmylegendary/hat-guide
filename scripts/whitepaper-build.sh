#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo_root=$(cd -- "$script_dir/.." && pwd)
metrics_file=${HAT_GUIDE_METRICS_TEX:?Set HAT_GUIDE_METRICS_TEX to the generated metrics.tex}
build_root=${HAT_GUIDE_PDF_BUILD_DIR:?Set HAT_GUIDE_PDF_BUILD_DIR outside the repository}

for name in PYTHONPYCACHEPREFIX TMPDIR TEXMFVAR TEXMFCACHE MPLCONFIGDIR; do
  if [[ -z ${!name:-} ]]; then
    printf 'missing required isolated cache variable: %s\n' "$name" >&2
    exit 2
  fi
done

for command_name in lualatex pdfinfo pdftotext; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    printf 'required command not found: %s\n' "$command_name" >&2
    exit 2
  fi
done

if [[ ! -f $metrics_file ]]; then
  printf 'metrics.tex not found: %s\n' "$metrics_file" >&2
  exit 2
fi

for image in \
  "$repo_root/docs/assets/charts/fig1.png" \
  "$repo_root/docs/assets/charts/fig2.png" \
  "$repo_root/docs/assets/charts/fig3.png" \
  "$repo_root/docs/assets/charts/fig4.png" \
  "$repo_root/docs/assets/charts/fig5.png" \
  "$repo_root/docs/assets/charts/fig6.png" \
  "$repo_root/docs/assets/charts/fig7.png" \
  "$repo_root/docs/assets/charts/fig8.png" \
  "$repo_root/docs/assets/charts/fig9.png" \
  "$repo_root/docs/assets/illustrations/hero-digital-twin.png" \
  "$repo_root/docs/assets/illustrations/multi-fidelity-funnel.png" \
  "$repo_root/docs/assets/illustrations/tiered-memory-hierarchy.png"; do
  if [[ ! -f $image ]]; then
    printf 'required public image is missing: %s\n' "${image#"$repo_root"/}" >&2
    exit 2
  fi
done

export TEXINPUTS="$(dirname -- "$metrics_file"):${TEXINPUTS:-}"
cd "$repo_root/latex"
mkdir -p "$build_root/en" "$build_root/ko" "$repo_root/docs/downloads"

declare -A output_pdfs=()
for lang in en ko; do
  out_dir="$build_root/$lang"
  source="whitepaper-$lang.tex"
  for pass in 1 2 3; do
    log="$out_dir/pass-$pass.log"
    lualatex \
      -interaction=nonstopmode \
      -halt-on-error \
      -file-line-error \
      -output-directory="$out_dir" \
      "$source" >"$log" 2>&1 || {
        tail -n 80 "$log" >&2
        exit 1
      }
  done

  pdf="$out_dir/whitepaper-$lang.pdf"
  pages=$(pdfinfo "$pdf" | awk '$1 == "Pages:" {print $2}')
  if [[ ! $pages =~ ^[0-9]+$ ]] || (( pages < 32 )); then
    printf '%s has %s pages; at least 32 are required\n' "$pdf" "${pages:-unknown}" >&2
    exit 1
  fi

  python3 -B - "$out_dir/pass-3.log" <<'PY'
import re
import sys

log = open(sys.argv[1], encoding="utf-8", errors="replace").read()
widths = [float(value) for value in re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", log)]
heights = [float(value) for value in re.findall(r"Overfull \\vbox \(([0-9.]+)pt too high\)", log)]
maximum = max(widths + heights, default=0.0)
print(f"max_overfull_pt={maximum:.3f}")
if maximum > 3.0:
    raise SystemExit("maximum Overfull exceeds 3.0pt")
PY

  pdftotext -layout "$pdf" "$out_dir/whitepaper-$lang.txt"
  pdfinfo "$pdf" >"$out_dir/pdfinfo.txt"
  python3 -B - "$repo_root/guide-spec.json" "$out_dir/whitepaper-$lang.txt" "$out_dir/pdfinfo.txt" <<'PY'
import json
import pathlib
import re
import sys

spec_path, *evidence_paths = map(pathlib.Path, sys.argv[1:])
patterns = json.loads(spec_path.read_text(encoding="utf-8")).get("forbid_patterns", [])
combined = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in evidence_paths)
violations = [pattern for pattern in patterns if re.search(pattern, combined)]
if violations:
    print(f"public boundary scan failed: {len(violations)} forbidden pattern(s)", file=sys.stderr)
    raise SystemExit(1)
print(f"public boundary scan passed: {len(patterns)} patterns")
PY

  output_pdfs[$lang]="$pdf"
  printf 'lang=%s pages=%s pdf=%s\n' "$lang" "$pages" "$pdf"
done

cp "${output_pdfs[ko]}" "$repo_root/docs/downloads/hat-whitepaper-ko.pdf"
cp "${output_pdfs[en]}" "$repo_root/docs/downloads/hat-whitepaper-en.pdf"
printf 'copied=%s\n' "$repo_root/docs/downloads/hat-whitepaper-ko.pdf"
printf 'copied=%s\n' "$repo_root/docs/downloads/hat-whitepaper-en.pdf"

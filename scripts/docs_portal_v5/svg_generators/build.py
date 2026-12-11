"""Build the thirteen HAT Guide diagrams into docs/assets/diagrams/ (fail-closed: any geometry problem aborts)."""
import importlib, sys, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
OUT = Path(__file__).resolve().parents[3] / "docs" / "assets" / "diagrams"
FILES = {'d01': '01-mirror-and-contracts.svg', 'd02': '02-zero-mod-vllm-privateuse1.svg', 'd03': '03-l1-op-analytical-flow.svg',
         'd04': '04-l2-kernel-dynamic-rp-flow.svg', 'd05': '05-l3-macro-micro-des-flow.svg', 'd06': '06-codesign-power-pareto-funnel.svg',
         'd07': '07-ecosystem-overview-and-entry-paths.svg', 'd08': '08-hat-trace-capture-boundary.svg',
         'd09': '09-hat-trace-sim-workload-driver.svg', 'd10': '10-hat-scheduler-sim-vllm-call-chain.svg',
         'd11': '11-hat-schema-optical-hetero-sot.svg', 'd12': '12-hattorch-oot-optical-domain.svg',
         'd13': '13-unmodified-vllm-execution-hub.svg'}
only = sys.argv[1:] or list(FILES)
OUT.mkdir(parents=True, exist_ok=True)
bad = 0
for key in only:
    try:
        mod = importlib.import_module(key)
    except ModuleNotFoundError:
        print(f'{key}: (not written yet)'); continue
    d = mod.build()
    probs = d.check()
    if probs:
        bad += 1
        print(f'{key}: {len(probs)} problem(s)')
        for p in probs: print('   -', p)
        continue
    svg = d.render()
    ET.fromstring(svg)
    (OUT / FILES[key]).write_text(svg, encoding='utf-8')
    print(f'{key}: ok  {d.W}x{d.H}  nodes={len(d.boxes)} edges={len(d.edges)}  -> {FILES[key]} ({len(svg)} bytes)')
sys.exit(1 if bad else 0)

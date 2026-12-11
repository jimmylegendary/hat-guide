"""06 - L1->L2->L3 co-design funnel and the DeepSeek-V4-Pro x six-HW Power-Pareto exploration."""
import json
from pathlib import Path

from svggen import Diagram, bil

# Counts and the full-rack EP rule come from the canonical bundle, never from literals.
_BUNDLE = Path(__file__).resolve().parents[3] / "data" / "canonical-v5-bundle.json"

HW = ['VR200 HBM4 NVL72', 'VR200 HBM5 NVL72', 'OpenAI zHBM+LPDDR Rack72', 'AWS zHBM 4x3 Rack72',
      'NVIDIA zHBM 2x2 1H Rack256', 'LPX SRAM 10-Rack 2,560-LPU']


def build():
    pp = json.loads(_BUNDLE.read_text(encoding="utf-8"))["power_pareto"]
    n = pp["counts"]
    ev, valid, cfc = n["evaluated"], n["valid"], n["capacity_fail_closed"]
    rack = pp["full_rack_ep"]["rack72"]["grid_ep_by_pp"]
    eps = "/".join(str(rack[k]) for k in sorted(rack, key=int))
    d = Diagram('hgd06', '06', 960, 1200,
                ('공동설계 퍼널과 DeepSeek-V4-Pro × 6종 차세대 HW Power-Pareto 탐색',
                 'The co-design funnel and the DeepSeek-V4-Pro × six next-generation HW Power-Pareto exploration'),
                (f'L1 광역 스윕에서 L2 레시피 탐색, L3 동역학 검증으로 좁혀 가는 퍼널과, 하나의 워크로드를 여섯 가지 원문 HW 트윈에 올려 랙 전체를 EP 그룹으로 쓰는 운영점 {ev}개를 평가하고 랙 전력 파레토 프런티어를 읽는 흐름이다. 결과는 분석적 가설 등급이다.',
                 f'A funnel narrows from the L1 wide sweep through the L2 recipe search to the L3 dynamics check, beside a flow that puts one workload on six original HW twins, evaluates {ev} operating points whose EP group spans the whole rack and reads the rack-power Pareto frontier. The result is graded as an analytical hypothesis.'))
    d.free_label(32, 28, bil('공동설계 퍼널', 'Co-design funnel'), cls='ey', mono=True, avail=288)
    d.free_label(384, 28, bil('DeepSeek-V4-Pro × 차세대 6-HW Power-Pareto', 'DeepSeek-V4-Pro × next-generation 6-HW Power-Pareto'), cls='ey', mono=True, avail=544)
    # funnel (left)
    d.node('f1', 32, 48, 288, 176, bil('L1 광역 스윕', 'L1 wide sweep'), shape='trap',
           lines=[bil('피크 기반 roofline으로', 'peak-based roofline'), bil('후보를 대량 탐색한다', 'sweeps many candidates')])
    d.node('f2', 56, 232, 240, 176, bil('L2 레시피 탐색', 'L2 recipe search'), shape='trap',
           lines=[bil('메모리 계층 · 샤딩 · P/D', 'memory tiers · sharding · P/D'), bil('불가능한 점은 즉시 제거', 'impossible points dropped'),
                  bil('(capacity_fail_closed)', '(capacity_fail_closed)')])
    d.node('f3', 80, 416, 192, 176, bil('L3 동역학 검증', 'L3 dynamics check'), shape='trap', kind='optional',
           lines=[bil('상위 후보만 재생', 'replay top candidates'), bil('(로드맵 · 실행 불가)', '(roadmap · not runnable)')])
    # flow (right)
    d.node('s1', 384, 48, 544, 64, bil('DeepSeek-V4-Pro', 'DeepSeek-V4-Pro'), tag=bil('L1', 'L1'),
           lines=[bil('128K ISL · 1K OSL · prefix hit 0.9 · 61층 CSA/HCA + FP4/FP8 MoE', '128K ISL · 1K OSL · prefix hit 0.9 · 61 layers CSA/HCA + FP4/FP8 MoE')])
    d.zone(384, 136, 544, 168, label=bil('원문 HW 트윈 6종', 'Six original HW twins'))
    for i, label in enumerate(HW):
        x = 400 + (i % 2) * 264
        y = 160 + (i // 2) * 48
        d.node(f'hw{i}', x, y, 248, 40, bil(label, label), kind='ni' if False else 'backend', small=True)
    d.node('s3', 384, 328, 544, 104, bil('탐색 축', 'Sweep axes'), tag=bil('L2', 'L2'), align='left',
           lines=[bil('2-티어 배치: tier0_only · tier0_weights_tier1_kv', '2-tier placement: tier0_only · tier0_weights_tier1_kv'),
                  bil('샤딩: vllm_dp_replicated · compiler_zero_dp_sharded', 'sharding: vllm_dp_replicated · compiler_zero_dp_sharded'),
                  bil('P/D 분리: 3가지 뷰', 'P/D disaggregation: three views'),
                  bil(f'풀랙 EP: EP = TP × DP, 72-SiP 랙 EP {eps}', f'full-rack EP: EP = TP × DP, EP {eps} on 72-SiP racks')])
    d.node('s4', 384, 456, 544, 72, bil(f'운영점 {ev}개 평가', f'{ev} operating points evaluated'), kind='focal', tag=bil('L2', 'L2'),
           lines=[bil(f'유효 {valid} · capacity_fail_closed로 제외 {cfc}', f'{valid} valid · {cfc} dropped as capacity_fail_closed')])
    d.node('s5', 384, 552, 544, 72, bil('랙 전력 파레토 프런티어', 'Rack-power Pareto frontier'), tag=bil('L3 후보', 'L3 candidates'),
           lines=[bil('처리량/와트 · TTFT/TPOT SLA · 랙 TDP 클로저', 'throughput/W · TTFT/TPOT SLA · rack-TDP closure')])
    d.edge([(656, 112), (656, 136)], cls='muted', src='s1', dst=None)
    d.edge([(656, 304), (656, 328)], cls='muted', src=None, dst='s3')
    d.edge([(656, 432), (656, 456)], cls='muted', src='s3', dst='s4')
    d.edge([(656, 528), (656, 552)], cls='muted', src='s4', dst='s5')
    d.node('grade', 32, 648, 896, 64, bil('근거 등급: analytical_dse_hypothesis', 'Evidence grade: analytical_dse_hypothesis'), kind='optional',
           lines=[bil('실측이 아닌 모델링 가설이다. L3 검증 전에는 결론으로 쓰지 않는다.', 'A modeled hypothesis, not a measurement. It is not a conclusion before L3 verification.')])
    d.finish([('backend', bil('단계 · HW 트윈', 'Stage · HW twin')), ('focal', bil('운영점 평가 (핵심)', 'Operating-point evaluation (key)')),
              ('optional', bil('로드맵 · 가설 등급', 'Roadmap · hypothesis grade')), ('e-muted', bil('탐색 흐름', 'Exploration flow'))])
    return d

"""03 - L1 Op Analytical swimlane: flow, artifacts, coverage and forbidden-claim boundary."""
from svggen import Diagram, bil

LANES = [
    (bil('vLLM\n(무수정)', 'vLLM\n(unmodified)')),
    (bil('hattorch', 'hattorch')),
    (bil('L1 백엔드\n· 트윈', 'L1 backend\n& twin')),
    (bil('HAT RP\n(거친 상태)', 'HAT RP\ncoarse state')),
    (bil('게이트 ·\n비용', 'Gate &\ncost')),
]


def build():
    d = Diagram('hgd03', '03', 960, 1200,
                ('L1 Op Analytical: 흐름, 산출물, 커버리지와 금지 주장 경계',
                 'L1 Op Analytical: flow, artifacts, and the coverage and forbidden-claim boundary'),
                ('무수정 vLLM의 연산을 hattorch가 포착해 논리 캡처 DAG로 남기고, L1 roofline이 트윈의 최대 연산·대역폭만으로 연산별 비용 E1을 만든다. 아래 패널은 L1이 덮는 것과 금지된 주장을 가른다.',
                 'hattorch captures unmodified vLLM ops into a Logical Capture DAG, and the L1 roofline costs each op from only the twin peak compute and bandwidth to give E1; the panels below separate what L1 covers from the claims it forbids.'))
    LY = [16 + 104 * i for i in range(5)]
    for y, lab in zip(LY, LANES):
        d.lane(y, 104, lab, lw=112)
    C = [128, 416, 704]
    W = 224
    top = lambda i: LY[i] + 16

    a = d.node('A', C[0], top(0), W, 72, bil('순전파 연산', 'Forward ops'),
               lines=[bil('ATen + 커스텀 커널 호출', 'ATen + custom-kernel calls')])
    bd = d.node('Bd', C[1], LY[0] + 8, 512, 88, bil('ATen ↔ 커스텀 커널 경계', 'ATen ↔ custom-kernel boundary'), kind='input', align='left',
           lines=[bil('ATen: FLOPs와 명목 텐서 바이트로 비용을 산정한다', 'ATen: costed from FLOPs and nominal tensor bytes'),
                  bil('커스텀 커널: 호출 · extent · 의존만 기록한다', 'custom kernels: only the call, extents and deps are recorded'),
                  bil('커널 내부 의미론(in-place 출력 등)은 L2 op_registry부터', 'kernel internals (in-place outputs …) start at L2 op_registry')])
    b = d.node('B', C[0], top(1), W, 72, bil('디스패치 캡처', 'Dispatch capture'), subs=[('TorchDispatchMode', 'TorchDispatchMode')],
               lines=[bil('읽기 전용으로 기록', 'records read-only')])
    c = d.node('C', C[1], top(1), W, 72, bil('논리 캡처 DAG', 'Logical Capture DAG'), kind='artifact', shape='doc',
               lines=[bil('연산 · extent · 의존 엣지', 'ops · extents · dependencies')])
    dd = d.node('D', C[2], top(1), W, 72, bil('FX Witness', 'FX Witness'), kind='external',
                lines=[bil('독립 트레이서가 완전성을 증언', 'independent completeness check'), bil('실행 경로가 아니다', 'not an execution path')])
    f = d.node('F', C[1], top(2), W, 72, bil('L1 Op Roofline', 'L1 Op Roofline'), subs=[('max(flops/peak, bytes/bw)', 'max(flops/peak, bytes/bw)')],
               lines=[bil('보정 상수 없음', 'no derate constants')])
    e = d.node('E', C[2], top(2), W, 72, bil('.hw 트윈', '.hw twin'), kind='artifact', shape='doc',
               lines=[bil('최대 연산·대역폭만 소비', 'peak compute · bandwidth only')])
    h = d.node('H', C[0], top(3), W, 72, bil('거친 논리 상태', 'Coarse logical state'), kind='store',
               lines=[bil('할당 · 논리 KV 스냅샷', 'allocation · logical KV snapshot')])
    g = d.node('G', C[1], top(4), W, 72, bil('E1 = L1', 'E1 = L1'), kind='focal',
               lines=[bil('연산 단위 분석 기준선', 'op-level analytical baseline')])
    i = d.node('I', C[2], top(4), W, 72, bil('L1 판정 게이트', 'L1 verdict gate'),
               lines=[bil('완전성 · 물리 바이트 == 0', 'completeness · bytes == 0'), bil('금지 산출물 검사', 'forbidden-artifact check')])

    cy = lambda n: n.y + n.h // 2
    cx = lambda n: n.x + n.w // 2
    ea = d.edge([a.side('b'), b.side('t')], cls='link', src='A', dst='B')
    d.label_v(ea, LY[0] + 100, bil('순전파 연산', 'forward ops'))
    d.edge([(a.r, cy(a)), (C[1], cy(a))], cls='muted', dashed=True, src='A', dst='Bd')  # A -> boundary note
    d.edge([b.side('r'), c.side('l')], cls='link', src='B', dst='C')
    d.edge([dd.side('l'), c.side('r')], cls='muted', dashed=True, src='D', dst='C')
    ec = d.edge([c.side('b'), f.side('t')], cls='link', src='C', dst='F')
    d.label_v(ec, LY[1] + 100, bil('연산별 비용', 'cost each op'))
    d.edge([e.side('l'), f.side('r')], cls='link', src='E', dst='F')
    eh = d.edge([b.side('b'), h.side('t')], cls='muted', src='B', dst='H')
    d.label_v(eh, LY[2] + 52, bil('거친 상태', 'coarse state'))
    eg = d.edge([f.side('b'), g.side('t')], cls='accent', src='F', dst='G')
    d.label_v(eg, LY[3] + 52, bil('유효 비용', 'effective cost'))
    d.edge([g.side('r'), i.side('l')], cls='muted', src='G', dst='I')

    py = LY[4] + 104 + 24
    d.node('P1', 32, py, 440, 124, bil('L1이 덮는 것', 'What L1 covers'), kind='ok', align='left',
           lines=[bil('✓ ATen FLOPs와 명목 텐서 바이트', '✓ ATen FLOPs and nominal tensor bytes'),
                  bil('✓ 연산별 단순 roofline (E1)', '✓ simple per-op roofline (E1)'),
                  bil('✓ 논리 텐서 extent와 의존 엣지', '✓ logical tensor extents and dependency edges'),
                  bil('✓ 거친 논리 상태: 할당 · 논리 KV', '✓ coarse logical state: allocation, logical KV')])
    d.node('P2', 488, py, 440, 124, bil('L1에서 금지된 주장', 'Claims forbidden at L1'), kind='danger', align='left',
           lines=[bil('✕ 커널 런치 · 큐 · 타일링 시간', '✕ kernel launch, queue and tiling time'),
                  bil('✕ 물리 HBM · DMA · 캐시 트래픽', '✕ physical HBM, DMA and cache traffic'),
                  bil('✕ HATIR 비용 · 모델링된 실행 이벤트', '✕ HATIR cost and modeled execution events'),
                  bil('✕ E2 · E3 · 시간축 경합', '✕ E2, E3 and temporal contention')])
    d.finish([('backend', bil('모듈 · 단계', 'Module · stage')), ('artifact', bil('계약 산출물', 'Contract artifact')),
              ('external', bil('독립 증인', 'Independent witness')), ('focal', bil('L1의 유효 비용', 'L1 effective cost')),
              ('ok', bil('L1이 덮는 것', 'Covered at L1')), ('danger', bil('L1에서 금지', 'Forbidden at L1')),
              ('e-link', bil('인계 · 산출물 접근', 'Handoff · artifact access')), ('e-muted-d', bil('검증 · 참고', 'Check · reference'))])
    return d

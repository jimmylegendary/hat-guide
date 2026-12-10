"""04 - L2 Kernel/Recipe Analytical: Kernelization, the RPResourceState <-> DynamicTilingOptimizer loop, FX Witness kept apart, E2."""
from svggen import Diagram, bil


def build():
    d = Diagram('hgd04', '04', 960, 1200,
                ('L2 Kernel/Recipe Analytical: Kernelization, 동적 피드백 루프, FX Witness 분리, E2',
                 'L2 Kernel/Recipe Analytical: Kernelization, the dynamic feedback loop, the separate FX Witness and E2'),
                ('봉인된 캡처 DAG와 트윈이 Kernelization으로 들어가 resolved kernel과 이벤트가 되고, RPResourceState와 DynamicTilingOptimizer가 닫힌 루프를 이루며, FX Witness는 게이트에만 연결되고, 유효 비용은 E2 = L2 커버 + L1 이월이다.',
                 'The sealed capture DAG and the twin enter Kernelization and become resolved kernels and events, RPResourceState and DynamicTilingOptimizer form a closed loop, the FX Witness reaches only the gates, and the effective cost is E2 = L2-covered + L1 carry-forward.'))
    H = [104, 104, 128, 104, 104]
    LY = [16]
    for h in H[:-1]:
        LY.append(LY[-1] + h)
    names = [bil('봉인된 입력', 'Sealed\ninputs'), bil('hatir', 'hatir'), bil('HAT RP\n상태 루프', 'HAT RP\nstate loop'),
             bil('유효 비용', 'Effective\ncost'), bil('게이트 ·\n증인', 'Gates &\nwitness')]
    for y, h, nm in zip(LY, H, names):
        d.lane(y, h, nm, lw=112)
    C = [128, 416, 704]
    W = 224
    ty = [y + 16 for y in LY]

    twin = d.node('twin', C[0], ty[0], W, 72, bil('.hw 트윈', '.hw twin'), kind='artifact', shape='doc',
                  lines=[bil('전체 메모리 그래프 + Recipe', 'full memory graph + Recipe')])
    dag = d.node('dag', C[1], ty[0], W, 72, bil('논리 캡처 DAG', 'Logical Capture DAG'), kind='artifact', shape='doc',
                 lines=[bil('봉인 입력 · FX 파싱 안 함', 'sealed · FX never parsed')])
    opr = d.node('opr', C[2], ty[0], W, 72, bil('op_registry', 'op_registry'),
                 lines=[bil('커널 출력 · in-place', 'kernel output · in-place')])
    dyn = d.node('dyn', C[0], ty[1], W, 72, bil('동적 타일링', 'Dynamic tiling'), kind='focal',
                 subs=[('DynamicTilingOptimizer', 'DynamicTilingOptimizer')], lines=[bil('남은 자원에 타일을 맞춘다', 'fits tiles to what is left')])
    ker = d.node('ker', C[1], ty[1], W, 72, bil('Kernelization', 'Kernelization'),
                 lines=[bil('퓨전 · 런치 · CUDA Graph', 'fusion · launch · CUDA Graph'), bil('resolved kernel · 이벤트 DAG', 'resolved kernels · event DAG')])
    soc = d.node('soc', C[2], ty[1], W, 72, bil('6×18 SoC 비용', '6×18 SoC cost'),
                 lines=[bil('6 범주 × 18 컴포넌트에 귀속', '6 categories × 18 components')])
    rst = d.node('rst', C[0], ty[2], W, 72, bil('RPResourceState', 'RPResourceState'),
                 lines=[bil('가용 SM · L2 · 티어 · 링크', 'free SMs · L2 · tiers · link bw')])
    led = d.node('led', C[1], ty[2], 176, 72, bil('이벤트 원장', 'Event ledger'), subs=[('hatrp-events.jsonl', 'hatrp-events.jsonl')],
                 lines=[bil('런치 · 메모리 · DMA', 'launch · memory · DMA')])
    e1 = d.node('e1', C[1], ty[3], W, 72, bil('E1 = L1', 'E1 = L1'), kind='store',
                lines=[bil('이월되는 L1 기준선', 'carried-forward L1 baseline')])
    e2 = d.node('e2', C[2], ty[3], W, 72, bil('E2 유효 비용', 'E2 effective cost'), kind='focal',
                lines=[bil('L2 커버 + L1 이월', 'L2-covered + L1 carry-forward')])
    fx = d.node('fx', C[0], ty[4], W, 72, bil('FX Witness', 'FX Witness'), kind='external',
                lines=[bil('캡처 누락만 확인한다', 'checks capture only'), bil('Kernelization과 별개', 'separate from Kernelization')])
    gt = d.node('gt', C[2], ty[4], W, 72, bil('폐쇄성 게이트', 'Closure gates'),
                lines=[bil('kernelization · launch · memory', 'kernelization · launch · memory'),
                       bil('cost_level_substitution', 'cost_level_substitution')])

    # inputs -> hatir
    e = d.edge([twin.side('b'), dyn.side('t')], cls='link', src='twin', dst='dyn'); d.label_v(e, LY[0] + 104, bil('하드웨어 프로파일', 'hardware profile'))
    e = d.edge([dag.side('b'), ker.side('t', off=112)], cls='link', src='dag', dst='ker'); d.label_v(e, LY[0] + 104, bil('봉인 입력', 'sealed input'), right=False)
    d.edge([opr.side('b'), (opr.x + 112, 116), (C[1] + 160, 116), (C[1] + 160, ker.y)], cls='link', src='opr', dst='ker')
    # the closed loop (accent): dyn -> ker -> ledger -> rstate -> dyn
    d.edge([dyn.side('r'), ker.side('l')], cls='accent', src='dyn', dst='ker')
    e = d.edge([ker.side('b', off=88), led.side('t')], cls='accent', src='ker', dst='led'); d.label_v(e, LY[1] + 104, bil('이벤트', 'events'))
    d.edge([led.side('l'), rst.side('r')], cls='accent', src='led', dst='rst')
    e = d.edge([rst.side('t'), dyn.side('b')], cls='accent', src='rst', dst='dyn'); d.label_v(e, LY[1] + 104, bil('관측된 자원', 'observed resources'))
    # cost attribution
    d.edge([ker.side('r'), soc.side('l')], cls='muted', src='ker', dst='soc')
    e = d.edge([soc.side('b'), e2.side('t')], cls='muted', src='soc', dst='e2'); d.label_v(e, LY[2] + 64, bil('L2 커버 단위', 'covered units'))
    d.edge([e1.side('r'), e2.side('l')], cls='muted', src='e1', dst='e2')
    e = d.edge([e2.side('b'), gt.side('t')], cls='muted', src='e2', dst='gt'); d.label_v(e, LY[3] + 104, bil('폐쇄성 검사', 'closure checks'))
    e = d.edge([fx.side('r'), gt.side('l')], cls='muted', dashed=True, src='fx', dst='gt'); d.label_h(e, 528, bil('완전성 증인', 'completeness witness'))
    d.free_label(136, LY[2] + 112, bil('닫힌 루프: 자원 상태 → 타일 재적합 → 이벤트 → 자원 상태', 'Closed loop: resource state → tile refit → events → resource state'),
                 cls='tx', avail=560)
    d.finish([('backend', bil('모듈 · 단계', 'Module · stage')), ('artifact', bil('계약 산출물', 'Contract artifact')),
              ('focal', bil('루프 · E2 (핵심)', 'Loop · E2 (key)')), ('external', bil('독립 증인', 'Independent witness')),
              ('e-accent', bil('닫힌 피드백 루프', 'Closed feedback loop')), ('e-link', bil('입력', 'Input')), ('e-muted', bil('비용 흐름', 'Cost flow'))])
    return d

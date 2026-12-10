"""05 - L3 Temporal Replay: Macro DES (HAT RP) x Micro DES (HAT Replay) on one shared clock; Realizable L3 vs L3-Oracle."""
from svggen import Diagram, bil


def build():
    d = Diagram('hgd05', '05', 960, 1200,
                ('L3 Temporal Replay: Macro DES와 Micro DES의 공유 시계, Realizable L3와 L3-Oracle',
                 'L3 Temporal Replay: Macro and Micro DES on one shared clock, Realizable L3 versus L3-Oracle'),
                ('HAT RP의 Macro DES와 HAT Replay의 Micro DES가 하나의 시계를 공유하며 .hw sim 블록과 unfold 트레이스를 재생한다. Realizable L3는 E3로, L3-Oracle은 섞이지 않는 별도 보고서로 이어진다. L3는 설계 계약이며 백엔드는 아직 실행할 수 없다.',
                 'The Macro DES of HAT RP and the Micro DES of HAT Replay share one clock and replay the .hw sim block and the unfold trace. Realizable L3 leads to E3, while L3-Oracle leads to a separate report that is never mixed in. L3 is a design contract and its backend is not executable yet.'))
    d.node('banner', 32, 16, 896, 36, bil('⚠ 설계 계약 — Replay 백엔드는 아직 실행할 수 없다 (Stage C 대기)',
                                          '⚠ Design contract — the Replay backend is not executable yet (Stage C pending)'), kind='danger')
    r1, r2, r3, r4, r5 = 84, 204, 408, 536, 656
    rp = d.node('rp', 32, r1, 360, 72, bil('HAT RP 상태', 'HAT RP state'), kind='store',
                lines=[bil('주소별 거주 · dirty 상태', 'per-address residency · dirty state')])
    unf = d.node('unf', 544, r1, 200, 72, bil('전개된 ISA 트레이스', 'Unfolded ISA Trace'), kind='artifact', shape='doc',
                 lines=[bil('명시적 의존 엣지', 'explicit dependency edges')])
    sim = d.node('sim', 752, r1, 176, 72, bil('.hw sim 블록', '.hw sim block'), kind='artifact', shape='doc',
                 lines=[bil('지연 · 포트 · 오버랩', 'latency · ports · overlap')])
    mac = d.node('mac', 32, r2, 360, 144, bil('Macro DES · HAT RP', 'Macro DES · HAT RP'), kind='optional', tag=bil('로드맵', 'Roadmap'),
                 lines=[bil('요청 스케줄링', 'request scheduling'), bil('주소 기반 메모리 · 캐시 상태기계', 'address-based memory and cache state machine')])
    mic = d.node('mic', 568, r2, 360, 144, bil('Micro DES · HAT Replay', 'Micro DES · HAT Replay'), kind='optional', tag=bil('로드맵', 'Roadmap'),
                 lines=[bil('커널 · 메모리 · 패브릭 이벤트', 'kernel · memory · fabric events'), bil('큐잉 · 경합 · 오버랩', 'queueing · contention · overlap')])
    clk = d.node('clk', 408, r2 + 64, 144, 32, bil('공유 시계', 'Shared clock'), kind='focal')
    real = d.node('real', 32, r3, 360, 72, bil('Realizable L3', 'Realizable L3'), kind='optional',
                  lines=[bil('인과적으로 구현 가능한 정책만', 'only what a causal policy can implement'), bil('상태 접근 계약 안에서', 'inside the state-access contract')])
    orc = d.node('orc', 568, r3, 360, 72, bil('L3-Oracle', 'L3-Oracle'), kind='external',
                 lines=[bil('전지적 상태 · 이론적 한계', 'omniscient state · theoretical bound'), bil('별도 프로파일', 'a separate profile')])
    e3 = d.node('e3', 32, r4, 360, 72, bil('E3 유효 비용', 'E3 effective cost'), kind='store',
                lines=[bil('L3 커버 + 유효 L2 이월', 'L3-covered + effective-L2 carry-forward')])
    rep = d.node('rep', 568, r4, 360, 72, bil('L3-oracle 보고서 (별도)', 'L3-oracle report (separate)'), kind='external',
                 lines=[bil('Realizable L3와 절대 섞지 않는다', 'never blended with Realizable L3')])
    gate = d.node('gate', 32, r5, 896, 72, bil('재생 동치 게이트 · hatrp_replay_equivalence', 'Replay-equivalence gate · hatrp_replay_equivalence'), kind='ok',
                  lines=[bil('이벤트 · 최종 상태 동치. 경합이 없으면 HATIR roofline과 바이트 단위로 일치해야 한다.',
                             'Event and final-state equivalence. With no contention the replay must equal the HATIR roofline byte for byte.')])

    d.edge([rp.side('b'), mac.side('t')], cls='link', src='rp', dst='mac')
    d.edge([unf.side('b'), mic.side('t', off=76)], cls='link', src='unf', dst='mic')
    d.edge([sim.side('b'), mic.side('t', off=272)], cls='link', src='sim', dst='mic')
    e = d.edge([mac.side('r', off=48), mic.side('l', off=48)], cls='accent', src='mac', dst='mic'); d.label_h(e, 480, bil('다음 이벤트', 'next events'))
    e = d.edge([mic.side('l', off=112), mac.side('r', off=112)], cls='accent', src='mic', dst='mac'); d.label_h(e, 480, bil('완료 · 상태 전이', 'completions · state'), above=False)
    e = d.edge([mac.side('b', off=180), real.side('t')], cls='muted', src='mac', dst='real'); d.label_v(e, r3 - 32, bil('인과적 상태 접근', 'causal state access'), right=False)
    e = d.edge([mac.side('b', off=300), (mac.x + 300, 372), (orc.x + 180, 372), (orc.x + 180, orc.y)], cls='muted', dashed=True, src='mac', dst='orc')
    d.label_h(e, 560, bil('전지적 상태 (별도)', 'omniscient state, separate'), above=False)
    e = d.edge([real.side('b'), e3.side('t')], cls='muted', src='real', dst='e3'); d.label_v(e, r4 - 28, bil('재생된 단위', 'replayed units'))
    d.edge([orc.side('b'), rep.side('t')], cls='muted', dashed=True, src='orc', dst='rep')
    e = d.edge([e3.side('b'), gate.side('t', off=180)], cls='muted', src='e3', dst='gate'); d.label_v(e, r5 - 28, bil('동치 검사', 'equivalence check'))
    d.finish([('store', bil('상태 · 비용', 'State · cost')), ('artifact', bil('계약 산출물', 'Contract artifact')), ('optional', bil('로드맵 (실행 불가)', 'Roadmap (not executable)')),
              ('focal', bil('하나의 공유 시계', 'One shared clock')), ('external', bil('별도 프로파일 · 보고', 'Separate profile · report')),
              ('ok', bil('게이트', 'Gate')), ('e-accent', bil('Macro ↔ Micro 되먹임', 'Macro ↔ Micro feedback')), ('e-muted-d', bil('섞이지 않는 경로', 'Never-blended path'))])
    return d

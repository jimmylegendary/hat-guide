"""01 - real system stack <-> HAT 1:1 structural mirror, and the four contract artifacts."""
from svggen import Diagram, bil


def build():
    d = Diagram('hgd01', '01', 960, 1200,
                ('실제 시스템 스택과 HAT의 1:1 구조 미러, 4대 계약 산출물',
                 'Real system stack mirrored one-to-one by HAT, and the four contract artifacts'),
                ('왼쪽의 실제 스택 네 계층이 오른쪽 HAT 모듈 묶음에 하나씩 대응하고, 모듈은 코드 의존이 아니라 네 가지 계약 산출물로 이어진다.',
                 'Each of four real stack layers on the left has one HAT module group on the right, and the modules are joined by four contract artifacts instead of code dependencies.'))
    d.free_label(32, 28, bil('실제 시스템 스택', 'Real system stack'), cls='ey', mono=True, avail=320)
    d.free_label(384, 28, bil('HAT — 구조적 미러', 'HAT — structural mirror'), cls='ey', mono=True, avail=480)

    rows = [48, 160, 272, 384]
    real = [
        (bil('잡 스케줄러 · 서빙 엔진', 'Scheduler · Serving Engine'), bil('요청 수용 · 배치 결정 · 모델 그래프', 'admit · batch · model graph')),
        (bil('PyTorch 디바이스 런타임', 'PyTorch device runtime'), bil('디스패처 · 할당기 · 디바이스 가드', 'dispatcher · allocator · device guard')),
        (bil('런타임 · OS / 드라이버', 'Runtime · OS / Driver'), bil('주소 공간 · 자원 회계 · 티어 정책', 'address space · resources · tiers')),
        (bil('실리콘', 'Silicon'), bil('GPU · NPU · SoC 메모리 계층', 'GPU · NPU · SoC memory hierarchy')),
    ]
    for i, (nm, ln) in enumerate(real):
        d.node(f'r{i}', 32, rows[i], 256, 96, nm, lines=[ln], kind='input')
        d.zone(384, rows[i], 544, 96)

    d.node('vllm', 400, rows[0] + 16, 336, 64, bil('무수정 vLLM', 'Unmodified vLLM'),
           lines=[bil('소스 수정 0줄 · 실제 엔진이 그대로 돈다', '0 source edits · the real engine runs as is')])
    d.node('hatmodel', 752, rows[0] + 16, 160, 64, bil('hat-model', 'hat-model'), kind='optional',
           tag=bil('로드맵', 'Roadmap'), lines=[bil('신규 알고리즘', 'new algorithms')])
    d.node('torch', 400, rows[1] + 16, 512, 64, bil("hattorch + PrivateUse1 'hat:0'", "hattorch + PrivateUse1 'hat:0'"),
           lines=[bil('무중량 기판 · OOT 플랫폼 · 디스패치 캡처 · L1', 'weightless substrate · OOT platform · capture · L1')],
           kind='focal', badge=2)
    d.node('rp', 400, rows[2] + 16, 248, 64, bil('HAT RP', 'HAT RP'),
           lines=[bil('단일 자원 · 주소 공간', 'one resource & address space')], badge=3)
    d.node('seq', 664, rows[2] + 16, 248, 64, bil('hat-sequence', 'hat-sequence'),
           lines=[bil('KV 수명 · 티어 정책', 'KV lifetime & tier policy')])
    d.node('schema', 400, rows[3] + 16, 144, 64, bil('hat-schema', 'hat-schema'),
           lines=[bil('.hw 트윈 작성', 'authors .hw twin')], badge=1)
    d.node('hatir', 560, rows[3] + 16, 168, 64, bil('hatir', 'hatir'),
           lines=[bil('커널 의미론 · L2', 'kernel semantics · L2')], badge=4)
    d.node('replay', 744, rows[3] + 16, 168, 64, bil('HAT Replay', 'HAT Replay'), kind='optional',
           tag=bil('로드맵', 'Roadmap'), lines=[bil('L3 동역학', 'L3 dynamics')])

    for i, r in enumerate(rows):
        e = d.edge([(288, r + 48), (384, r + 48)], cls='muted', dashed=True, src=f'r{i}', dst=None)
        if i == 0:
            d.label_h(e, 336, bil('미러', 'mirrors'))

    d.free_label(32, 516, bil('네 가지 계약 산출물 — 모듈은 코드가 아니라 이것으로 이어진다',
                              'Four contract artifacts — modules are joined by these, not by code'), cls='ey', mono=True, avail=896)
    cards = [
        (1, bil('.hw 트윈', '.hw twin'), [bil('작성: hat-schema', 'authored by hat-schema'),
                                        bil('소비: hattorch · HAT RP · hatir · HAT Replay', 'read by hattorch · HAT RP · hatir · HAT Replay')]),
        (2, bil('논리 캡처 DAG', 'Logical Capture DAG'), [bil('기록: hattorch', 'recorded by hattorch'), bil('로워링: hatir', 'lowered by hatir')]),
        (3, bil('HAT RP 상태·이벤트 원장', 'HAT RP State & Event Ledger'), [bil('게시: HAT RP', 'published by HAT RP'),
                                                                    bil('입력: hatir · 재생: HAT Replay', 'read by hatir · replayed by HAT Replay')]),
        (4, bil('전개된 ISA 트레이스', 'Unfolded ISA Trace'), [bil('생성: hatir unfold', 'produced by hatir unfold'), bil('재생: HAT Replay', 'replayed by HAT Replay')]),
    ]
    for (n, nm, ln), (x, y) in zip(cards, [(32, 540), (488, 540), (32, 632), (488, 632)]):
        d.node(f'c{n}', x, y, 440, 76, nm, lines=ln, kind='artifact', align='left', shape='doc', badge=n)

    d.finish([('input', bil('실제 스택 계층', 'Real stack layer')), ('backend', bil('HAT 모듈', 'HAT module')),
              ('focal', bil('무수정 결합 지점', 'Zero-modification coupling')), ('artifact', bil('계약 산출물', 'Contract artifact')),
              ('optional', bil('로드맵 (아직 실행 불가)', 'Roadmap (not executable yet)')), ('e-muted-d', bil('1:1 미러 대응', '1:1 mirror pairing'))])
    return d

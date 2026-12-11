"""07 - ecosystem overview: the four execution entry paths and the call chain around the unmodified vLLM."""
from svggen import Diagram, bil
from hub import DESIGN, ROADMAP, LEGEND_DESIGN


def build():
    d = Diagram('hgd07', '07', 960, 1200,
                ('HAT 생태계 조감도와 네 가지 실행 진입 경로',
                 'The HAT ecosystem overview and the four execution entry paths'),
                ('HAT Plane·CLI 또는 hat-trace-sim이 hat-scheduler-sim이나 무수정 vLLM을 부르고, vLLM은 OOT 플러그인으로 hattorch·HAT RP·hat-sequence를 부른다. 새 세 제품은 설계 계약이다.',
                 'HAT Plane or the CLI, or hat-trace-sim, drives hat-scheduler-sim or the unmodified vLLM, and vLLM calls hattorch, HAT RP and hat-sequence through OOT plugins. The three new products are design contracts.'))
    d.free_label(32, 28, bil('생태계 조감도 — 네 진입 경로와 무수정 vLLM 중심 호출 체인',
                             'Ecosystem overview — four entry paths and the call chain around the unmodified vLLM'),
                 cls='ey', mono=True, avail=864)

    # row 1: control plane, the real GPU node, trace capture
    d.node('plane', 32, 56, 232, 88, bil('HAT Plane · CLI', 'HAT Plane · CLI'), kind='artifact',
           lines=[bil('실행 지정 · 결과 적재', 'Launch runs · ingest results')])
    d.node('gpu', 384, 56, 208, 88, bil('GPU 노드의 vLLM', 'vLLM on a GPU node'), kind='external',
           lines=[bil('실제 GPU 컨테이너 노드', 'Real GPU container node'),
                  bil('HTTP/SSE · MoE 훅', 'HTTP/SSE · MoE hook')])
    d.node('trace', 696, 56, 232, 88, bil('hat-trace', 'hat-trace'), kind='optional', tag=DESIGN,
           lines=[bil('보안 게이트웨이 · MoE 수집', 'Secure gateway · MoE capture'),
                  bil('C5 트레이스 번들 출력', 'Emits the C5 trace bundle')])

    # row 2: cluster scheduler and the workload driver
    d.node('sched', 344, 248, 272, 88, bil('hat-scheduler-sim', 'hat-scheduler-sim'), kind='optional', tag=DESIGN,
           lines=[bil('P/D vLLM 인스턴스 라우팅 · 배치', 'Routes and batches P/D instances'),
                  bil('가상 시계 · hatir 직접 호출 없음', 'Virtual clock · never calls hatir')])
    d.node('tsim', 696, 248, 232, 88, bil('hat-trace-sim', 'hat-trace-sim'), kind='optional', tag=DESIGN,
           lines=[bil('가상시간 멀티턴 드라이버', 'Virtual-time multi-turn driver'),
                  bil('SPAWN/JOIN · 도착 제어', 'SPAWN/JOIN · arrival control')])

    # row 3: the unmodified engine every path ends in
    d.node('vllm', 32, 440, 896, 72, bil('무수정 vLLM', 'Unmodified vLLM'), kind='external',
           lines=[bil('OpenAI 호환 HTTP/SSE 수신 · 소스 수정 0줄', 'OpenAI-compatible HTTP/SSE · zero source edits'),
                  bil('OOT 플러그인으로 코어 세 모듈 호출', 'Calls three core modules through OOT plugins')])

    # row 4: the three OOT core modules
    d.node('rp', 32, 616, 272, 80, bil('HAT RP', 'HAT RP'), kind='store',
           lines=[bil('메모리 · KV 예산 · 상태 원장', 'Memory · KV budget · state ledger')])
    d.node('torch', 344, 616, 272, 80, bil('hattorch', 'hattorch'), kind='focal',
           lines=[bil("OOT 플랫폼 · PrivateUse1 'hat:0'", "OOT platform · PrivateUse1 'hat:0'")])
    d.node('seq', 656, 616, 272, 80, bil('hat-sequence', 'hat-sequence'), kind='store',
           lines=[bil('KV 오프로드 · 프리픽스 재사용', 'KV offload · prefix reuse')])

    # row 5: cost engine and the roadmap replay
    d.node('ir', 344, 800, 272, 72, bil('hatir', 'hatir'), kind='focal',
           lines=[bil('커널 의미론 · 비용 · C4 전개', 'Kernel semantics · cost · C4 unfold')])
    d.node('replay', 696, 800, 232, 72, bil('HAT Replay', 'HAT Replay'), kind='optional', tag=ROADMAP,
           lines=[bil('L3 시간축 재생', 'L3 temporal replay')])

    # row 6: the one hardware source
    d.node('schema', 32, 976, 896, 64, bil('hat-schema — C1 .hw 트윈', 'hat-schema — C1 .hw twin'), kind='store',
           lines=[bil('모든 모듈이 같은 하드웨어 트윈을 읽는다', 'Every module reads the same hardware twin')])

    # capture: hat-trace drives the real GPU node and records MoE routing
    e = d.edge([(696, 88), (592, 88)], cls='link', src='trace', dst='gpu')
    d.label_h(e, 644, bil('HTTP + 훅', 'HTTP + hook'), above=True)
    e = d.edge([(592, 112), (696, 112)], cls='ok', dashed=True, src='gpu', dst='trace')
    d.label_h(e, 644, bil('MoE 기록', 'MoE record'), above=False)
    e = d.edge([(812, 144), (812, 248)], cls='muted', src='trace', dst='tsim')
    d.label_v(e, 196, bil('C5 번들', 'C5 bundle'), right=True)

    # entry path 4: trace-sim -> scheduler (C6) and its completion callback
    e = d.edge([(696, 280), (616, 280)], cls='link', src='tsim', dst='sched')
    d.label_h(e, 656, bil('(4) C6', '(4) C6'), above=True)
    e = d.edge([(616, 304), (696, 304)], cls='ok', dashed=True, src='sched', dst='tsim')
    d.label_h(e, 656, bil('완료', 'done'), above=False)

    # entry path 2: Plane/CLI -> scheduler, and the C8 -> C9 results coming back
    e = d.edge([(200, 144), (200, 292), (344, 292)], cls='link', src='plane', dst='sched')
    d.label_h(e, 272, bil('(2) 직접 부하', '(2) direct load'), above=True, seg=((200, 292), (344, 292)))
    e = d.edge([(344, 316), (160, 316), (160, 144)], cls='ok', dashed=True, src='sched', dst='plane')
    d.label_h(e, 272, bil('C8 → C9', 'C8 → C9'), above=False, seg=((344, 316), (160, 316)))

    # entry paths 1 and 3 reach vLLM directly; the scheduler reaches it through C7
    e = d.edge([(80, 144), (80, 440)], cls='link', src='plane', dst='vllm')
    d.label_v(e, 388, bil('(1) HTTP/SSE', '(1) HTTP/SSE'), right=True)
    e = d.edge([(480, 336), (480, 440)], cls='link', src='sched', dst='vllm')
    d.label_v(e, 388, bil('C7 HTTP/SSE', 'C7 HTTP/SSE'), right=True)
    e = d.edge([(868, 336), (868, 440)], cls='link', src='tsim', dst='vllm')
    d.label_v(e, 388, bil('(3) HTTP/SSE', '(3) HTTP/SSE'), right=False)

    # vLLM -> the three OOT core modules
    e = d.edge([(168, 512), (168, 616)], cls='muted', src='vllm', dst='rp')
    d.label_v(e, 564, bil('HAT RP RPC', 'HAT RP RPC'), right=True)
    e = d.edge([(480, 512), (480, 616)], cls='accent', src='vllm', dst='torch')
    d.label_v(e, 564, bil('OOT 플랫폼', 'OOT platform'), right=True)
    e = d.edge([(792, 512), (792, 616)], cls='muted', src='vllm', dst='seq')
    d.label_v(e, 564, bil('OOT 오프로드', 'OOT offload'), right=True)

    # cost path
    e = d.edge([(480, 696), (480, 800)], cls='accent', src='torch', dst='ir')
    d.label_v(e, 748, bil('C2 캡처 DAG', 'C2 capture DAG'), right=True)
    e = d.edge([(264, 696), (264, 820), (344, 820)], cls='muted', src='rp', dst='ir')
    d.label_h(e, 304, bil('C3', 'C3'), above=True, seg=((264, 820), (344, 820)))
    e = d.edge([(616, 836), (696, 836)], cls='muted', dashed=True, src='ir', dst='replay')
    d.label_h(e, 656, bil('C4', 'C4'), above=True)

    # C1: the twin feeds the core
    e = d.edge([(168, 976), (168, 696)], cls='muted', src='schema', dst='rp')
    d.label_v(e, 924, bil('C1 .hw', 'C1 .hw'), right=True)
    e = d.edge([(480, 976), (480, 872)], cls='muted', src='schema', dst='ir')
    d.label_v(e, 924, bil('C1', 'C1'), right=True)
    e = d.edge([(812, 976), (812, 872)], cls='muted', src='schema', dst='replay')
    d.label_v(e, 924, bil('C1', 'C1'), right=True)

    # the four entry paths, spelled out
    d.free_label(32, 1076, bil('네 가지 실행 진입 경로', 'The four execution entry paths'), cls='lt', bold=True, avail=440)
    paths = [
        (bil('(1) Plane · CLI → 무수정 vLLM 직접 시험', '(1) Plane · CLI → unmodified vLLM, direct test'), 32, 1100),
        (bil('(2) Plane · CLI → hat-scheduler-sim → vLLM', '(2) Plane · CLI → hat-scheduler-sim → vLLM'), 32, 1120),
        (bil('(3) hat-trace-sim → vLLM 직접 재생', '(3) hat-trace-sim → vLLM, direct replay'), 496, 1100),
        (bil('(4) hat-trace-sim → hat-scheduler-sim → vLLM', '(4) hat-trace-sim → hat-scheduler-sim → vLLM'), 496, 1120),
    ]
    for text, x, y in paths:
        d.free_label(x, y, text, cls='tx', avail=432)

    d.finish([('external', bil('무수정 vLLM · 실제 GPU 노드', 'Unmodified vLLM · real GPU node')),
              ('focal', bil('OOT · 비용 핵심 경로', 'OOT and cost core path')),
              ('store', bil('상태 · 하드웨어 원천', 'State · hardware source')),
              ('artifact', bil('제어 평면 · 결과', 'Control plane · results')),
              LEGEND_DESIGN,
              ('e-link', bil('HTTP/SSE 요청', 'HTTP/SSE request')),
              ('e-accent', bil('OOT · 캡처 경로', 'OOT · capture path')),
              ('e-muted', bil('파일 · RPC · 프로세스 안 호출', 'File · RPC · in-process call')),
              ('e-ok-d', bil('응답 · 완료 · 결과', 'Reply · completion · result'))], y=1128)
    return d

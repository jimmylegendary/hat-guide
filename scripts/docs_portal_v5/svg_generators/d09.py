"""09 - hat-trace-sim workload driver: replays C5 workloads into hat-scheduler-sim or the unmodified vLLM."""
from svggen import bil
from hub import build_hub, DESIGN, LEGEND_DESIGN


def build():
    return build_hub(
        'hgd09', '09',
        ('hat-trace-sim 워크로드 드라이버', 'The hat-trace-sim workload driver'),
        ('hat-trace-sim은 C5 번들이나 직접 설정으로 만든 멀티턴 부하를 가상 시계 위에서 hat-scheduler-sim 또는 무수정 vLLM에 보낸다. hat-trace-sim은 설계 계약이다.',
         'hat-trace-sim sends multi-turn load built from a C5 bundle or a direct setting, on the virtual clock, to hat-scheduler-sim or to the unmodified vLLM. hat-trace-sim is a design contract.'),
        bil('hat-trace-sim — C5 부하를 스케줄러 또는 vLLM에 직접 보낸다',
            'hat-trace-sim — sends C5 load straight to the scheduler or to vLLM'),
        dict(id='tsim', name=bil('hat-trace-sim', 'hat-trace-sim'), kind='optional', tag=DESIGN,
             lines=[bil('멀티턴 대화 · 서브에이전트 SPAWN/JOIN 의존 그래프', 'Multi-turn sessions · subagent SPAWN/JOIN dependency graph'),
                    bil('개루프 · 폐루프 도착 제어, 시간은 가상 시계로만 전진', 'Open-loop and closed-loop arrivals, time moved only by the virtual clock'),
                    bil('합성 부하는 명시 요청 때만, 별도 계보로 표시', 'Synthetic load only on explicit request, tagged with its own lineage'),
                    bil('대상 선택: hat-scheduler-sim 또는 무수정 vLLM', 'Target: hat-scheduler-sim or the unmodified vLLM')]),
        [dict(id='trace', name=bil('hat-trace', 'hat-trace'), kind='optional', tag=DESIGN,
              lines=[bil('C5 트레이스 번들을 낸다', 'Emits the C5 trace bundle'),
                     bil('측정 · 가져옴 · 합성 계보', 'Measured · imported · synthetic lineage')],
              ecls='muted', label=bil('C5 번들', 'C5 bundle')),
         dict(id='plane', name=bil('HAT Plane · CLI', 'HAT Plane · CLI'), kind='artifact',
              lines=[bil('부하율 · 시드 · 대상을 정한다', 'Sets load rate, seed and target'),
                     bil('합성이면 별도 계보를 강제한다', 'Forces a separate lineage for synthetic load')],
              ecls='link', label=bil('부하율 · 시드 · 대상', 'rate · seed · target'))],
        [dict(id='sched', name=bil('hat-scheduler-sim', 'hat-scheduler-sim'), kind='optional', tag=DESIGN,
              lines=[bil('여러 P/D vLLM 인스턴스로 나눈다', 'Spreads requests over P/D vLLM instances'),
                     bil('폐루프 완료 콜백을 돌려준다', 'Returns closed-loop completion callbacks')],
              dir='bidir', ecls='link', ecls2='ok',
              label=bil('C6 작업 이벤트', 'C6 workload events'), label2=bil('완료 콜백', 'completion callback')),
         dict(id='vllm', name=bil('무수정 vLLM', 'Unmodified vLLM'), kind='external',
              lines=[bil('실제 GPU 노드 또는 OOT 시뮬레이션', 'Real GPU node or OOT simulation'),
                     bil('OpenAI 호환 엔드포인트로만 받는다', 'Accepts only the OpenAI-compatible endpoint')],
              dir='bidir', ecls='link', ecls2='ok',
              label=bil('HTTP POST /v1/*', 'HTTP POST /v1/*'), label2=bil('SSE · 사용량', 'SSE stream · usage'))],
        [LEGEND_DESIGN,
         ('external', bil('무수정 vLLM', 'Unmodified vLLM')),
         ('artifact', bil('제어 평면', 'Control plane')),
         ('e-link', bil('요청 · 설정', 'Request · setting')),
         ('e-ok-d', bil('응답 · 완료', 'Reply · completion')),
         ('e-muted', bil('파일 전달', 'File hand-off'))])

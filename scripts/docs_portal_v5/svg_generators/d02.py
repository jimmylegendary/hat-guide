"""02 - zero-modification coupling: entry_points -> HatPlatform/_ForbiddenNvml -> PrivateUse1 'hat:0' -> runtime links."""
from svggen import Diagram, bil


def build():
    d = Diagram('hgd02', '02', 960, 1200,
                ('무수정 vLLM 결합: entry_points, 플랫폼 위장, PrivateUse1 무중량 기판, 런타임 연결',
                 'Zero-modification coupling: entry points, platform disguise, weightless PrivateUse1 substrate and runtime links'),
                ('vLLM 코드를 고치지 않고 부팅 세 단계로 HAT 기판을 얹고, 이어서 hattorch가 hat-rp, hat-sequence, hatir와 어떻게 연결되는지 시퀀스로 보인다.',
                 'Three boot stages put the HAT substrate beneath unmodified vLLM, then a sequence shows how hattorch connects to hat-rp, hat-sequence and hatir.'))
    d.free_label(32, 28, bil('부팅 — 세 단계', 'Boot — three stages'), cls='ey', mono=True, avail=600)
    cw, gap, y0 = 272, 40, 48
    xs = [32, 32 + cw + gap, 32 + 2 * (cw + gap)]
    d.node('s1', xs[0], y0, cw, 124, bil('① 진입점 기생', '① Entry-point parasitism'),
           subs=[('vllm.platform_plugins', 'vllm.platform_plugins'), ('vllm.general_plugins', 'vllm.general_plugins')],
           lines=[bil('vLLM이 부팅하며 스스로 로드한다', 'vLLM loads them itself at boot'), bil('vLLM 소스 수정 0줄', '0 lines of vLLM source changed')])
    d.node('s2', xs[1], y0, cw, 124, bil('② 플랫폼 위장', '② Platform disguise'),
           subs=[('HatPlatform', 'HatPlatform'), ('_ForbiddenNvml', '_ForbiddenNvml')],
           lines=[bil('질의는 .hw 트윈이 대신 답한다', 'queries answered by the .hw twin'), bil('실제 GPU·NVML 접근은 차단', 'real GPU and NVML access blocked')])
    d.node('s3', xs[2], y0, cw, 124, bil("③ PrivateUse1 'hat:0'", "③ PrivateUse1 'hat:0'"),
           subs=[('WeightlessAllocator', 'WeightlessAllocator'), ('physical_bytes == 0', 'physical_bytes == 0')],
           lines=[bil('논리 할당만 센다 · 물리 포인터 없음', 'counts logical bytes only · no pointer'),
                  bil('가드·스트림·스토리지 정체성 보존', 'guard, stream, storage identity kept')], kind='focal')
    for a, b, na, nb in ((xs[0] + cw, xs[1], 's1', 's2'), (xs[1] + cw, xs[2], 's2', 's3')):
        d.edge([(a, y0 + 60), (b, y0 + 60)], cls='muted', src=na, dst=nb)

    d.free_label(32, 212, bil('④ 런타임 연결 — hattorch ↔ hatir / HAT RP / hat-sequence', '④ Runtime links — hattorch ↔ hatir / HAT RP / hat-sequence'),
                 cls='ey', mono=True, avail=896)
    names = [('vllm', bil('vLLM', 'vLLM')), ('torch', bil('hattorch', 'hattorch')), ('ir', bil('hatir', 'hatir')),
             ('rp', bil('HAT RP', 'HAT RP')), ('seq', bil('hat-sequence', 'hat-sequence'))]
    cx = [104, 292, 480, 668, 856]
    hy = 228
    top, bottom = hy + 40, 640
    for (nid, nm), x in zip(names, cx):
        d.node(nid, x - 72, hy, 144, 40, nm, kind='backend')
        d.lifeline(x, top, bottom)
    X = dict(zip(['vllm', 'torch', 'ir', 'rp', 'seq'], cx))
    msgs = [
        # (y, from, to, label, class, dashed)
        (296, 'vllm', 'rp', bil('KV 예산 질의', 'available memory?'), 'muted', False),
        (328, 'rp', 'vllm', bil('num_gpu_blocks', 'num_gpu_blocks'), 'muted', True),
        (376, 'vllm', 'seq', bil('요청 진행', 'request progress'), 'muted', False),
        (408, 'seq', 'rp', bil('티어 거주 갱신', 'tier residency'), 'muted', False),
        (456, 'vllm', 'torch', bil('연산 디스패치', 'dispatch op'), 'muted', False),
        (488, 'torch', 'ir', bil('op_registry', 'op_registry'), 'link', False),
        (520, 'ir', 'torch', bil('무중량 텐서', 'weightless out'), 'muted', True),
        (568, 'rp', 'ir', bil('RPResourceState', 'RPResourceState'), 'link', False),
        (600, 'ir', 'rp', bil('실행 이벤트', 'events ledger'), 'link', False),
    ]
    # label anchors: the first gap after the sender (or between the two lifelines) so no label sits on a lifeline
    anchors = {(296, 'vllm'): 198, (328, 'rp'): 198, (376, 'vllm'): 198, (408, 'seq'): 762, (456, 'vllm'): 198,
               (488, 'torch'): 386, (520, 'ir'): 386, (568, 'rp'): 574, (600, 'ir'): 574}
    for y, a, b, lab, cls, dashed in msgs:
        e = d.edge([(X[a], y), (X[b], y)], cls=cls, dashed=dashed)
        d.label_h(e, anchors[(y, a)], lab)
    d.finish([('backend', bil('모듈 · 생명선', 'Module · lifeline')), ('focal', bil('무중량 기판 (결합의 핵심)', 'Weightless substrate (the coupling)')),
              ('e-muted', bil('호출', 'Call')), ('e-muted-d', bil('반환', 'Return')), ('e-link', bil('계약 산출물 접근', 'Contract-artifact access'))], y=bottom + 8)
    return d

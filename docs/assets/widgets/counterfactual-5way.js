/* HAT counterfactual necessity — switch each of the five elements off and watch the architecture break.
 * Self-contained, no network. URL: ?off=pu1,hatir&focus=hatir&lang=ko|en&theme=light|dark
 * Host: postMessage {type:'hat-guide:theme'|'hat-guide:lang', ...}; out: 'hat-guide:ready' and 'hat-guide:height'.
 * Every element is argued by the same four-step causal chain:
 *   (1) primary technical loss -> (2) runtime / physics cascade distortion -> (3) system / SoC undecidable
 *   -> (4) real end-experience damage. Code evidence names repository, file and symbol only. */
(function () {
  'use strict';

  var ID = 'counterfactual-5way', MSG = 'hat-guide:';
  var LANGS = ['ko', 'en'], THEMES = ['light', 'dark'];
  var EMBEDDED = (function () { try { return window.parent !== window; } catch (e) { return true; } })();
  function B(ko, en) { return { ko: ko, en: en }; }

  var UI = {
    ko: {
      title: '5대 요소 반사실적 부재 증명', lang: '언어', theme: '테마', light: '라이트', dark: '다크',
      switches: '5대 요소', switchesLead: '요소를 끄면 그 요소가 없는 세계가 어떻게 되는지 아래에서 바로 확인한다.',
      presets: '프리셋', baseline: '기준', single: '하나만 제거', combined: '복합 제거',
      allOn: '모두 켬', allOff: '모두 끔', on: '켜짐', off: '꺼짐',
      arch: '아키텍처 파이프라인', contracts: '계약', caps: '여전히 할 수 있는 일', cot: '4단계 인과 사슬',
      intact: '연결됨', severed: '끊김', collapse: '붕괴 지점', needs: '필요', missing: '꺼진 요소', isolated: '연결이 끊겨 일부 기능을 잃는다',
      lost: '잃음', kept: '가능', evidence: '코드 근거',
      hint: '위에서 요소를 하나 이상 끄면 그 요소의 인과 사슬이 여기에 나타난다. 모두 켠 상태는 5대 요소가 맞물린 기준선이다.',
      s1: '① 1차 기술 결손', s2: '② 런타임·물리 연쇄 왜곡', s3: '③ 시스템·SoC 판별 불능', s4: '④ End-Experience 실질적 손해',
      sumNone: '모든 계약이 연결돼 있다. 아무 요소도 끄지 않은 기준선이다.',
      sum: function (n, c, k) { return n + '개 계약이 끊겼다 · 붕괴 지점: ' + c + ' · 잃은 능력 ' + k + '개'; },
      sumOff: function (n) { return n + '개 요소가 꺼져 있다'; },
      announce: '상태', roadmap: '로드맵'
    },
    en: {
      title: 'Counterfactual necessity of the five elements', lang: 'Language', theme: 'Theme', light: 'Light', dark: 'Dark',
      switches: 'Five elements', switchesLead: 'Switch an element off and read below what the world without it looks like.',
      presets: 'Presets', baseline: 'Baseline', single: 'Remove one', combined: 'Remove several',
      allOn: 'All on', allOff: 'All off', on: 'ON', off: 'OFF',
      arch: 'Architecture pipeline', contracts: 'Contracts', caps: 'What you can still do', cot: 'Four-step causal chain',
      intact: 'intact', severed: 'severed', collapse: 'Collapse point', needs: 'needs', missing: 'switched off', isolated: 'a connection is cut, so part of its function is lost',
      lost: 'lost', kept: 'available', evidence: 'Code evidence',
      hint: 'Switch at least one element off above and its causal chain appears here. With everything on you have the baseline in which the five elements mesh.',
      s1: '① Primary technical loss', s2: '② Runtime and physics cascade distortion', s3: '③ System / SoC question becomes undecidable', s4: '④ Real end-experience damage',
      sumNone: 'Every contract is intact. This is the baseline with nothing switched off.',
      sum: function (n, c, k) { return n + ' contract(s) severed · collapse point: ' + c + ' · ' + k + ' capability(ies) lost'; },
      sumOff: function (n) { return n + ' element(s) switched off'; },
      announce: 'State', roadmap: 'Roadmap'
    }
  };

  var ELEMENTS = [
    { id: 'pu1', name: "PrivateUse1 'hat:0'", role: B('물리 메모리 0바이트짜리 정식 가속기 슬롯', 'the official accelerator slot with zero physical memory'), code: 'WeightlessAllocator · HatGuardImpl' },
    { id: 'hattorch', name: 'hattorch', role: B('OOT 플랫폼 위장과 디스패치 가로채기', 'OOT platform disguise and dispatch capture'), code: 'HatPlatform · _ForbiddenNvml · HatCapture' },
    { id: 'hatir', name: 'hatir', role: B('커스텀 커널 의미론과 물리 로워링', 'custom-kernel semantics and physical lowering'), code: 'op_registry · DynamicTilingOptimizer · unfold' },
    { id: 'rp', name: 'hat-rp', role: B('주소 구간 메모리 기판 · 동적 자원 상태 · 이벤트 원장', 'address-range memory substrate, dynamic resource state, event ledger'), code: 'RPResourceState · Extent · MemStore' },
    { id: 'seq', name: 'hat-sequence', role: B('KV 수명 · 프리픽스 · 스필 정책 엔진', 'KV lifetime, prefix and spill policy engine'), code: 'plan_prefix_hit · HatSequenceOffloadingManager' }
  ];
  function elById(id) { return ELEMENTS.filter(function (e) { return e.id === id; })[0]; }

  // Contracts: a contract is intact only while every element it needs is on.
  var CONTRACTS = [
    { id: 'c1', needs: ['hattorch'], short: B('플랫폼 위장', 'platform disguise'), code: 'vllm.platform_plugins → HatPlatform',
      text: B('entry_points가 HatPlatform을 등록해 vLLM이 HAT을 실제 플랫폼으로 인식한다', 'entry_points register HatPlatform so vLLM sees HAT as its real platform') },
    { id: 'c2', needs: ['hattorch', 'pu1'], short: B('기판 등록', 'substrate'), code: "PrivateUse1 → 'hat:0' · physical_bytes == 0",
      text: B('PrivateUse1이 hat:0으로 등록되고 WeightlessAllocator가 논리 할당만 센다', 'PrivateUse1 is registered as hat:0 and WeightlessAllocator counts logical allocations only') },
    { id: 'c3', needs: ['hattorch', 'rp'], short: B('KV 예산', 'KV budget'), code: 'determine_available_memory() → num_gpu_blocks',
      text: B('HAT RP가 트윈 티어 용량에서 가중치·활성화·여유분을 뺀 KV 예산을 돌려준다', 'HAT RP returns the twin tier capacity minus weights, activations and headroom as the KV budget') },
    { id: 'c4', needs: ['hattorch', 'seq', 'rp'], short: B('KV 정책', 'KV policy'), code: 'KVConnectorFactory → tier residency',
      text: B('KV 커넥터가 hat-sequence를 구동하고 티어 거주 변화가 HAT RP에 반영된다', 'the KV connector drives hat-sequence and tier residency changes land in HAT RP') },
    { id: 'c5', needs: ['rp', 'hatir'], short: B('자원 루프', 'resource loop'), code: 'RPResourceState → DynamicTilingOptimizer',
      text: B('RPResourceState가 DynamicTilingOptimizer로 들어가 남은 자원에 맞게 타일을 다시 맞춘다', 'RPResourceState feeds DynamicTilingOptimizer, which refits tiles to what is left') },
    { id: 'c6', needs: ['hattorch', 'hatir'], short: B('커널 계약', 'kernel contract'), code: 'op_registry → in-place output contract',
      text: B('op_registry가 커스텀 커널의 출력·in-place 계약을 hattorch 디스패치에 돌려준다', 'op_registry gives the hattorch dispatch bridge the output and in-place contract of custom kernels') }
  ];
  function contractById(id) { return CONTRACTS.filter(function (c) { return c.id === id; })[0]; }

  var CAPS = [
    { needs: ['hattorch', 'pu1'], t: B('무수정 vLLM 부팅', 'Boot unmodified vLLM') },
    { needs: ['pu1', 'hattorch'], t: B('실리콘 없이 대형 모델 실행 (물리 0바이트)', 'Run a large model with no silicon (physical bytes 0)') },
    { needs: ['hattorch'], t: B('신모델·새 옵션을 당일 평가', 'Evaluate new models and options on day one') },
    { needs: ['hattorch', 'hatir'], t: B('커스텀 커널 인자 의미 해석', 'Resolve custom-kernel argument semantics') },
    { needs: ['hatir', 'hattorch'], t: B('SoC 컴포넌트별 병목 귀속', 'Attribute bottlenecks to SoC components') },
    { needs: ['rp', 'hatir', 'hattorch'], t: B('동적 자원을 반영한 L2 타일링', 'Resource-aware L2 tiling') },
    { needs: ['seq', 'rp', 'hattorch'], t: B('프리픽스 · 스필 정책 비교', 'Compare prefix-reuse and spill policies') }
  ];

  // Four-step chains. Keep each step to the causal claim; the long form lives in the Architecture Book chapter.
  var COT = {
    pu1: {
      steps: [
        B("PyTorch C++ 디스패처 안의 '물리 메모리 0바이트짜리 정식 가속기 디바이스 슬롯'이 사라진다.",
          "The official accelerator device slot with zero physical memory disappears from PyTorch's C++ dispatcher."),
        B('cuda:0으로 우회하면 텐서마다 실제 VRAM이 할당되고, meta 텐서만 쓰면 디바이스 가드·스트림·스토리지 정체성이 깨져 vLLM 워커의 텐서 수명·인덱싱 계약이 도중에 무너진다.',
          'Falling back to cuda:0 forces real VRAM per tensor, and using only meta tensors breaks the device guard, stream and storage identity, so the tensor lifetime and indexing contract of the vLLM worker collapses midway.'),
        B('실물 가속기 없이는 대형 모델의 무수정 vLLM 부팅과 실행 자체가 성립하지 않는다.',
          'Without a physical accelerator, booting and running a large model on unmodified vLLM is not possible at all.'),
        B('CPU 호스트 한 대에서 아직 실리콘이 없는 1TB급 칩 위에 수백B 모델을 띄우는 Pre-silicon 실험이 막히고, 시뮬레이션을 돌리려고 실물 멀티노드 GPU 클러스터부터 빌려야 한다.',
          'A pre-silicon experiment that puts a model of hundreds of billions of parameters on a 1TB-class chip that does not exist yet, from one CPU host, is blocked, and you must first rent a physical multi-node GPU cluster just to run the simulation.')
      ],
      code: ['hattorch › weightless_backend.cpp › WeightlessAllocator', 'hattorch › weightless_backend.cpp › HatGuardImpl']
    },
    hattorch: {
      steps: [
        B('vLLM OOT 플러그인 위장 계층(HatPlatform)과 PyTorch 디스패치·커스텀 심볼 가로채기(TorchDispatchMode + op-symbol shim)가 사라진다.',
          'The vLLM OOT plugin disguise layer (HatPlatform) and the PyTorch dispatch and custom-symbol interception (TorchDispatchMode plus an op-symbol shim) disappear.'),
        B('vLLM이 부팅 즉시 NVML·NCCL·torch.cuda를 직접 호출해 죽거나, 막으려면 vLLM 내부 모델·어텐션·MoE·분산 코드를 파일마다 포크해 계측 코드를 넣어야 한다.',
          'vLLM calls NVML, NCCL and torch.cuda directly at boot and dies, or you must fork its model, attention, MoE and distributed code file by file to insert instrumentation.'),
        B("업스트림 vLLM과의 '수정 0건' 분리가 깨져, 신규 모델과 추론 옵션이 나올 때마다 사람이 수식을 다시 해석하고 포팅하는 루프에 갇힌다.",
          'The zero-modification split from upstream vLLM breaks, and every new model or inference option traps a person in a loop of re-deriving and porting the math.'),
        B('신모델이나 새 서빙 옵션이 발표된 날 하드웨어 트윈을 평가하는 속도를 잃고 수 주~수 개월을 기다리며, 예측 오차가 HW 병목인지 포팅 버그인지도 확신할 수 없다.',
          'You lose the speed of evaluating a hardware twin the day a new model or serving option is announced, wait weeks to months, and cannot tell whether a prediction error is a hardware bottleneck or a porting bug.')
      ],
      code: ['hattorch › platform.py › HatPlatform', 'hattorch › platform.py › _ForbiddenNvml', 'hattorch › dispatch.py › HatCapture']
    },
    hatir: {
      steps: [
        B('vLLM 커스텀 커널의 의미론·출력 계약 레지스트리(op_registry)와, hat-schema의 메모리 계층·프로그래밍 모델을 커널 실행으로 내리는 코드젠-프리 물리 로워링 계층이 사라진다.',
          'The registry of custom-kernel semantics and output contracts (op_registry) and the codegen-free physical lowering layer that turns the hat-schema memory hierarchy and programming model into kernel execution disappear.'),
        B('핵심 연산이 불투명 커스텀 커널(unified_attention, moe_forward, mla, gdn …)이라 어떤 인자가 in-place 출력인지 몰라 무수정 forward가 끊기고, shape만 더하면 kv_cache 예약 풀 전체와 비활성 전문가까지 읽는 것으로 수십~수백 배 오독한다. 선언한 메모리 구조를 타일링과 데이터 이동으로 매핑할 표현 계층도 증발한다.',
          'The core ops are opaque custom kernels (unified_attention, moe_forward, mla, gdn …), so without knowing which arguments are in-place outputs the unmodified forward breaks, and adding shapes alone misreads the whole reserved kv_cache pool and inactive experts by tens to hundreds of times. The layer that maps the declared memory structure onto tiling and data movement also evaporates.'),
        B('커널 런치 오버헤드, CUDA Graph 상각, N:M 퓨전, 온칩 타일 재사용, 6개 범주 × 18개 SoC 컴포넌트별 병목 귀속이 불가능해진다.',
          'Kernel launch overhead, CUDA Graph amortization, N:M fusion, on-chip tile reuse and bottleneck attribution over 6 categories × 18 SoC components all become impossible.'),
        B("최신 커스텀 커널 모델을 아예 태우지 못하거나, 피크 TFLOPS와 대역폭만 같으면 SRAM 크기·타일 매핑·CUDA Graph·NoC를 바꿔도 같은 숫자가 나오는 '장님 DSE'가 되어 마이크로아키텍처 결정을 내릴 수 없다.",
          "You cannot run the newest custom-kernel models at all, or the study becomes a 'blind DSE' that returns the same number whenever peak TFLOPS and bandwidth match, whatever you change in SRAM size, tile mapping, CUDA Graph or NoC, so no microarchitecture decision can be made.")
      ],
      code: ['hatir › op_registry.py › get_registered_op', 'hatir › dynamic_optimizer.py › DynamicTilingOptimizer', 'hatir › unfold.py › unfold']
    },
    rp: {
      steps: [
        B('전 메모리 디바이스의 주소 구간([va_start, va_end)) 기반 메모리 기판(Extent · MemStore), 동적 자원 상태(RPResourceState), 실행 이벤트 원장(hatrp-events.jsonl)이 사라진다.',
          'The address-range ([va_start, va_end)) memory substrate across all memory devices (Extent and MemStore), the dynamic resource state (RPResourceState) and the execution event ledger (hatrp-events.jsonl) disappear.'),
        B('주소 구간 단위 last-writer 추적과 피연산자별 거주 티어(operand_tiers)가 사라져, 지금 L2에서 작동하는 동적 자원 반영(RPResourceState → DynamicTilingOptimizer)이 멈추고 스케줄러와 vLLM의 자원 시야가 갈라진다. L3의 주소 상태기계(Macro DES)도 성립하지 않는다.',
          'Last-writer tracking per address range and the per-operand residency tier (operand_tiers) vanish, so the dynamic resource feedback that works in L2 today (RPResourceState → DynamicTilingOptimizer) stops and the scheduler and vLLM see different resources. The L3 address state machine (Macro DES) cannot exist either.'),
        B('L2는 모든 커널이 항상 빈 칩 전체를 독점하고 단일 메모리에만 놓인다는 정적 가정에 갇히고, L3 시간축 리플레이와 상태 기반 차세대 메모리 모델링은 원천 불가능해진다.',
          'L2 is stuck in the static assumption that every kernel always owns the whole empty chip and sits in one memory, and L3 temporal replay and stateful next-generation memory modeling become impossible from the start.'),
        B('동시 실행과 캐시 점유 변화로 가용 SM·SRAM이 줄 때 생기는 성능 절벽, HBM+CXL·LPDDR 2-티어 배치의 손익분기점, HBM-PIM 같은 상태 기반 메모리 DSE를 설계하고 검증할 수 없다.',
          'You cannot design or verify the performance cliff when concurrent execution and cache occupancy shrink the available SMs and SRAM, the break-even point of HBM+CXL or LPDDR two-tier placement, or a stateful memory DSE such as HBM-PIM.')
      ],
      code: ['hat-rp › resource_state.py › RPResourceState', 'hat-rp › extent.py › Extent', 'hat-rp › dataplane.py › MemStore', 'hat-rp › events.py › HATRPEventLedger']
    },
    seq: {
      steps: [
        B('요청 시퀀스 시간축을 따라 KV 블록의 할당, 콘텐츠 주소화 프리픽스 히트, 축출, 계층 간 스필·복원을 구동하는 시퀀스 수명 정책 엔진이 사라진다.',
          'The sequence-lifetime policy engine that drives KV block allocation, content-addressed prefix hits, eviction and spill or restore between tiers along the request timeline disappears.'),
        B('hat-rp에 주소 공간과 티어 기판이 있어도, 멀티턴·배치 요청이 이어질 때 어느 시점에 어떤 KV 블록이 재사용되거나 하위 티어로 스필되고 다시 복원되는지(PCIe·패브릭 전송 유발) 상태 전이를 일으킬 주체가 없다.',
          'Even with the address space and tier substrate in hat-rp, nothing causes the state transitions that decide when a KV block is reused, spilled to a lower tier and restored again (triggering PCIe or fabric transfers) across multi-turn and batched requests.'),
        B('과거 요청 이력이 없는 단발성 정적 forward만 볼 수 있고, 프리픽스 캐싱(APC · LMCache · Mooncake · Dynamo 정책)과 동적 KV 스필 트래픽을 비교할 수 없다.',
          'You can only see a one-shot static forward with no request history, and cannot compare prefix caching (APC, LMCache, Mooncake and Dynamo policies) or dynamic KV spill traffic.'),
        B('멀티턴 대화·에이전트 루프·공유 시스템 프롬프트에서 프리픽스 재사용이 TTFT를 얼마나 줄이는지, 스필·복원이 테일 레이턴시를 얼마나 갉아먹는지, 비싼 HBM 대신 계층 메모리와 KV 정책으로 전력·원가를 아낄 수 있는지 답할 수 없다.',
          'You cannot answer how much prefix reuse cuts TTFT in multi-turn chats, agent loops and shared system prompts, how much spill and restore eats tail latency, or whether tiered memory plus a KV policy can save power and cost instead of expensive HBM.')
      ],
      code: ['hat-sequence › prefix_reuse.py › plan_prefix_hit', 'hat-sequence › offload_manager.py › HatSequenceOffloadingManager']
    }
  };

  var PRESETS = [
    { group: 'baseline', id: 'all-on', label: B('모두 켬', 'All on'), off: [] },
    { group: 'single', id: 'no-pu1', label: B("PrivateUse1 없이", "No PrivateUse1"), off: ['pu1'] },
    { group: 'single', id: 'no-hattorch', label: B('hattorch 없이', 'No hattorch'), off: ['hattorch'] },
    { group: 'single', id: 'no-hatir', label: B('hatir 없이', 'No hatir'), off: ['hatir'] },
    { group: 'single', id: 'no-rp', label: B('hat-rp 없이', 'No hat-rp'), off: ['rp'] },
    { group: 'single', id: 'no-seq', label: B('hat-sequence 없이', 'No hat-sequence'), off: ['seq'] },
    { group: 'combined', id: 'no-coupling', label: B('무수정 결합 스택 제거', 'Remove the coupling stack'), off: ['pu1', 'hattorch'] },
    { group: 'combined', id: 'no-state', label: B('상태·정책 스택 제거', 'Remove the state stack'), off: ['rp', 'seq'] },
    { group: 'combined', id: 'all-off', label: B('모두 끔', 'All off'), off: ['pu1', 'hattorch', 'hatir', 'rp', 'seq'] }
  ];

  var state = { lang: 'ko', theme: null, explicit: false, off: {}, focus: null };
  var el = {};

  function t(k) { var v = (UI[state.lang] || UI.en)[k]; return v !== undefined ? v : UI.en[k]; }
  function pick(p) { return p ? (p[state.lang] || p.en) : ''; }
  function setAttrs(n, a) { if (!a) return n; Object.keys(a).forEach(function (k) { var v = a[k]; if (v === null || v === undefined || v === false) return; if (k === 'text') n.textContent = v; else n.setAttribute(k, v === true ? '' : String(v)); }); return n; }
  function kids(n, c) { (c || []).forEach(function (x) { if (x) n.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); }); return n; }
  function h(tag, a, c) { return kids(setAttrs(document.createElement(tag), a), c); }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
  function isOn(id) { return !state.off[id]; }
  function offIds() { return ELEMENTS.filter(function (e) { return state.off[e.id]; }).map(function (e) { return e.id; }); }
  function missingOf(c) { return c.needs.filter(function (n) { return !isOn(n); }); }

  // ── params / theme / language ────────────────────────────────────────
  function readParams() {
    var p = new URLSearchParams(location.search), lang = p.get('lang'), th = p.get('theme');
    if (LANGS.indexOf(lang) < 0) lang = /^ko/i.test(navigator.language || '') ? 'ko' : (/^en/i.test(navigator.language || '') ? 'en' : 'ko');
    var off = {};
    (p.get('off') || '').split(',').forEach(function (id) { if (elById(id.trim())) off[id.trim()] = true; });
    var focus = p.get('focus');
    return { lang: lang, theme: THEMES.indexOf(th) >= 0 ? th : null, off: off, focus: elById(focus) ? focus : null };
  }
  function resolvedTheme() { return state.theme || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'); }
  function applyTheme(theme, explicit) {
    state.theme = theme; state.explicit = state.explicit || !!explicit;
    document.documentElement.setAttribute('data-theme', theme);
    if (el.app) { refreshSegs(); syncUrl(); }
  }
  function applyLang(lang) {
    if (LANGS.indexOf(lang) < 0) return;
    state.lang = lang; document.documentElement.lang = lang;
    if (el.app) { render(); syncUrl(); }
  }
  function query(offList, lang) {
    var p = new URLSearchParams();
    if (offList.length) p.set('off', offList.join(','));
    if (state.focus && offList.indexOf(state.focus) >= 0) p.set('focus', state.focus);
    p.set('lang', lang || state.lang);
    if (state.explicit && state.theme) p.set('theme', state.theme);
    return '?' + p.toString();
  }
  function syncUrl() { try { history.replaceState(null, '', location.pathname + query(offIds())); } catch (e) { /* sandboxed */ } }
  function post(msg) { try { window.parent.postMessage(msg, location.protocol === 'file:' || location.origin === 'null' ? '*' : location.origin); } catch (e) { /* no parent */ } }
  function reportHeight() { if (EMBEDDED) post({ type: MSG + 'height', id: ID, height: Math.ceil(document.documentElement.getBoundingClientRect().height) }); }

  // ── rendering ────────────────────────────────────────────────────────
  function refreshSegs() {
    Array.prototype.forEach.call(el.langSeg.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === state.lang)); });
    var rt = resolvedTheme();
    Array.prototype.forEach.call(el.themeSeg.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === rt)); });
  }
  function setOff(list, keepFocusId) {
    state.off = {}; list.forEach(function (id) { state.off[id] = true; });
    var o = offIds();
    if (o.indexOf(state.focus) < 0) state.focus = o[0] || null;
    render(keepFocusId); syncUrl();
  }
  function toggle(id) {
    var next = offIds(); var i = next.indexOf(id);
    if (i >= 0) next.splice(i, 1); else { next.push(id); state.focus = id; }
    setOff(next, 'sw-' + id);
  }

  function connector(cid, orient) {
    var c = contractById(cid), miss = missingOf(c), sev = miss.length > 0;
    var first = CONTRACTS.filter(function (x) { return missingOf(x).length > 0; })[0];
    var box = h('div', { class: 'conn ' + (orient === 'h' ? 'h ' : '') + (sev ? 'severed' : 'intact'), role: 'img', 'aria-label': pick(c.short) + ': ' + (sev ? t('severed') : t('intact')) });
    box.appendChild(h('span', { class: 'ln', 'aria-hidden': 'true' }));
    box.appendChild(h('span', { class: 'ic', 'aria-hidden': 'true', text: sev ? '✕' : '✓' }));
    box.appendChild(h('span', { class: 'lb', text: pick(c.short) + (sev ? ' · ' + t('severed') : '') }));
    if (sev && first && first.id === c.id) box.appendChild(h('span', { class: 'cp', text: t('collapse') }));
    return box;
  }
  function layerCard(e) {
    var on = isOn(e.id), isolated = on && CONTRACTS.some(function (c) { return c.needs.indexOf(e.id) >= 0 && missingOf(c).length > 0; });
    var card = h('div', { class: 'layer ' + (on ? 'on' : 'off') });
    card.appendChild(h('div', null, [h('span', { class: 'nm', text: e.name }), h('span', { class: 'st', text: on ? '● ' + t('on') : '✕ ' + t('off') })]));
    card.appendChild(h('span', { class: 'ds', text: pick(e.role) }));
    card.appendChild(h('span', { class: 'cd', text: e.code }));
    if (isolated) card.appendChild(h('span', { class: 'warn', text: '⚠ ' + t('isolated') }));
    return card;
  }
  function spacer() { return h('div', { class: 'spc', 'aria-hidden': 'true' }); }

  function render(restoreId) {
    var app = el.app; clear(app);
    document.title = t('title');
    var langSeg = h('div', { class: 'seg', role: 'group', 'aria-label': t('lang') });
    LANGS.forEach(function (l) { var b = h('button', { type: 'button', 'data-v': l, text: l.toUpperCase() }); b.addEventListener('click', function () { applyLang(l); }); langSeg.appendChild(b); });
    var themeSeg = h('div', { class: 'seg', role: 'group', 'aria-label': t('theme') });
    THEMES.forEach(function (th) { var b = h('button', { type: 'button', 'data-v': th, text: t(th) }); b.addEventListener('click', function () { applyTheme(th, true); }); themeSeg.appendChild(b); });
    el.langSeg = langSeg; el.themeSeg = themeSeg;
    app.appendChild(h('div', { class: 'head' }, [h('h1', { text: t('title') }), langSeg, themeSeg]));

    // ── control panel
    var panel = h('aside', { class: 'panel', 'aria-label': t('switches') });
    panel.appendChild(h('h2', { class: 'sec', text: t('switches') }));
    panel.appendChild(h('p', { class: 'lead', text: t('switchesLead') }));
    var list = h('ul', { class: 'switches' });
    ELEMENTS.forEach(function (e) {
      var on = isOn(e.id);
      var tg = h('button', { type: 'button', class: 'toggle', role: 'switch', id: 'sw-' + e.id, 'aria-checked': String(on), 'aria-label': e.name + ': ' + (on ? t('on') : t('off')) }, [h('span', { class: 'kn', 'aria-hidden': 'true' }), h('span', { text: on ? t('on') : t('off') })]);
      tg.addEventListener('click', function () { toggle(e.id); });
      list.appendChild(h('li', { class: 'sw ' + (on ? 'on' : 'off') }, [h('span', { class: 'tx' }, [h('span', { class: 'nm', text: e.name }), h('span', { class: 'ds', text: pick(e.role) })]), tg]));
    });
    panel.appendChild(list);
    var presets = h('div', { class: 'presets' });
    [['baseline', t('baseline')], ['single', t('single')], ['combined', t('combined')]].forEach(function (g) {
      var row = h('div', { class: 'row' });
      PRESETS.filter(function (p) { return p.group === g[0]; }).forEach(function (p) {
        var cur = JSON.stringify(offIds().slice().sort()) === JSON.stringify(p.off.slice().sort());
        var a = h('a', { class: 'preset', href: query(p.off.slice()), 'aria-current': cur ? 'true' : null, text: pick(p.label) });
        a.addEventListener('click', function (ev) { ev.preventDefault(); setOff(p.off.slice()); });
        row.appendChild(a);
      });
      presets.appendChild(h('div', null, [h('h3', { text: g[1] }), row]));
    });
    panel.appendChild(presets);

    // ── stage
    var stage = h('div', { class: 'stage' });
    var arch = h('div', { class: 'arch' });
    var vllm = h('div', { class: 'layer fixed g-full' }, [h('div', null, [h('span', { class: 'nm', text: 'vLLM' })]),
      h('span', { class: 'ds', text: pick(B('무수정 · 항상 켜짐 — 실제 스케줄러와 엔진이 그대로 돈다', 'unmodified · always on — the real scheduler and engine run as shipped')) })]);
    arch.appendChild(vllm);
    arch.appendChild(connector('c1', 'v')); arch.appendChild(spacer()); arch.appendChild(spacer());
    arch.appendChild(layerCard(elById('hattorch'))); arch.appendChild(connector('c2', 'h')); arch.appendChild(layerCard(elById('pu1')));
    arch.appendChild(connector('c3', 'v')); arch.appendChild(spacer()); arch.appendChild(spacer());
    arch.appendChild(layerCard(elById('rp'))); arch.appendChild(connector('c4', 'h')); arch.appendChild(layerCard(elById('seq')));
    arch.appendChild(connector('c5', 'v')); arch.appendChild(spacer()); arch.appendChild(spacer());
    var ir = layerCard(elById('hatir'));
    var c6 = contractById('c6'), sev6 = missingOf(c6).length > 0;
    ir.appendChild(h('div', { class: 'sub' }, [h('span', { class: 'chip ' + (sev6 ? 'bad' : 'ok'), text: (sev6 ? '✕ ' : '✓ ') + pick(c6.short) + ' · ' + (sev6 ? t('severed') : t('intact')) })]));
    arch.appendChild(ir); arch.appendChild(spacer()); arch.appendChild(spacer());

    var contracts = h('ul', { class: 'contracts', 'aria-label': t('contracts') });
    CONTRACTS.forEach(function (c) {
      var miss = missingOf(c), sev = miss.length > 0;
      var li = h('li', { class: sev ? 'severed' : 'intact' }, [
        h('span', { class: 'ic', 'aria-hidden': 'true', text: sev ? '✕' : '✓' }),
        h('span', null, [pick(c.text), h('span', { class: 'sr', text: ' — ' + (sev ? t('severed') : t('intact')) })]),
        h('span', { class: 'cd', text: c.code })
      ]);
      if (sev) li.appendChild(h('span', { class: 'why', text: t('severed') + ' · ' + t('missing') + ': ' + miss.map(function (m) { return elById(m).name; }).join(', ') }));
      contracts.appendChild(li);
    });
    stage.appendChild(h('section', { 'aria-label': t('arch') }, [h('h2', { class: 'sec', text: t('arch') }), arch, contracts]));

    var caps = h('div', { class: 'caps' });
    CAPS.forEach(function (c) {
      var lost = c.needs.some(function (n) { return !isOn(n); });
      caps.appendChild(h('span', { class: 'cap ' + (lost ? 'lost' : 'kept') }, [h('b', { 'aria-hidden': 'true', text: lost ? '✕' : '✓' }), h('span', { class: 't', text: pick(c.t) }), h('span', { class: 'sr', text: ' — ' + (lost ? t('lost') : t('kept')) })]));
    });
    stage.appendChild(h('section', { 'aria-label': t('caps') }, [h('h2', { class: 'sec', text: t('caps') }), caps]));

    // chain of thought
    var cot = h('section', { 'aria-label': t('cot') });
    cot.appendChild(h('h2', { class: 'sec', text: t('cot') }));
    cot.appendChild(h('p', { class: 'chainline', text: t('s1') + ' → ' + t('s2') + ' → ' + t('s3') + ' → ' + t('s4') }));
    var offs = offIds();
    var sevCount = CONTRACTS.filter(function (c) { return missingOf(c).length > 0; }).length;
    var firstSev = CONTRACTS.filter(function (c) { return missingOf(c).length > 0; })[0];
    var lostCount = CAPS.filter(function (c) { return c.needs.some(function (n) { return !isOn(n); }); }).length;
    if (!offs.length) {
      cot.appendChild(h('p', { class: 'summary fine', text: t('sumNone') }));
      cot.appendChild(h('p', { class: 'hint', text: t('hint') }));
      var legend = h('ol', { class: 'cot' });
      ['s1', 's2', 's3', 's4'].forEach(function (k, i) { legend.appendChild(h('li', { class: i === 3 ? 's4' : '' }, [h('div', { class: 'k' }, [h('span', { class: 'n', 'aria-hidden': 'true', text: String(i + 1) }), h('span', { class: 'ti', text: t(k).replace(/^[\u2460-\u2463]\s*/, '') })])])); });
      cot.appendChild(legend);
    } else {
      var summary = t('sumOff')(offs.length);
      if (sevCount) summary += ' · ' + t('sum')(sevCount, pick(firstSev.short), lostCount);
      cot.appendChild(h('p', { class: 'summary', role: 'status', text: summary }));
      var tabs = h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('cot') });
      offs.forEach(function (id) {
        var b = h('button', { type: 'button', class: 'tab', role: 'tab', id: 'tab-' + id, 'aria-selected': String(id === state.focus), tabindex: id === state.focus ? '0' : '-1', text: elById(id).name });
        b.addEventListener('click', function () { state.focus = id; render('tab-' + id); syncUrl(); });
        b.addEventListener('keydown', function (ev) {
          var i = offs.indexOf(id), j = i;
          if (ev.key === 'ArrowRight') j = (i + 1) % offs.length; else if (ev.key === 'ArrowLeft') j = (i - 1 + offs.length) % offs.length; else return;
          ev.preventDefault(); state.focus = offs[j]; render('tab-' + offs[j]); syncUrl();
        });
        tabs.appendChild(b);
      });
      cot.appendChild(tabs);
      var data = COT[state.focus] || COT[offs[0]];
      var ol = h('ol', { class: 'cot', role: 'tabpanel', 'aria-labelledby': 'tab-' + (state.focus || offs[0]) });
      data.steps.forEach(function (s, i) {
        ol.appendChild(h('li', { class: i === 3 ? 's4' : '' }, [h('div', { class: 'k' }, [h('span', { class: 'n', 'aria-hidden': 'true', text: String(i + 1) }), h('span', { class: 'ti', text: t('s' + (i + 1)).replace(/^[\u2460-\u2463]\s*/, '') })]), h('p', { class: 'bd', text: pick(s) })]));
      });
      cot.appendChild(ol);
      var ev = h('ul');
      data.code.forEach(function (c) { ev.appendChild(h('li', { text: c })); });
      cot.appendChild(h('div', { class: 'evid' }, [h('h3', { text: t('evidence') }), ev]));
    }
    stage.appendChild(cot);

    app.appendChild(h('div', { class: 'layout' }, [panel, stage]));
    el.live.textContent = t('announce') + ': ' + (offs.length ? offs.map(function (i) { return elById(i).name; }).join(', ') + ' — ' + t('off') : t('allOn'));
    refreshSegs();
    if (restoreId) { var f = document.getElementById(restoreId); if (f) f.focus(); }
    reportHeight();
  }

  window.addEventListener('message', function (ev) {
    if (ev.source !== window.parent) return;
    var d = ev.data;
    if (!d || typeof d !== 'object' || typeof d.type !== 'string' || d.type.indexOf(MSG) !== 0) return;
    if (d.type === MSG + 'theme' && THEMES.indexOf(d.theme) >= 0) applyTheme(d.theme, true);
    else if (d.type === MSG + 'lang' && LANGS.indexOf(d.lang) >= 0) applyLang(d.lang);
  });

  function boot() {
    var p = readParams();
    state.lang = p.lang; state.off = p.off; state.focus = p.focus; document.documentElement.lang = p.lang;
    var o = offIds(); if (!state.focus || o.indexOf(state.focus) < 0) state.focus = o[0] || null;
    if (p.theme) { state.theme = p.theme; state.explicit = true; document.documentElement.setAttribute('data-theme', p.theme); }
    el.app = document.getElementById('app');
    el.live = h('div', { class: 'sr', 'aria-live': 'polite' });
    document.body.appendChild(el.live);
    render();
    syncUrl();
    if (window.ResizeObserver) new ResizeObserver(reportHeight).observe(document.documentElement);
    window.addEventListener('resize', reportHeight);
    post({ type: MSG + 'ready', id: ID });
    reportHeight();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();

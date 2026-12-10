/* HAT fidelity switcher — L1 / L2 / Realizable L3 / L3-Oracle / External Golden Control.
 * Self-contained, no network. URL: ?state=l1|l2|l3|oracle|golden&lang=ko|en&theme=light|dark
 * Host: postMessage {type:'hat-guide:theme'|'hat-guide:lang', ...}; out: 'hat-guide:ready' and 'hat-guide:height'.
 * Content follows the canonical fidelity-level feature matrix: a level fixes the engines, the allowed claims and the
 * required / forbidden artifacts together, and anything above the level fails closed. */
(function () {
  'use strict';

  var ID = 'fidelity-switcher', MSG = 'hat-guide:';
  var LANGS = ['ko', 'en'], THEMES = ['light', 'dark'];
  var EMBEDDED = (function () { try { return window.parent !== window; } catch (e) { return true; } })();

  function B(ko, en) { return { ko: ko, en: en }; }

  var UI = {
    ko: {
      title: 'HAT fidelity 스위처', levels: 'HAT fidelity level', evidence: '독립 증거', level: '단계', lang: '언어', theme: '테마',
      light: '라이트', dark: '다크', cost: '누적 유효 비용', modules: '활성 모듈', req: '필수 산출물', forb: '금지 산출물',
      covers: '덮는 물리 현상', claims: '금지 주장', gates: '검증 게이트', gate: '게이트', status: '상태', closes: '닫는 결함',
      on: '활성', lim: '제한', off: '비활성', inherited: '이월 보존', none: '해당 없음', required: '필수', notApplied: '적용 안 함',
      failClosed: '필수 게이트에 실제 생산자 증거가 없으면 빈 PASS가 아니라 fail-closed(unsupported/blocked)다.',
      ladder: '상위 level의 엔진·산출물·claim을 낮은 profile에서 조용히 켜면 실패해야 한다.',
      announce: '선택한 단계'
    },
    en: {
      title: 'HAT fidelity switcher', levels: 'HAT fidelity levels', evidence: 'Independent evidence', level: 'Level', lang: 'Language', theme: 'Theme',
      light: 'Light', dark: 'Dark', cost: 'Cumulative effective cost', modules: 'Active modules', req: 'Required artifacts', forb: 'Forbidden artifacts',
      covers: 'Physical phenomena covered', claims: 'Forbidden claims', gates: 'Verification gates', gate: 'Gate', status: 'Status', closes: 'Defect it closes',
      on: 'Active', lim: 'Limited', off: 'Off', inherited: 'carried forward', none: 'not applicable', required: 'Required', notApplied: 'Not applied',
      failClosed: 'A required gate with no real producer evidence is fail-closed (unsupported or blocked), never an empty pass.',
      ladder: 'Enabling a higher level engine, artifact or claim silently in a lower profile must fail.',
      announce: 'Selected level'
    }
  };

  var MODULES = [
    { id: 'hattorch', name: 'hattorch' },
    { id: 'schema', name: 'hat-schema · .hw twin' },
    { id: 'seq', name: 'hat-sequence' },
    { id: 'rpstate', name: 'HAT RP · state' },
    { id: 'rpledger', name: 'HAT RP · execution ledger' },
    { id: 'hatir', name: 'hatir' },
    { id: 'replay', name: 'HAT Replay' }
  ];

  var GATES = [
    { id: 'capture/FX completeness · dependency closure · guard/provenance', at: [1, 1, 1], closes: B('논리 관측 누락 · 실 device 오염', 'missed logical observations · real-device contamination') },
    { id: 'profile engine/artifact allow · require · forbid', at: [1, 1, 1], closes: B('높은 level 기능이 낮은 profile을 오염', 'a higher level feature contaminating a lower profile') },
    { id: 'kernelization_closure', at: [0, 1, 1], closes: B('logical op ↔ kernel instance 누락·중복', 'missing or duplicated logical op ↔ kernel instance') },
    { id: 'launch_event_completeness', at: [0, 1, 1], closes: B('resolved kernel의 submit~end 이벤트 결손', 'missing submit-to-end events of a resolved kernel') },
    { id: 'launch_path_validity', at: [0, 1, 1], closes: B('host → queue → device dispatch 경로 단절', 'a broken host → queue → device dispatch path') },
    { id: 'memory_event_conservation', at: [0, 1, 1], closes: B('read·write·DMA 바이트와 tensor·recipe 불일치', 'read, write and DMA bytes disagreeing with the tensor or recipe') },
    { id: 'fabric_path_closure', at: [0, 1, 1], closes: B('host-device·collective 경로의 트윈 미해결', 'a host-device or collective path the twin never resolved') },
    { id: 'cost_level_substitution', at: [0, 1, 1], closes: B('E2·E3 covered·carry-forward 누락·중복', 'missing or duplicated E2 / E3 covered and carry-forward units') },
    { id: 'cost_schedule_consistency', at: [0, 1, 1], closes: B('단순합과 의존 임계 경로의 혼동', 'confusing a plain sum with the dependency critical path') },
    { id: 'tray_schema_closure', at: [0, 1, 1], closes: B('CPU·DRAM·fabric·queue·DMA·device 역할 결손', 'missing CPU, DRAM, fabric, queue, DMA or device roles') },
    { id: 'hatrp_replay_equivalence', at: [0, 0, 1], closes: B('event · 최종 상태 재생 불일치', 'event or final-state replay mismatch') },
    { id: 'golden_oracle_consistency', at: [1, 1, 1], closes: B('level별 독립 증인 불일치', 'a mismatch with the level-specific independent witness') }
  ];

  var LEVELS = [
    {
      id: 'l1', group: 'levels', tab: B('L1 Op Analytical', 'L1 Op Analytical'),
      lead: B('vLLM이 요청한 논리 연산과 텐서 extent, 의존성을 관측해 연산 단위 분석 기준선(E1)을 만든다.',
              'It observes the logical ops, tensor extents and dependencies that vLLM requested and builds an op-level analytical baseline (E1).'),
      status: ['ok', B('Part 5 검증 범위 안에서 구현됨', 'Implemented and validated within the Part 5 scope')],
      mods: {
        hattorch: ['on', B('PrivateUse1 · 디스패치 캡처 · L1 roofline', 'PrivateUse1 · dispatch capture · L1 roofline')],
        schema: ['lim', B('최대 연산·대역폭·용량만 소비', 'only peak compute, bandwidth and capacity')],
        seq: ['lim', B('논리 KV 호출만', 'logical KV invocation only')],
        rpstate: ['lim', B('거친 논리 상태 · 스냅샷', 'coarse logical state and snapshot')],
        rpledger: ['off', B('금지 — 실행 이벤트 없음', 'forbidden — no execution events')],
        hatir: ['off', B('금지', 'forbidden')],
        replay: ['off', B('금지', 'forbidden')]
      },
      cost: { e1: 'on', e2: 'off', e3: 'off' },
      required: [
        B('모든 level 공통: 원본 로그와 요청·응답, call-ledger.jsonl, 연산 DAG, FX·dispatch-only 그래프, native guard와 provenance', 'Common to every level: raw log and request/response, call-ledger.jsonl, op DAGs, FX and dispatch-only graphs, native guard and provenance'),
        B('l1-cost.json — 연산별 roofline 기준선', 'l1-cost.json — the per-op roofline baseline'),
        B('거친 HAT RP 상태 요약', 'a coarse HAT RP state summary'),
        B('gate/l1-verdict.json', 'gate/l1-verdict.json')
      ],
      forbidden: [
        B('Programming Model · Architecture Recipe', 'Programming Model and Architecture Recipe'),
        B('kernelization 산출물', 'kernelization artifacts'),
        B('HATIR 비용', 'HATIR cost'),
        B('HAT RP 실행 이벤트(hatrp-events.jsonl)', 'HAT RP execution events (hatrp-events.jsonl)'),
        B('Replay · E2 · E3', 'Replay, E2 and E3')
      ],
      covers: [
        B('ATen FLOPs와 명목 텐서 바이트', 'ATen FLOPs and nominal tensor bytes'),
        B('연산별 단순 roofline: max(flops / peak_flops, bytes / peak_bw)', 'a simple per-op roofline: max(flops / peak_flops, bytes / peak_bw)'),
        B('논리 텐서 read·write extent와 의존 엣지', 'logical tensor read/write extents and dependency edges'),
        B('거친 논리 상태: 할당과 논리 KV', 'coarse logical state: allocation and logical KV')
      ],
      claims: [
        B('커널 런치 · 큐 · 타일링 시간', 'kernel launch, queue and tiling time'),
        B('물리 HBM·DRAM 트래픽, DMA, 캐시 hit·miss — 게이트가 fail-closed로 거부한다', 'physical HBM/DRAM traffic, DMA, cache hit or miss — the gate rejects them fail-closed'),
        B('HATIR 비용과 모델링된 하드웨어 실행 이벤트', 'HATIR cost and modeled hardware execution events'),
        B('E2 · E3', 'E2 and E3')
      ],
      gates: 0
    },
    {
      id: 'l2', group: 'levels', tab: B('L2 Kernel/Recipe Analytical', 'L2 Kernel/Recipe Analytical'),
      lead: B('L1 그래프를 Programming Model과 Architecture Recipe로 resolved kernel과 이벤트까지 내려 analytical effective cost(E2)를 만든다.',
              'It lowers the L1 graph through the Programming Model and Architecture Recipe into resolved kernels and events and builds an analytical effective cost (E2).'),
      status: ['ok', B('검증된 모델·하드웨어·워크로드 범위 안에서 구현됨 (Part 5)', 'Implemented and validated within the models, hardware and workloads of Part 5')],
      mods: {
        hattorch: ['on', B('봉인된 L1 캡처를 입력으로 넘긴다', 'hands over the sealed L1 capture')],
        schema: ['on', B('전체 메모리·연산·자원 레벨 그래프가 필수', 'the full memory, compute and resource level graph is required')],
        seq: ['on', B('기대치 기준 KV 레시피', 'expected-case KV recipe')],
        rpstate: ['on', B('관측 자원 상태(RPResourceState)', 'observed resources (RPResourceState)')],
        rpledger: ['on', B('출처를 가진 실행 이벤트 원장', 'provenance-bearing execution event ledger')],
        hatir: ['on', B('Kernelization · 동적 타일링 · 6×18 SoC 귀속', 'Kernelization · dynamic tiling · 6×18 SoC attribution')],
        replay: ['off', B('금지 — 시간축 재생 없음', 'forbidden — no temporal replay')]
      },
      cost: { e1: 'carry', e2: 'on', e3: 'off' },
      required: [
        B('L1 산출물 전부', 'all L1 artifacts'),
        B('Programming Model · Architecture Recipe', 'Programming Model and Architecture Recipe'),
        B('kernelization.json · resolved kernel instance · launch·memory 이벤트 DAG', 'kernelization.json, resolved kernel instances, launch and memory event DAG'),
        B('hatrp-events.jsonl · hatir-cost.json', 'hatrp-events.jsonl and hatir-cost.json'),
        B('effective-cost-l2.json · gate/l2-verdict.json', 'effective-cost-l2.json and gate/l2-verdict.json')
      ],
      forbidden: [
        B('Replay 타임라인과 상태', 'replay timeline and state'),
        B('유효 L3(effective-cost-l3.json)', 'effective L3 (effective-cost-l3.json)')
      ],
      covers: [
        B('런치 오버헤드: host runtime · driver submit · queue wait · fabric command · device dispatch · sync', 'launch overhead: host runtime, driver submit, queue wait, fabric command, device dispatch, sync'),
        B('CUDA Graph 상각과 N:M 퓨전·분해 후보', 'CUDA Graph amortization and N:M fusion or decomposition candidates'),
        B('티어별 트래픽 · 타일링 · 재사용과 의존 DAG 임계 경로', 'per-tier traffic, tiling, reuse and the dependency critical path'),
        B('RPResourceState 기반 동적 타일 적합과 이종 메모리 접근 시간', 'dynamic tile fitting from RPResourceState and heterogeneous access times'),
        B('호스트 협상 링크를 통한 스필·복원 트래픽(분석)', 'spill and restore traffic over the negotiated host link (analytical)'),
        B('6 범주 × 18 SoC 컴포넌트 귀속', 'attribution over 6 categories × 18 SoC components')
      ],
      claims: [
        B('큐잉 · 경합 · 중재 같은 시간축 동역학 결과 — HAT Replay의 영역', 'temporal queueing, contention or arbitration results — HAT Replay territory'),
        B('실제 가속기를 돌린 것처럼 읽히는 주장', 'anything that reads as a real accelerator run'),
        B('유효 L3(E3)', 'effective L3 (E3)'),
        B('출처 없는 고정 launch 상수를 기본값으로 쓰는 것', 'fixed per-launch constants used as hidden defaults without provenance')
      ],
      gates: 1
    },
    {
      id: 'l3', group: 'levels', tab: B('Realizable L3', 'Realizable L3'),
      lead: B('L2 이벤트 DAG를 큐·경합·가변 자원 상태 위에서 시간축으로 재생한다. 선택한 Programming Model·Recipe·상태 접근 계약 안에서 구현 가능한 흐름만 허용한다.',
              'It replays the L2 event DAG over time on queues, contention and mutable resource state, and allows only the flows that are realizable inside the chosen Programming Model, Recipe and state-access contract.'),
      status: ['warn', B('로드맵 — 설계 계약이며 Replay 백엔드는 아직 실행할 수 없다 (Stage C 대기)', 'Roadmap — a design contract; the Replay backend is not executable yet (Stage C pending)')],
      mods: {
        hattorch: ['on', B('L2와 같은 입력', 'the same inputs as L2')],
        schema: ['on', B('.hw sim 블록: 지연 · 포트 · 이슈 폭 · PIM 연산율 · 오버랩', '.hw sim block: latency, ports, issue width, PIM op rate, overlap')],
        seq: ['on', B('프리픽스 · 거주 · 축출 요청 타임라인', 'prefix, residency and eviction request timeline')],
        rpstate: ['on', B('Macro DES: 요청 스케줄링과 주소 기반 상태기계', 'Macro DES: request scheduling and address-based state machine')],
        rpledger: ['on', B('재생 입력', 'replay input')],
        hatir: ['on', B('unfold: 명시적 의존 엣지', 'unfold: explicit dependency edges')],
        replay: ['on', B('Micro DES: 큐잉 · 경합 · 오버랩, 공유 시계', 'Micro DES: queueing, contention, overlap on a shared clock')]
      },
      cost: { e1: 'carry', e2: 'carry', e3: 'on' },
      required: [
        B('L2 산출물 전부', 'all L2 artifacts'),
        B('hatrp-replay.json · 재생 타임라인과 최종 상태', 'hatrp-replay.json, replay timeline and final state'),
        B('effective-cost-l3.json · gate/l3-verdict.json', 'effective-cost-l3.json and gate/l3-verdict.json')
      ],
      forbidden: [
        B('없음 — 단, 실제 가속기 실행은 모든 level에서 금지다', 'none — but real accelerator execution is forbidden at every level')
      ],
      covers: [
        B('큐잉 · 경합 · 오버랩', 'queueing, contention and overlap'),
        B('캐시 fill·evict 같은 시간축 상태 전이', 'temporal state transitions such as cache fill and evict'),
        B('rank readiness · barrier · sync', 'rank readiness, barrier and sync'),
        B('프리픽스·축출 요청 타임라인과 인과적 워크로드 피드백', 'prefix and eviction timelines and causal workload feedback'),
        B('HBM-PIM 같은 상태 보유 메모리 디바이스의 전이', 'transitions of stateful memory devices such as HBM-PIM')
      ],
      claims: [
        B('실제 가속기 실행 결과', 'real accelerator execution results'),
        B('전지적 상태 결과를 구현 가능한 결과로 제시하는 것', 'presenting state-omniscient results as realizable'),
        B('hatrp_replay_equivalence를 통과하지 못한 재생 결과', 'replay results that did not pass hatrp_replay_equivalence')
      ],
      gates: 2
    },
    {
      id: 'oracle', group: 'levels', tab: B('L3-Oracle', 'L3-Oracle'),
      lead: B('완전한 미래·자원 상태를 허용해 이론적 상한을 탐색하는 별도 프로파일이다. Realizable L3와 결과를 섞지 않는다.',
              'A separate profile that allows full future and resource state to explore the theoretical upper bound. Its results are never mixed with Realizable L3.'),
      status: ['warn', B('로드맵 — 별도 프로파일 (Replay 백엔드는 아직 실행할 수 없다)', 'Roadmap — a separate profile (the Replay backend is not executable yet)')],
      mods: {
        hattorch: ['on', B('L3와 같은 입력', 'the same inputs as L3')],
        schema: ['on', B('.hw sim 블록', '.hw sim block')],
        seq: ['on', B('요청 타임라인', 'request timeline')],
        rpstate: ['on', B('전지적 상태 접근을 허용', 'omniscient state access allowed')],
        rpledger: ['on', B('재생 입력', 'replay input')],
        hatir: ['on', B('unfold: 명시적 의존 엣지', 'unfold: explicit dependency edges')],
        replay: ['on', B('Micro DES 공유 시계', 'Micro DES on the shared clock')]
      },
      cost: { e1: 'carry', e2: 'carry', e3: 'on', e3tag: B('L3-oracle', 'L3-oracle') },
      required: [
        B('Realizable L3와 같은 재생 산출물', 'the same replay artifacts as Realizable L3'),
        B('결과는 L3-oracle 라벨로 따로 기록', 'results recorded under a separate L3-oracle label')
      ],
      forbidden: [
        B('Oracle 결과와 Realizable 결과를 한 수치·한 표로 합친 산출물', 'any artifact that blends oracle and realizable results into one number or table')
      ],
      covers: [
        B('미래와 자원 상태를 모두 알 때의 이론적 최적(상한)', 'the theoretical optimum (an upper bound) when full future and resource state are known')
      ],
      claims: [
        B('"production replay"나 구현 가능한 성능으로 제시', 'presenting it as production replay or achievable performance'),
        B('"최적화된 L3"라고 부르기', 'calling it "optimized L3"'),
        B('Realizable L3 결과와 섞기', 'mixing it with Realizable L3 results')
      ],
      gates: 2
    },
    {
      id: 'golden', group: 'evidence', tab: B('External Golden Control', 'External Golden Control'),
      lead: B('같은 시나리오를 실제 가속기에서 실행해 HAT 결과와 비교하는 독립 증거다. HAT fidelity level이 아니다. L4도 아니고 real-mode L3도 아니다.',
              'Independent evidence: the same scenario run on a real accelerator and compared with the HAT result. It is not a HAT fidelity level — not an L4 and not a real-mode L3.'),
      status: ['info', B('독립 증거 — HAT level이 아님', 'Independent evidence — not a HAT level')],
      mods: {
        hattorch: ['off', B('HAT 엔진을 쓰지 않는다 — 실제 vLLM과 실제 디바이스', 'no HAT engine — real vLLM on a real device')],
        schema: ['off', B('사용하지 않음', 'not used')],
        seq: ['off', B('사용하지 않음', 'not used')],
        rpstate: ['off', B('사용하지 않음', 'not used')],
        rpledger: ['off', B('사용하지 않음', 'not used')],
        hatir: ['off', B('사용하지 않음', 'not used')],
        replay: ['off', B('사용하지 않음', 'not used')]
      },
      cost: { e1: 'off', e2: 'off', e3: 'off', note: B('E1·E2·E3와 비교될 뿐 그 일부가 아니다', 'it is compared with E1, E2 and E3 and is never part of them') },
      required: [
        B('같은 시나리오의 실기기 실행 기록과 프로파일', 'run logs and profiles of the same scenario on a real device'),
        B('비교 지점: L1 연산 단위 · L2 시간·트래픽 · L3 타임라인', 'comparison points: L1 op level, L2 timing and traffic, L3 timeline')
      ],
      forbidden: [
        B('HAT 시뮬레이션 산출물로 위장한 실측값', 'real measurements disguised as HAT simulation output')
      ],
      covers: [
        B('실제 디바이스의 시간 · 트래픽 · 타임라인 — 비교의 정답지', 'real device timing, traffic and timeline — the reference for comparison')
      ],
      claims: [
        B('HAT fidelity level로 세는 것 (L4)', 'counting it as a HAT fidelity level (an "L4")'),
        B('"real-mode L3"라고 부르는 것', 'calling it "real-mode L3"'),
        B('effective cost에 합산하는 것', 'summing it into an effective cost')
      ],
      gates: 3
    }
  ];
  var GATE_SETS = [
    function (g) { return g.at[0] === 1; },
    function (g) { return g.at[1] === 1; },
    function (g) { return g.at[2] === 1; },
    function (g) { return g.id === 'golden_oracle_consistency'; }
  ];

  var COST = [
    { k: 'e1', f: B('E1 = L1', 'E1 = L1') },
    { k: 'e2', f: B('E2 = L2-covered + L1 carry-forward', 'E2 = L2-covered + L1 carry-forward') },
    { k: 'e3', f: B('E3 = L3-covered + effective-L2 carry-forward', 'E3 = L3-covered + effective-L2 carry-forward') }
  ];

  var state = { lang: 'ko', theme: null, explicit: false, id: 'l1' };
  var el = {};

  function t(k) { return (UI[state.lang] || UI.en)[k] || UI.en[k] || k; }
  function pick(p) { return p ? (p[state.lang] || p.en) : ''; }
  function setAttrs(n, a) { if (!a) return n; Object.keys(a).forEach(function (k) { var v = a[k]; if (v === null || v === undefined || v === false) return; if (k === 'text') n.textContent = v; else n.setAttribute(k, v === true ? '' : String(v)); }); return n; }
  function kids(n, c) { (c || []).forEach(function (x) { if (x) n.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); }); return n; }
  function h(tag, a, c) { return kids(setAttrs(document.createElement(tag), a), c); }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
  function levelById(id) { return LEVELS.filter(function (l) { return l.id === id; })[0]; }

  // ── params / theme / language ────────────────────────────────────────
  function readParams() {
    var p = new URLSearchParams(location.search), lang = p.get('lang'), th = p.get('theme'), st = p.get('state');
    if (LANGS.indexOf(lang) < 0) lang = /^ko/i.test(navigator.language || '') ? 'ko' : (/^en/i.test(navigator.language || '') ? 'en' : 'ko');
    return { lang: lang, theme: THEMES.indexOf(th) >= 0 ? th : null, state: levelById(st) ? st : 'l1' };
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
  function syncUrl() {
    var p = new URLSearchParams();
    p.set('state', state.id); p.set('lang', state.lang);
    if (state.explicit && state.theme) p.set('theme', state.theme);
    try { history.replaceState(null, '', location.pathname + '?' + p.toString()); } catch (e) { /* sandboxed */ }
  }
  function post(msg) { try { window.parent.postMessage(msg, location.protocol === 'file:' || location.origin === 'null' ? '*' : location.origin); } catch (e) { /* no parent */ } }
  function reportHeight() { if (EMBEDDED) post({ type: MSG + 'height', id: ID, height: Math.ceil(document.documentElement.getBoundingClientRect().height) }); }

  // ── render ───────────────────────────────────────────────────────────
  function segBtn(group, values, label) {
    var box = h('div', { class: 'seg', role: 'group', 'aria-label': label });
    values.forEach(function (v) { box.appendChild(h('button', { type: 'button', 'data-v': v.v, text: v.label })); });
    return box;
  }
  function refreshSegs() {
    Array.prototype.forEach.call(el.langSeg.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === state.lang)); });
    var rt = resolvedTheme();
    Array.prototype.forEach.call(el.themeSeg.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === rt)); });
  }

  function render() {
    var app = el.app; clear(app);
    document.title = t('title');
    var langSeg = h('div', { class: 'seg', role: 'group', 'aria-label': t('lang') });
    LANGS.forEach(function (l) { var b = h('button', { type: 'button', 'data-v': l, text: l.toUpperCase() }); b.addEventListener('click', function () { applyLang(l); }); langSeg.appendChild(b); });
    var themeSeg = h('div', { class: 'seg', role: 'group', 'aria-label': t('theme') });
    THEMES.forEach(function (th) { var b = h('button', { type: 'button', 'data-v': th, text: t(th) }); b.addEventListener('click', function () { applyTheme(th, true); }); themeSeg.appendChild(b); });
    el.langSeg = langSeg; el.themeSeg = themeSeg;
    app.appendChild(h('div', { class: 'head' }, [h('h1', { text: t('title') }), langSeg, themeSeg]));

    // level picker: grouped tabs when there is room, a select otherwise (a container query shows one of them)
    var picker = h('div', { class: 'picker' });
    var tabs = h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('level') });
    [['levels', t('levels')], ['evidence', t('evidence')]].forEach(function (g) {
      var row = h('div', { class: 'row' });
      LEVELS.filter(function (l) { return l.group === g[0]; }).forEach(function (l) {
        var b = h('button', { type: 'button', class: 'tab', role: 'tab', id: 'tab-' + l.id, 'aria-selected': String(l.id === state.id), tabindex: l.id === state.id ? '0' : '-1', 'data-id': l.id, text: pick(l.tab) });
        b.addEventListener('click', function () { choose(l.id); });
        b.addEventListener('keydown', onTabKey);
        row.appendChild(b);
      });
      tabs.appendChild(h('div', { class: 'group' }, [h('h2', { text: g[1] }), row]));
    });
    var sel = h('select', { 'aria-label': t('level') });
    [['levels', t('levels')], ['evidence', t('evidence')]].forEach(function (g) {
      var og = h('optgroup', { label: g[1] });
      LEVELS.filter(function (l) { return l.group === g[0]; }).forEach(function (l) { og.appendChild(h('option', { value: l.id, text: pick(l.tab), selected: l.id === state.id })); });
      sel.appendChild(og);
    });
    sel.addEventListener('change', function () { choose(sel.value); });
    picker.appendChild(tabs); picker.appendChild(h('div', { class: 'selwrap' }, [sel]));
    app.appendChild(picker);

    var L = levelById(state.id);
    var panel = h('div', { role: 'tabpanel', 'aria-labelledby': 'tab-' + L.id });
    var hero = h('section', { class: 'hero' }, [h('h2', { text: pick(L.tab) }), h('p', { text: pick(L.lead) }), h('span', { class: 'chip ' + L.status[0], text: pick(L.status[1]) })]);
    panel.appendChild(hero);
    if (L.status[0] === 'warn') panel.appendChild(h('p', { class: 'note', role: 'note', text: pick(B('이 단계는 설계 계약입니다. 아직 강제하지 못하는 보장은 약속하지 않으며, 결과를 근거로 인용할 수 없습니다.', 'This level is a design contract. Guarantees that are not enforced yet are not promised, and its results cannot be cited as evidence.')) }));

    // cumulative cost
    var chain = h('section', { class: 'chain', 'aria-label': t('cost') });
    COST.forEach(function (c) {
      var st = L.cost[c.k], cls = 'eform ' + st;
      var tag = st === 'carry' ? h('span', { class: 'tag', text: t('inherited') }) : (st === 'off' ? h('span', { class: 'tag', text: t('none') }) : (L.cost.e3tag && c.k === 'e3' ? h('span', { class: 'tag', text: pick(L.cost.e3tag) }) : null));
      chain.appendChild(h('div', { class: cls }, [h('div', { class: 'k' }, [c.k.toUpperCase(), tag]), h('div', { class: 'f', text: pick(c.f) })]));
    });
    if (L.cost.note) chain.appendChild(h('p', { class: 'note span2', text: pick(L.cost.note) }));
    panel.appendChild(chain);

    var grid = h('div', { class: 'grid' });
    // modules
    var mods = h('div', { class: 'mods' });
    MODULES.forEach(function (m) {
      var s = L.mods[m.id], cls = 'mod ' + s[0];
      mods.appendChild(h('div', { class: cls }, [h('span', { class: 'nm', text: m.name }), h('span', { class: 'st', text: (s[0] === 'on' ? '● ' : (s[0] === 'lim' ? '◐ ' : '○ ')) + t(s[0]) }), h('span', { class: 'ds', text: pick(s[1]) })]));
    });
    grid.appendChild(h('section', { class: 'card span2' }, [h('h3', { text: t('modules') }), mods]));

    function list(items, mark) {
      var ul = h('ul', { class: 'list' });
      items.forEach(function (i) { ul.appendChild(h('li', null, [h('span', { class: 'mk', 'aria-hidden': 'true', text: mark }), h('span', { text: pick(i) })])); });
      return ul;
    }
    grid.appendChild(h('section', { class: 'card ok' }, [h('h3', { text: t('req') }), list(L.required, '✓')]));
    grid.appendChild(h('section', { class: 'card bad' }, [h('h3', { text: t('forb') }), list(L.forbidden, '✕')]));
    grid.appendChild(h('section', { class: 'card ok' }, [h('h3', { text: t('covers') }), list(L.covers, '✓')]));
    grid.appendChild(h('section', { class: 'card bad' }, [h('h3', { text: t('claims') }), list(L.claims, '✕')]));

    // gates
    var applies = GATE_SETS[L.gates];
    var tbody = h('tbody');
    GATES.forEach(function (g) {
      var req = applies(g);
      tbody.appendChild(h('tr', { class: req ? 'req' : 'na' }, [
        h('td', { class: 'n1' }, [h('code', { text: g.id })]),
        h('td', { class: 's', text: (req ? '✓ ' : '— ') + (req ? t('required') : t('notApplied')) }),
        h('td', { text: pick(g.closes) })
      ]));
    });
    var table = h('table', { class: 'gates' }, [h('thead', null, [h('tr', null, [h('th', { scope: 'col', text: t('gate') }), h('th', { scope: 'col', text: t('status') }), h('th', { scope: 'col', text: t('closes') })])]), tbody]);
    grid.appendChild(h('section', { class: 'card span2' }, [h('h3', { text: t('gates') }), h('div', { class: 'tblwrap', role: 'region', tabindex: '0', 'aria-label': t('gates') }, [table]), h('p', { class: 'note', text: t('failClosed') + ' ' + t('ladder') })]));
    panel.appendChild(grid);
    app.appendChild(panel);

    el.live.textContent = t('announce') + ': ' + pick(L.tab);
    refreshSegs();
    reportHeight();
  }

  function choose(id) {
    if (!levelById(id) || id === state.id) return;
    state.id = id; render(); syncUrl();
    var b = document.getElementById('tab-' + id); if (b && el.focusTab) b.focus();
  }
  function onTabKey(ev) {
    var order = LEVELS.map(function (l) { return l.id; }), i = order.indexOf(state.id), j = i;
    if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') j = (i + 1) % order.length;
    else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') j = (i - 1 + order.length) % order.length;
    else if (ev.key === 'Home') j = 0; else if (ev.key === 'End') j = order.length - 1; else return;
    ev.preventDefault(); el.focusTab = true; choose(order[j]); el.focusTab = false;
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
    state.lang = p.lang; state.id = p.state; document.documentElement.lang = p.lang;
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

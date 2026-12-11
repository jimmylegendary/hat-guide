# HAT Guide 2트랙 포털 엔진 — 저작·빌드·검증 계약

이 디렉터리는 HAT Guide의 2트랙(Track A `Architecture Book` 20챕터, Track B `Module & Data Reference` 9페이지) + 홈 = 에디션당 30슬러그, 한·영 60문서 포털을 만드는 엔진이다. 모든 정량 수치는 정준 원장 번들(`data/canonical-v5-bundle.json`)의 JSON Pointer에 묶인 `VD` 매크로로만 표시하고, 모든 코드 근거는 8개 HAT 저장소의 고정 40-hex 커밋에서 실존을 검증한 심볼 계약으로만 건다.

## 파일

| 파일 | 역할 |
|---|---|
| `portal_manifest.py` | 30슬러그·트랙/Part·7샤드·Z0~Z3·고정 커밋(코드 8곳, 데이터 대조 1곳)·심볼 계약(75 ref, 306 심볼)·`VD` 매크로 107개·분량 한도·공개 금지 패턴 |
| `portal_blocks.py` | 샤드 블록 렌더러(빌더와 검증기가 같은 코드를 쓴다) |
| `build_portal.py` | 60문서·검색 색인·자산·`examples/kernel_costs.py`·`.nojekyll`·`guide-spec.json` 생성(`favicon.ico`는 커밋된 정적 파일이고 모든 문서가 상대 경로로 링크한다) |
| `extract_canonical_data.py` | 고정 커밋 원장에서 정준 번들과 `docs/assets/v5/explorer-data.js` 추출(Power-Pareto 구간은 SHA-256 고정 스윕을 다시 계산해 논문 원장과 대조) |
| `past_version_gate.py` | 과거 버전·구 명칭·수리 변천사 차단 게이트(`--self-test` 36건) |
| `validate_shard.py` | 샤드 검증기(veridraft 본문 파서 기준 분량·구조·반복률, 심볼 실존, 한영 동치; `--self-test` 30건) |
| `fixtures_synthetic.py` | 결정론적 합성 7샤드·픽스처 자산(리허설·자체 시험용) |
| `rehearsal.py` | 임시 Git 저장소 봉인 리허설 조립 |
| `svg_generators/` | SVG 흐름도 13종 생성기(01~06 코어 구조·흐름, 07~13 생태계·인터페이스와 공용 배치 `hub.py`, `build.py`가 이 저장소의 `docs/assets/diagrams/`에 쓴다, 기하 문제 하나라도 있으면 중단) |
| `portal_common.py` | 읽기 전용 Git blob 읽기·provenance 헬퍼 |

포털 자산은 `docs/assets/v5/docs-v5.css`, `docs/assets/v5/docs-v5.js`, `docs/assets/v5/explorer-data.js`이고, 빌드가 사이트의 `assets/v5/`로 복사한다.

## 명령

모든 Python 실행은 `env PYTHONDONTWRITEBYTECODE=1 python3 -B`로 한다. 각 스크립트는 형제 저장소 `veridraft`를 스스로 찾는다(`VERIDRAFT_ROOT`로 바꿀 수 있다). 저장소 위치는 `--repos-root` 또는 `HAT_REPOS_ROOT`로 준다(기본: 이 저장소의 상위 디렉터리).

```bash
# 정준 번들 추출(결정성 확인은 --check)
python3 -B scripts/docs_portal_v5/extract_canonical_data.py
python3 -B scripts/docs_portal_v5/extract_canonical_data.py --check

# 샤드 검증: 한 개 / 전체 / 자체 시험
python3 -B scripts/docs_portal_v5/validate_shard.py --shard g2_s1 data/shards/g2_s1.json
python3 -B scripts/docs_portal_v5/validate_shard.py --all data/shards
python3 -B scripts/docs_portal_v5/validate_shard.py --self-test

# 빌드(기본 출력 경로가 없다 — 세 경로를 모두 명시한다). 저장소 표준 배치:
python3 -B scripts/docs_portal_v5/build_portal.py --shards-dir data/shards --out-dir docs --spec-out guide-spec.json \
    --repo-map-mode relative

# 게이트
python3 -B scripts/docs_portal_v5/past_version_gate.py --self-test data/canonical-v5-bundle.json docs/assets/v5/explorer-data.js
python3 -B scripts/docs_portal_v5/past_version_gate.py --self-test --repo .    # 이 저장소 전체(추적·미추적 파일 경로와 본문)
PYTHONPATH=VERIDRAFT python3 -B -m veridraft compile-guide SPEC --data-dir /tmp/...   # 반드시 --data-dir 지정
PYTHONPATH=VERIDRAFT python3 -B scripts/publication_check.py REPO_ROOT                 # 루트는 위치 인자다
```

`--repo-map-mode relative`는 `../hat-system`식 상대 경로(형제 저장소 배치), `absolute`는 `--repos-root` 아래 절대 경로를 `guide-spec.json`의 `code_refs[].repo`에 쓴다. 리허설은 `/tmp` 아래 저장소 별칭 디렉터리를 절대 경로로 써서 spec에 호스트 홈 경로가 들어가지 않게 한다.

## 샤드 형식 (`hat-guide-shard@1`)

샤드 파일은 `g2_s1.json`(index + book/01..05), `g2_s2.json`(06..13), `g2_s3.json`(14..17), `g2_s4.json`(18..20), `g3_s1.json`(r1..r3), `g3_s2.json`(r4..r6), `g3_s3.json`(r7..r9)이다. 페이지 순서는 매니페스트 순서와 같아야 한다.

```json
{"schema": "hat-guide-shard@1", "shard": "g2_s1",
 "pages": [{"slug": "book/01-motivation-and-four-way-dilemma",
            "title": {"ko": "…", "en": "…"}, "lead": {"ko": "…", "en": "…"},
            "sections": [{"id": "why-hat", "title": {"ko": "…", "en": "…"},
                          "blocks": [{"type": "p", "ko": "…", "en": "…"}],
                          "subsections": [{"id": "limit-one", "title": {…}, "blocks": […]}]}]}]}
```

- 절 `id`는 H2, 하위 절 `id`는 H3 앵커다. 형식은 `[a-z][a-z0-9-]{1,63}`, 페이지 안에서 유일, 예약어(`article`, `sidebar`, `pinned-symbols`, `zoom-in`, …)와 예약 접두사(`tab-`, `panel-`, `ref-`, `svg`, `fig-`, `cot-`, `widget-`, `explorer-`)는 쓸 수 없다. 한·영 미러는 같은 앵커를 쓰므로 언어 전환이 위치를 유지한다.
- 인라인 표기: `` `code` ``, `**굵게**`, `[[VDMakespanMapeAll]]`(지표 — span 안에는 포맷값만, `%` 같은 접미어는 밖에 붙는다), `{{ref:rp.resource-state}}` 또는 `{{ref:ID|표시명}}`(코드 근거 — 해당 Track B 페이지의 고정 심볼 행으로 연결), `{{page:book/12-l2-kernel-dynamic-rp-flow#anchor|표시명}}`(문서 간 링크), `\(E_{2} = …\)`(인라인 수식).

| 블록 `type` | 필드 |
|---|---|
| `p` | `ko`, `en` |
| `list` | `items[{ko,en}]`, `ordered` |
| `cot` | `title{ko,en}`, `steps`(정확히 4개: ① 1차 기술 결손 → ② 런타임·물리 연쇄 왜곡 → ③ 시스템·SoC 판별 불능 → ④ End-Experience 실질적 손해), `refs[]` |
| `math` | `formula`(TeX 부분집합: `_{}`, `^{}`, `\frac`, `\mathrm`, `\sum`, `\cdot`, `\le` …), `caption{ko,en}`, `derivation[{ko,en}]` |
| `code` | `tabs[{label, lang, code}]`(python, json, yaml, bash, cpp, typescript, text), `ref`, `caption` |
| `table` | `caption{ko,en}`, `headers{ko[],en[]}`, `rows[{ko[],en[]}]` |
| `callout` | `kind`(note, tip, important, warning, contract), `title`, `body` |
| `diagram` | `src`(`assets/diagrams/…svg` 또는 `assets/likec4/…svg`), `mode`(`inline` 또는 `object`), `alt`, `caption` |
| `widget` | `src`(`assets/widgets/…html` 또는 `assets/likec4/…html`), `title`, `height`(240~1600), `caption` |
| `metrics` | `items[{macro, label?}]` — KPI 카드 |
| `explorer` | `view`(a100, ncu, zigzag, trend-curves, stage-b, pcie, dse, power-pareto, experiments), `caption` |
| `zoom` | `target`(더 깊은 줌 레벨의 슬러그), `anchor`(기본 `article`), `label` |
| `image` | `src`(`assets/…`), `alt`, `caption` |

빌드가 자동으로 붙이는 것: 상단 Track A/B 탭, 30쪽 전수 접이식 사이드바(현재 트랙 펼침), H2/H3 전수 TOC, 단일 선형 Prev/Next, 한↔영 전환, Ctrl+K 검색, 다음 해상도 줌 카드, R1~R6의 `고정 커밋 심볼 계약` 절(H2 `pinned-symbols`).

## 도면·위젯 계약

- `inline` 도면은 빌드 때 SVG를 본문에 넣고 모든 `id`에 접두사를 붙인다. 그래서 같은 도면을 여러 번 넣어도 된다. 인라인 SVG는 자기 조각(`#id`) 말고는 링크를 가질 수 없고 스크립트를 가질 수 없다. 스타일은 `id` 선택자 대신 클래스와 CSS 변수(`--bg`, `--surface`, `--ink`, `--muted`, `--line`, `--accent` …)를 쓰면 포털의 라이트/다크 수동 전환을 그대로 따른다.
- `object` 도면은 로드 뒤 `documentElement`에 `data-theme="light|dark"`를 받는다(같은 출처).
- 위젯·LikeC4 iframe은 `?lang=ko|en&theme=light|dark`로 열리고 `loading="lazy"`다. 포털은 테마가 바뀔 때, iframe `load` 때, iframe이 `{type: "hat-guide:ready"}`를 보낼 때마다 `{type: "hat-guide:theme", theme}`, `{type: "hat-guide:lang", lang}`, 그리고 호환용 `{type: "hat:theme", theme, lang}`를 보낸다. 높이는 위젯이 `parent.postMessage({type: "hat-guide:height", height})`(또는 `hat:height`)로 알리면 포털이 240~6400px 안에서 `iframe.style.height`에 반영한다(위젯은 뷰포트 높이에 기대는 배치가 없어 되먹임이 없다). LikeC4 뷰어는 높이를 보내지 않으므로 샤드가 준 높이를 쓴다.

## 분량·구조 하한 (D15, L43 이상)

일반 26슬러그: KO 15,500자·2,800어절 이상, EN 22,000자·3,050단어 이상, H2 5개·H3 10개 이상. 면제 4슬러그(index, r7, r8, r9): KO 6,500자, EN 1,500단어 이상. 에디션 합계 KO 430,000자, EN 610,000자 이상. 면제 아닌 페이지의 문단 반복률 0.03 이하, 8-gram 반복률 0.05 이하. 측정은 veridraft `PortalDocument`의 `article_text`로 하며 검증기는 저작 본문만 잰다(빌드가 붙이는 생성 절은 빼므로 veridraft 측정보다 엄격하다).

## 최신 정준 전용 규칙

페이지·샤드·번들·탐색기 데이터 어디에도 과거 버전, 구 모듈명, 수리 변천사를 쓰지 않는다. `past_version_gate.py`가 동적으로 조립한 패턴으로 막고, veridraft `forbid_patterns`도 같은 계열을 봉인 컴파일에서 막는다. 허용 표기는 vLLM, V100, VR200, DeepSeek-V2/V4, Llama-3.1, Qwen3.6, HATRPEventV3와 지정 자산 파일명이다. HAT RP 저장소의 고정 소스 경로는 veridraft가 그대로 읽어야 하므로 `guide-spec.json`의 `code_refs[].path`에서만 예외로 세고(보고서 `exempted_locators`), 페이지에는 파일 basename과 심볼만 나온다. Stage B와 PCIe 수치는 관측 후 무보정 물리 평가 등급(`evaluation_mode`, `blind_locked_prediction: false`, `pre_registered_capture: true`, `scale_factor: 1.0`, `extrapolation_applied: false`, `post_hoc_calibration_factors_count: 0`)과 함께만 서술한다.

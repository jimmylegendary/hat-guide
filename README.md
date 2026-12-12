# HAT Guide

HAT(Hardware Abstraction Toolkit)의 기술 문서 포털이다. 수정하지 않은 vLLM 요청 하나가 PrivateUse1 장치, `.hw` 하드웨어 트윈, 자원 상태, 커널 비용 모델을 거쳐 시간 추정과 검증 근거가 되는 과정을 아키텍처 북과 모듈·데이터 레퍼런스 두 트랙으로 설명한다.

A bilingual documentation portal for the Hardware Abstraction Toolkit (HAT): an architecture book and a module and data reference that follow an unmodified vLLM request through the PrivateUse1 device, the `.hw` hardware twin, resource state and kernel cost models.

- 한국어: https://jimmylegendary.github.io/hat-guide/
- English: https://jimmylegendary.github.io/hat-guide/en/

## 구성

에디션마다 30쪽(홈 1 + Track A 20 + Track B 9)이고, 한국어와 영어 미러를 합쳐 60문서다. 문서마다 왼쪽 접이식 사이드바, 오른쪽 `이 페이지에서` 목차, 이전·다음 연결, 한↔영 전환(같은 앵커 유지), 라이트·다크 테마 전환, `Ctrl+K` 전문 검색이 붙는다. 읽기 해상도는 Z0(홈) → Z1(설계 철학) → Z2(모듈·Flow·실측) → Z3(레퍼런스)로 깊어지고, 각 문서 끝의 확대 카드가 다음 해상도로 이어 준다.

| 트랙 | 범위 | 문서 |
|---|---|---|
| 홈 | 포털 안내, 전체 구조 도면 | `index` |
| Track A · Architecture Book | Part 1 제작 동기와 설계 철학 | 01–02 |
| | Part 2 전체 구조와 무수정 결합 | 03–05 |
| | Part 3 모듈 역할과 핵심 메커니즘 | 06–09 |
| | Part 4 L1·L2·L3 실행 Flow | 10–13 |
| | Part 5 실험 결과와 실측 비교 | 14–17 |
| | Part 6 L3 로드맵과 DSE 청사진 | 18–20 |
| Track B · Module & Data Reference | 모듈 레퍼런스(hat-schema, hattorch, HAT RP, hatir, hat-sequence, hat-validation·HAT Plane) | R1–R6 |
| | 실측 원장 탐색기, Power-Pareto·DSE 탐색기, 아키텍처·Flow 도면 아틀라스 | R7–R9 |

도면은 LikeC4 모델에서 만든 인터랙티브 뷰어(드릴다운·동적 뷰 단계 재생), SVG 흐름도 13종(코어 구조·흐름 6종과 생태계·인터페이스 7종), 위젯 2종(5대 요소 반사실 체험기, 충실도 스위처)이다. R7·R8의 탐색기는 정준 데이터 번들을 그대로 읽어 표·필터·로그-로그 Power-Pareto 차트로 보여 준다.

## 생태계 구현 상태 (Phase 2 마감, 2026년 12월)

고정 커밋 이후의 구현이라 이 가이드의 심볼 검증·수치 원장·봉인 컴파일이 덮지 않는다. 경계별 상태 표는 3장 `생태계 확장과 열 가지 인터페이스 계약`에 있다.

- 구현: 신규 3제품 `hat-trace`·`hat-trace-sim`·`hat-scheduler-sim`(비공개 저장소, 루프백 상대 합동 pytest 469건 통과), `hat-schema`의 `oot_topology`·`inter_pool_link`·`hetero_pd_pools`, `hatir`의 `evaluate_instance_step`·`evaluate_kv_load_leg`·비대칭 MoE straggler(`max_r`), `hattorch`의 `HatKVConnector`(`SupportsHMA`)·C10 HTTP 사이드카, `hat-c6/v2-closed-loop`(SPAWN/JOIN)와 `ClusterRPState`·`ClusterPrefixAffinityIndex`, HAT Plane의 기존 `import-overlay` 경로에 더한 C9 가져오기와 `C9EvidenceSheet`.
- 실 서버 시험(자동 게이트가 아닌 수동 실행): 무수정 `vllm serve` 두 서버 P/D(EP-2·EP-4). EP-4에서 D의 `external_prefix_cache_hits_total`이 0에서 493으로 올랐다.
- 상한: 실 P/D는 4층 진단 프록시, 1P+1D 동종, 블록 ID 신호 전용이다(`modeled_loopback`, KV 텐서 바이트 미전송). 이종 2P+2D와 SLA 플래너는 루프백 에뮬레이터 시험까지다. `hat-trace` 번들은 명시 `synthetic` C5뿐이고 실 GPU `measured`는 0건이다. 장치별 이종 프로파일, `.hw` 연결성 판정이 vLLM의 실행 결정에 닿는 경로, 서빙 경로의 이종 풀 사용, 가상 배칭, 운영 Plane의 C9 결과는 아직 없다.

## 근거 규칙

- 본문의 정량 수치는 `data/canonical-v5-bundle.json`의 JSON Pointer에 묶인 `VD` 매크로 107개와, 작성 스크립트가 같은 번들과 고정 커밋에서 읽어 넣은 표 값으로만 나온다. 손으로 적은 숫자는 없다. 예외는 Phase 2 수용 기록에서 옮겨 적은 두 가지(합동 시험 통과 수, 접두 캐시 카운터 변화)로, 3장의 생태계 절과 위 생태계 구현 상태에만 있으며 성능 수치가 아니다.
- 코드 근거 75건(심볼 306개)은 HAT 저장소 8곳의 고정 40-hex 커밋에서 실존을 확인한 심볼 계약이다. Track B의 `고정 커밋 심볼 계약` 표가 그 목록이다.
- Stage B와 PCIe 수치는 관측 뒤 무보정 물리 평가 등급(`scale_factor: 1.0`, 외삽 없음, 사후 보정 계수 0개)으로만 서술한다. Power-Pareto 값은 정준 평가기의 해석적 예측이며 실리콘 측정값이 아니다. 그 구간은 같은 스윕을 투영한 논문 원장(`hat-paper` 고정 커밋, SHA-256 고정)과 다시 계산한 값이 모두 같을 때만 추출된다.

## 저장소 배치

| 경로 | 내용 |
|---|---|
| `docs/` | GitHub Pages로 게시되는 정적 사이트(빌드 산출물 60문서, 검색 색인, 자산, `favicon.ico`, `.nojekyll`) |
| `data/shards/` | 저작 원본 7샤드(`g2_s1.json`–`g2_s4.json` Track A·홈, `g3_s1.json`–`g3_s3.json` Track B) |
| `data/canonical-v5-bundle.json` | 고정 커밋 원장에서 추출한 정준 데이터 번들 |
| `c4/` | LikeC4 아키텍처 모델과 의존성 없는 뷰어 소스([c4/README.md](https://github.com/jimmylegendary/hat-guide/blob/main/c4/README.md)) |
| `scripts/docs_portal_v5/` | 포털 엔진: 매니페스트, 블록 렌더러, 빌더, 샤드 검증기, 최신 정준 게이트, SVG 도면 생성기([scripts/docs_portal_v5/README.md](https://github.com/jimmylegendary/hat-guide/blob/main/scripts/docs_portal_v5/README.md)) |
| `scripts/publication_check.py` | 공개 전 텍스트 채널 검사 |
| `guide-spec.json` | [Veridraft](https://github.com/jimmylegendary/veridraft) 봉인 컴파일 계약(빌드가 생성) |

## 빌드와 검증

고정된 HAT 저장소 8곳, Power-Pareto 대조용 논문 원장 저장소 `hat-paper`, Veridraft가 이 저장소의 형제 폴더로 있어야 한다. 모든 Python 실행은 바이트코드를 남기지 않게 `env PYTHONDONTWRITEBYTECODE=1 python3 -B`로 한다. `BUILD_DIR`는 저장소 밖의 쓰기 가능한 폴더다.

```sh
# 1. 정준 번들 결정성 확인과 샤드 검증
python3 -B scripts/docs_portal_v5/extract_canonical_data.py --check
python3 -B scripts/docs_portal_v5/validate_shard.py --self-test
python3 -B scripts/docs_portal_v5/validate_shard.py --all data/shards

# 2. 60문서·검색 색인·자산·guide-spec.json 빌드(같은 입력이면 바이트까지 같은 출력)
python3 -B scripts/docs_portal_v5/build_portal.py --shards-dir data/shards --out-dir docs \
    --spec-out guide-spec.json --repo-map-mode relative

# 3. 공개 게이트: 최신 정준 표기, 공개 금지 패턴
python3 -B scripts/docs_portal_v5/past_version_gate.py --self-test --repo .
PYTHONPATH=../veridraft python3 -B scripts/publication_check.py .

# 4. 커밋한 뒤 봉인 컴파일(작업 트리가 HEAD와 같아야 통과한다)
PYTHONPATH=../veridraft python3 -B -m veridraft compile-guide guide-spec.json --data-dir "$BUILD_DIR/sealed"
```

봉인 컴파일은 문서별 분량·구조, 한↔영 미러, 사이드바·목차·이전/다음 연결, 매크로 값, 고정 커밋 심볼, 공개 금지 패턴을 함께 검사하고 `guide_provenance.json`을 `BUILD_DIR`에 쓴다.

## 커널 예제

`docs/examples/kernel_costs.py`는 고정된 4×A100 시스템 트윈에서 MLA 하나와 MoE 하나를 평가한다. 고정 커밋의 hat-schema `examples` 폴더를 인자로 주고, 가이드 명세와 같은 HATIR 환경에서 실행한다. 출력 시간은 해석적 예시이며 측정값이 아니다.

```sh
python3 docs/examples/kernel_costs.py ../hat-schema/examples
```

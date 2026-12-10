# c4 — HAT 아키텍처 모델과 무벤더 C4 뷰어

LikeC4(`likec4@1.59.0`) DSL로 쓴 HAT 아키텍처 모델과, 그 모델에서 만드는 정적 인터랙티브 뷰어의 소스다.
기본 `likec4 build` 번들은 쓰지 않는다. 그 번들에는 공개 검사가 거부하는 nil UUID, CDN 호스트, data URL이 들어 있기 때문이다.

## 구성

| 파일 | 역할 |
|---|---|
| `specification.likec4` | 요소·관계 종류, 태그, 노드 크기 |
| `system.likec4` | 요소, 관계, 정적 뷰 `system_mirror` · `module_contracts` |
| `flows.likec4` | 동적 뷰 `zero_mod_boot` · `l1_flow` · `l2_flow` · `l3_flow` |
| `compile_viewer.py` | `likec4 export json` 결과를 뷰어 데이터로 바꾸고 게이트를 집행한다 |
| `viewer/` | 뷰어 소스(HTML·CSS·JS, 의존성 없음) |
| `build_likec4.sh` | 위 전체를 순서대로 실행한다 |

## 빌드

```bash
LIKEC4_BIN=<likec4 1.59.0 실행 파일> bash c4/build_likec4.sh
```

생성물은 `docs/assets/likec4/`의 4개 파일(`index.html`, `likec4-viewer.css`, `likec4-viewer.js`, `likec4-views.json`)이다.
빌드는 시작할 때 그 폴더를 비우고, 아래 중 하나라도 어기면 0이 아닌 코드로 끝나며 출력을 남기지 않는다.

1. `likec4 validate`가 문법·의미·레이아웃 드리프트를 통과한다.
2. 뷰가 정확히 여섯 개다(LikeC4가 자동으로 만드는 `index` 뷰는 제외한다).
3. 뷰어가 보여 주는 모든 요소·관계·뷰·스텝에 한국어 짝이 있다.
4. 모든 `navigateTo`가 여섯 뷰 중 하나를 가리킨다.
5. 생성물에 외부 URL, data URI, UUID, CDN 호스트, 절대 경로, 내부 주소, 폐기된 명칭·버전 표기가 없다.

## 이중 언어 규약

뷰어는 `likec4 export json`만 읽으므로 한국어도 모델 안에 둔다.

| 대상 | 영어 | 한국어 |
|---|---|---|
| 요소·관계 | `title` · `description` | `metadata { title_ko  description_ko }` |
| 뷰 | `title` · `description` | `description` 안의 `@ko.title …` · `@ko.desc …` 줄 |
| 동적 스텝 | 스텝 `title` · `description` | `notes` 안의 `@ko.title …` · `@ko.desc …` · 선택적 `@code …` 줄 |

코드 근거는 `metadata { code [...] }`에 `저장소 › 파일명 › 심볼` 형식으로 쓴다.
같은 두 요소 사이에 관계가 여럿이면 스텝이 모든 관계에 묶이므로 스텝별 문구는 관계 metadata가 아니라 `notes`에 둔다.

레이아웃은 `autoLayout <방향> <rankSep> <nodeSep>`로 조절한다. `mirrors` 관계는 화살표 머리가 있어야 두 열로 정렬된다.
`system_mirror`의 `include` 순서는 레이아웃에 영향을 주므로 바꾸면 사다리 방향이 뒤집힐 수 있다.

## 뷰어 계약

- URL: `?view=<id>&step=<n>&node=<id>&lang=ko|en&theme=light|dark`
- 호스트 → 뷰어 `postMessage`: `{type:'hat-guide:theme', theme}` · `{type:'hat-guide:lang', lang}` · `{type:'hat-guide:view', view, step}`
- 뷰어 → 호스트: `hat-guide:ready`(한 번), `hat-guide:state`(변경마다)
- 호스트 창이 보낸 메시지만 받고, 값은 허용 목록으로 검사한다.
- 좁은 화면에서는 읽을 수 있는 배율(0.5)로 시작한다. `맞춤` 버튼이 전체 보기다.

`docs/assets/widgets/`의 위젯 두 개도 같은 URL·`postMessage` 규약을 쓰고, 추가로 `hat-guide:height`로 본문 높이를 알린다.
`docs/assets/diagrams/`의 SVG 여섯 개는 인라인 삽입을 전제로 설계했다. 문서의 `lang` 속성과 `data-theme`를 따르고,
단독으로 열면 OS 색상 스킴을 따른다. 단독 열람에서 언어·테마를 고르려면 URL 조각을 쓴다(예: `…svg#hgd01-en-dark`).

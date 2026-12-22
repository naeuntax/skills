# content.json 스키마

`build.py`가 읽는 유일한 입력이다. 모르는 항목이 있거나 필수 항목이 빠지면 위치와 함께 오류를 낸다.

## 최상위

| 항목 | 필수 | 내용 |
|---|---|---|
| `org` | | 기관 프로필 이름(기본 `"naeun"`) 또는 `{name, logo, favicon, contactLabel, phone, email, lines}` 직접 지정. 직접 지정할 때 `logo`·`favicon` 경로는 content.json 기준 |
| `cover` | ✓ | 표지 |
| `sections` | ✓ | 구역 목록. 2개 이상이면 표지 아래에 목차가 생긴다 |
| `footer` | | 문의처 덮어쓰기와 관련 자료 링크 |
| `meta` | | `title`(브라우저 탭 제목, 기본 "표지 제목 \| 기관명"), `description`(기본: 도입문) |
| `docKind` | | 문서 종류 이름. 기본 `"안내문"`. 접근성 문구("안내문 목차")에 쓰인다 |
| `lang` | | 기본 `"ko"` |

## cover

| 항목 | 필수 | 내용 |
|---|---|---|
| `title` | ✓ | 줄 목록. 한 줄에 12자 이하, 1~2줄 |
| `scope` | | 제목 위 작은 초록 글씨. 1~2개 (예: `["개인사업자 안내", "홈택스 PC 기준"]`) |
| `intro` | | 도입문. 문장별 목록(PC에서 문장마다 줄이 바뀐다). 2문장 이하 |
| `disclaimer` | | 도입문 아래 작은 글씨의 면책 문구. 문장별 목록, 2문장 이하. 쓰는 때는 `mapping-rules.md`의 표지 규칙 |
| `cta` | | 큰 초록 버튼 `{label, href}`. 독자가 가장 먼저 가야 할 곳 하나만 |

## sections[]

| 항목 | 필수 | 내용 |
|---|---|---|
| `title` | ✓ | 구역 제목. 16자 이하. 번호(01, 02…)는 자동 |
| `blocks` | ✓ | 블록 목록 |
| `id` | | 영문 id. 문서 안 링크(`#id`)와 주소에 쓰인다. 기본 `s1`, `s2`… |
| `navTitle` | | 목차에만 쓸 짧은 제목 |
| `pageBreak` | | `true`면 인쇄할 때 이 구역을 새 쪽에서 시작 |

## 블록

블록은 `{"type": "...", ...}` 형태다. 문자열만 쓰면 문단(`p`)이 된다.

### 구역 바로 아래에서만 쓰는 블록

**`steps`** — 번호가 붙는 절차.
```json
{ "type": "steps", "items": [
  { "title": "단계 제목", "id": "선택", "blocks": [ "문단", { "type": "figure", ... } ] }
] }
```
단계 id는 자동으로 `step1`, `step2`…가 된다(둘째 steps 블록부터는 `step2-1`…). `[3단계](#step3)`처럼 가리킬 수 있다.

**`appendix`** — 테두리 상자 안의 항목 목록.
```json
{ "type": "appendix", "title": "등록 가능한 카드 종류", "icon": "clip", "rows": [
  { "status": "ok",   "term": "등록 가능",   "body": "…" },
  { "status": "cond", "term": "조건부 가능", "body": "…" },
  { "status": "no",   "term": "등록 불가",   "body": "…" }
] }
```
`status`는 생략 가능(아이콘 없는 항목). `icon`은 `clip`(기본) 또는 `info`. `term`은 7자 이하.

**`example`** — 테두리 상자. `blocks`에 문단·그림 등을 넣는다.

**`lead`** — `{ "type": "lead", "text": "…" }` 가운데 정렬 요약문.

**`paras`** — `{ "type": "paras", "items": ["…", "…"] }` 문단 묶음. 문자열을 연달아 쓰면 자동으로 만들어지므로 직접 쓸 일은 드물다.

### 구역, 단계(`steps`), 예시 상자(`example`) 어디서나 쓰는 블록

**`table`** — 항목과 설명.
```json
{ "type": "table", "rows": [ { "term": "항목명", "body": "문단" }, { "term": "항목명", "body": ["문단1", "문단2"] } ] }
```

**`note`** — `{ "type": "note", "text": "…" }` 회색 참고 상자.

**`list`** — `{ "type": "list", "items": ["…", "…"] }` 초록 점 목록.

**`path`** — `{ "type": "path", "items": ["메뉴1", "메뉴2", "메뉴3"] }` 메뉴 경로 칩. 표기 문법은 적용되지 않는다.

**`links`** — `{ "type": "links", "items": [ { "label": "홈택스 열기", "href": "https://…" } ] }` 테두리 버튼.

**`figure`** — 그림 1장.
```json
{ "type": "figure", "src": "images/a.png", "caption": "그림 제목", "alt": "보이는 내용 한 문장", "size": "auto" }
```
`size`: `auto`(기본, 세로가 더 길면 좁게) · `full` · `narrow`(최대 480px).

**`gallery`** — 그림 여러 장을 PC 2열, 휴대폰 1열로.
```json
{ "type": "gallery", "crop": true, "items": [ { "src": "…", "caption": "…", "alt": "…" } ] }
```
`crop`(기본 `true`)은 썸네일을 4:3으로 맞춘다. 크게 보기에서는 원본 비율로 보인다. 서류 사진처럼 잘리면 안 되는 그림은 `false`.

**`grid`** — 여러 열 표.
```json
{ "type": "grid", "caption": "선택: 표 아래 설명",
  "columns": ["구분", "기한", { "label": "금액", "align": "right" }],
  "rows": [ ["1차", "6월 30일", "12만 원"], ["2차", "9월 30일", "8만 원"] ] }
```
칸 안에서 링크와 `[[ ]]` 표기를 쓸 수 있다(굵게는 쓰지 않는다). 숫자 열은 `align: "right"`. 첫 열은 행 제목으로 굵게 나온다(`"rowHeader": false`로 끌 수 있다).

## footer

| 항목 | 내용 |
|---|---|
| `sources` | `[{label, href}]` 관련 자료·출처 링크. 라벨은 "기관 · 자료 이름" 형식 |
| `sourcesTitle` | 기본 "관련 자료" |
| `contact` | 기본 `true`. `false`면 기관의 상호·연락처·주소·사업자등록번호를 넣지 않는다. 아래 줄에 직접 적은 값과 `sources`는 그대로 나온다. 언제 `false`인지는 `mapping-rules.md`의 "하단 연락처" |
| `contactLabel`, `phone`, `email`, `lines` | 기관 프로필 값을 이 안내문에서만 덮어쓴다 |

# 세무법인나은 스킬 모음

[![validate](https://github.com/naeuntax/skills/actions/workflows/validate.yml/badge.svg)](https://github.com/naeuntax/skills/actions/workflows/validate.yml)

세무법인나은이 업무에 쓰는 AI 스킬을 모아 둔 저장소입니다. 스킬은 AI에게 "이 일은 이렇게 하라"고 알려 주는 설명서와 도구 묶음으로, 한 번 설치해 두면 누가 요청해도 같은 방식으로 결과물이 나옵니다.

> © 2026 세무법인나은. All rights reserved.
> 이 저장소는 공개되어 있지만 오픈소스가 아닙니다. 세무법인나은 임직원의 업무용 설치·사용 외의 복제, 수정, 재배포를 허락하지 않습니다. 자세한 내용은 [LICENSE](LICENSE)를 보세요.

## 들어 있는 스킬

| 스킬 | 하는 일 | 이렇게 요청하세요 |
|---|---|---|
| [`naeun-notice-design`](skills/naeun-notice-design/SKILL.md) | 공문·안내문 내용을 글, 워드·한글·PDF, 사진, 화면 캡처 어떤 형태로 받아도 나은 안내문 디자인의 HTML 한 파일로 만듭니다. | "이 공문을 안내문으로 만들어줘" |

## 어디서 쓸 수 있나요

| 도구 | 설치 방법 | 한 번 설치 후 |
|---|---|---|
| Claude 앱 (claude.ai, 데스크톱) | ZIP 업로드 | 요청하면 자동으로 쓰임 |
| Claude Code | 명령어 두 줄 | 요청하면 자동으로 쓰임, 업데이트도 명령어 |
| Codex | 명령어 두 줄 | 요청하면 자동으로 쓰임 |
| ChatGPT | 대화나 프로젝트에 ZIP 첨부 | 매번 "첨부한 스킬대로"라고 말해야 함 |

도구별 자세한 순서는 [docs/install.md](docs/install.md)에 있습니다. 여기에는 빠르게 시작하는 방법만 적습니다.

**Claude 앱**

1. [Releases](../../releases/latest)에서 `naeun-notice-design.zip`을 내려받습니다.
2. Claude 앱의 설정 → 기능(Capabilities) → 스킬(Skills)에서 ZIP을 올립니다.
3. 새 대화에서 공문이나 사진을 붙이고 "안내문으로 만들어줘"라고 요청합니다.

**Claude Code**

```
/plugin marketplace add naeuntax/skills
/plugin install naeun@naeun-skills
```

설치 후에는 평소처럼 요청하면 됩니다. 직접 부르려면 `/naeun:naeun-notice-design`.

**Codex**

```
codex plugin marketplace add naeuntax/skills
codex plugin add naeun@naeun-skills
```

Codex를 새로 시작한 뒤 평소처럼 요청합니다. 스킬이 잡히지 않으면 "naeun-notice-design 스킬로"라고 덧붙입니다.

**한 줄로 설치 (npx)**

Node.js가 있다면 도구를 가리지 않고 한 줄로 설치할 수 있습니다. Claude Code, Codex, Cursor 등 설치된 도구를 찾아 물어봅니다.

```
npx skills add naeuntax/skills
```

`skills`는 Vercel이 만든 외부 설치 도구로, 세무법인나은이 관리하지 않습니다.

**ChatGPT**

ChatGPT에는 스킬을 설치해 두는 자리가 없어서 ZIP을 첨부해 씁니다. 코드 실행(데이터 분석)이 되는 요금제와 모델이 필요하며, 이 방식은 아직 직접 시험해 보지 않았습니다.

1. [Releases](../../releases/latest)에서 `naeun-notice-design.zip`을 내려받습니다.
2. 대화에 ZIP과 공문·사진을 함께 첨부하고 이렇게 요청합니다.

   > 첨부한 ZIP을 풀어서 naeun-notice-design/SKILL.md를 읽고, 거기 적힌 순서와 규칙을 그대로 따라 이 공문을 안내문 HTML로 만들어줘. HTML은 직접 쓰지 말고 반드시 scripts/build.py를 실행해서 만들고, 만들어진 파일을 그대로 내려받게 해줘.

자주 쓴다면 프로젝트(또는 맞춤형 GPT)에 ZIP을 올려 두고 위 문장을 지침에 넣어 두면, 그 안에서는 공문만 붙여도 됩니다.

## 저장소 구성

```
skills/<스킬 이름>/     스킬 하나 = 폴더 하나 (SKILL.md가 설명서)
docs/install.md        도구별 설치·사용·업데이트 방법
tests/<스킬 이름>/      반복 테스트용 자료와 비교 도구
scripts/validate.py    모든 스킬의 형식 검사
scripts/check_sensitive.py  공개하면 안 되는 내용이 섞였는지 검사
scripts/package.py     업로드용 ZIP 만들기
.claude-plugin/        Claude Code 명령어 설치용 설정
AGENTS.md              사람과 AI가 함께 지키는 작업 규칙 (공개 저장소 주의사항)
SECURITY.md            스킬이 하는 일, 문제 신고 방법
CONTRIBUTING.md        스킬을 추가하거나 고치는 규칙
CHANGELOG.md           버전별 변경 기록
```

스킬을 추가하거나 고치려면 [AGENTS.md](AGENTS.md)와 [CONTRIBUTING.md](CONTRIBUTING.md)를 먼저 읽어 주세요.

## 안심하고 쓰실 수 있도록

- 스킬의 코드는 Python 표준 라이브러리만 쓰고, 인터넷에 접속하지 않으며, 사용 기록을 모으지 않습니다.
- 이 저장소에는 고객 정보나 내부 자료를 올리지 않습니다. 예시와 테스트 자료는 모두 지어낸 것입니다.
- 모든 변경은 올라올 때 민감 정보 검사와 형식 검사를 자동으로 거칩니다.

자세한 내용과 문제 신고 방법은 [SECURITY.md](SECURITY.md)에 있습니다.

## 문의

세무법인나은 · naeun@naeun.tax

# 설치와 사용

스킬은 도구마다 설치하는 곳이 다릅니다. 쓰는 도구의 항목만 보시면 됩니다.

- [Claude 앱](#claude-앱-claudeai-데스크톱-앱)
- [Claude Code](#claude-code)
- [Codex](#codex)
- [한 줄로 설치 (npx)](#한-줄로-설치-npx)
- [ChatGPT](#chatgpt)
- [공통: 잘 요청하는 법](#공통-잘-요청하는-법)

## Claude 앱 (claude.ai, 데스크톱 앱)

**설치**

1. [Releases](../../../releases/latest)에서 쓰려는 스킬의 ZIP을 내려받습니다(예: `naeun-notice-design.zip`). ZIP은 풀지 않습니다.
2. Claude 앱에서 설정 → 기능(Capabilities)으로 갑니다.
3. "코드 실행 및 파일 생성"이 켜져 있는지 확인합니다. 스킬은 Claude가 스크립트를 실행해서 결과물을 만들기 때문에 이 기능이 필요합니다.
4. 스킬(Skills) 항목에서 ZIP을 올립니다.

메뉴 이름은 앱 버전에 따라 조금 다를 수 있습니다. Team·Enterprise 요금제에서는 관리자가 조직 전체에 스킬을 배포할 수 있습니다.

**사용**

새 대화에 공문 파일이나 사진을 붙이고 평소 말투로 요청합니다. 스킬 이름을 말하지 않아도 됩니다.

> 이 공문을 고객 안내문으로 만들어줘.

결과는 HTML 파일 하나로 나옵니다. 그림이 모두 파일 안에 들어 있어 그 파일만 전달하면 됩니다.

**알아 둘 점**

- 대화 안의 미리보기 창에서는 글꼴이 다르게 보이거나 인쇄·크게 보기 버튼이 동작하지 않을 수 있습니다. 내려받은 파일을 브라우저에서 열면 정상입니다.
- 고칠 곳이 있으면 "3단계 제목을 ○○로 바꿔줘"처럼 말하면 다시 만들어 줍니다. HTML을 직접 고치지 않습니다.

**업데이트**

새 ZIP을 내려받아 같은 화면에서 기존 스킬을 지우고 다시 올립니다.

## Claude Code

**설치**

```
/plugin marketplace add naeuntax/skills
/plugin install naeun@naeun-skills
```

`naeun` 묶음 하나에 이 저장소의 모든 스킬이 들어 있습니다. 터미널에서는 `claude plugin marketplace add naeuntax/skills`, `claude plugin install naeun@naeun-skills`로 같은 일을 합니다.

**사용**

평소처럼 요청하면 자동으로 쓰입니다. 직접 부르려면 `/naeun:naeun-notice-design`.

> ~/Downloads/공문.pdf 를 안내문으로 만들어줘.

**업데이트**

```
/plugin marketplace update naeun-skills
/plugin update naeun@naeun-skills
```

새 스킬이 추가되어도 따로 설치할 필요 없이 업데이트만 하면 들어옵니다.

## Codex

**설치**

터미널에서 실행합니다.

```
codex plugin marketplace add naeuntax/skills
codex plugin add naeun@naeun-skills
```

**사용**

설치한 뒤 Codex를 새로 시작하고 평소처럼 요청하면 됩니다. 스킬이 잡히지 않으면 "naeun-notice-design 스킬로"라고 덧붙입니다.

**업데이트**

```
codex plugin marketplace upgrade
codex plugin add naeun@naeun-skills
```

**명령어가 없는 예전 버전이라면**

`codex plugin` 명령이 없으면 폴더를 직접 복사합니다.

```
git clone https://github.com/naeuntax/skills.git ~/dev/naeun-skills
mkdir -p ~/.codex/skills
cp -R ~/dev/naeun-skills/skills/naeun-notice-design ~/.codex/skills/
```

## 한 줄로 설치 (npx)

Node.js가 설치되어 있으면 도구를 가리지 않고 같은 명령으로 설치할 수 있습니다. Claude Code, Codex, Cursor 등 컴퓨터에 있는 도구를 찾아 어디에 설치할지 물어봅니다.

```
npx skills add naeuntax/skills
```

묻지 않고 바로 설치하려면 도구와 범위를 적어 줍니다.

```
npx skills add naeuntax/skills --skill naeun-notice-design -a codex -g -y
```

업데이트는 `npx skills update`, 삭제는 `npx skills remove naeun-notice-design`.

알아 둘 점

- `skills`는 Vercel이 만든 외부 설치 도구이며 세무법인나은이 관리하지 않습니다. 익명 사용 통계를 보내며, 끄려면 명령 앞에 `DISABLE_TELEMETRY=1`을 붙입니다.
- 이 방법은 스킬 폴더를 `~/.agents/skills/`에 두고 각 도구에 연결합니다. Claude Code를 주로 쓴다면 위의 `/plugin` 방식이 업데이트가 더 편합니다.
- Claude 앱(claude.ai)과 ChatGPT에는 이 방법이 통하지 않습니다. ZIP을 올려야 합니다.

## ChatGPT

ChatGPT에는 이 저장소의 스킬을 설치해 두는 자리가 없어서, 대화나 프로젝트에 ZIP을 첨부해 쓰는 방식입니다. 이 방식은 직접 시험해 보지 않았습니다. 코드 실행(데이터 분석) 기능이 있는 요금제와 모델에서 동작할 것으로 봅니다.

**매번 쓰는 방법**

1. [Releases](../../../releases/latest)에서 스킬 ZIP을 내려받습니다.
2. 대화에 ZIP과 공문·사진을 함께 첨부하고 이렇게 요청합니다.

   > 첨부한 ZIP을 풀어서 naeun-notice-design/SKILL.md를 읽고, 거기 적힌 순서와 규칙을 그대로 따라 이 공문을 안내문 HTML로 만들어줘. HTML은 직접 쓰지 말고 반드시 scripts/build.py를 실행해서 만들고, 만들어진 파일을 그대로 내려받게 해줘.

**반복해서 쓸 때**

프로젝트(또는 맞춤형 GPT)를 하나 만들어 ZIP을 파일로 올려 두고, 위 문장을 지침에 넣어 둡니다. 그러면 그 프로젝트 안에서는 공문만 붙여도 됩니다.

**알아 둘 점**

- "build.py를 실행해서 만들라"는 말을 빼면 ChatGPT가 HTML을 직접 써서 디자인이 달라질 수 있습니다.
- 스킬이 바뀌면 프로젝트에 올려 둔 ZIP도 새것으로 바꿔야 합니다.

## 공통: 잘 요청하는 법

- **자료는 있는 그대로 주세요.** 공문 파일, 카톡 메모, 사진 모두 됩니다. 정리해서 줄 필요가 없습니다.
- **사진과 캡처는 함께 첨부합니다.** 어느 단계의 그림인지 원문에 적혀 있으면 그 자리에 들어가고, 아니면 아래에 모아 들어갑니다.
- **개인정보가 찍힌 캡처는 가린 뒤 주세요.** 주민등록번호, 카드번호, 계좌번호, 다른 사람의 이름·연락처.
- **원문에 없는 내용은 들어가지 않습니다.** 날짜, 금액, 연락처가 빠져 있으면 결과에도 빠지고, 무엇이 빠졌는지 알려 줍니다.
- **결과를 받으면 날짜·금액·전화번호를 원문과 한 번 대조해 주세요.**

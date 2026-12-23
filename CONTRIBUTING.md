# 스킬을 추가하거나 고칠 때

## 스킬 하나의 모양

```
skills/<스킬 이름>/
├── SKILL.md        필수. 맨 위 머리말에 name과 description
├── scripts/        스킬이 실행하는 스크립트 (선택)
├── references/     필요할 때만 읽는 자세한 문서 (선택)
├── assets/         결과물에 들어가는 파일: 스타일, 로고, 템플릿 (선택)
└── examples/       완성본 예시 (선택)
```

- 폴더 이름과 `SKILL.md` 머리말의 `name`은 같아야 하고, 영문 소문자·숫자·하이픈만 씁니다. 나은 전용 스킬은 `naeun-`으로 시작합니다.
- `description`은 "무엇을 하는지"와 "언제 쓰는지"를 함께 적습니다. AI는 이 문장만 보고 스킬을 쓸지 정하므로, 사람들이 실제로 할 법한 요청 문구를 넣습니다. 1024자 이하.
- `SKILL.md`는 500줄 이하로 두고, 길어지면 `references/`로 옮깁니다.
- 스크립트는 Python 표준 라이브러리만으로 돌아가게 합니다(Python 3.9 이상). 어느 도구에서든 설치 없이 실행되어야 하기 때문입니다.
- 스킬 안에서 파일을 가리킬 때는 스킬 폴더 기준 상대 경로를 씁니다. 특정 도구에서만 통하는 변수나 절대 경로를 쓰지 않습니다.

## 여러 번 해도 같게 나오게

이 저장소의 스킬은 누가, 어느 AI로, 몇 번을 해도 같은 결과가 나오는 것을 목표로 합니다.

- 모양이 정해진 결과물(문서, 표, 페이지)은 AI가 직접 쓰게 하지 말고, 스크립트가 고정된 틀에 내용을 끼워 만들게 합니다.
- AI가 판단해야 하는 부분은 "취향"이 아니라 "규칙"으로 적습니다. 위에서부터 차례로 물어 처음 해당하는 것을 고르는 식이 좋습니다.
- 같은 자료를 서로 다른 AI에게 여러 번 맡겨 보고, 결과가 갈린 곳마다 규칙을 한 줄 추가합니다. 방법은 [tests/naeun-notice-design/README.md](tests/naeun-notice-design/README.md)에 있습니다.

## 올리기 전 점검

0. [AGENTS.md](AGENTS.md)를 읽었고, 처음이라면 `git config core.hooksPath .githooks`를 실행했습니다.
1. `python3 scripts/check_sensitive.py`와 `python3 scripts/validate.py`가 통과합니다.
2. 예시와 테스트 자료에 실제 고객의 이름, 사업자등록번호, 주민등록번호, 카드·계좌번호, 연락처가 없습니다. 화면 캡처도 확인합니다. **이 저장소는 공개 저장소입니다.**
3. 내부 업무 기준, 수수료 정책, 고객 명단처럼 밖에 나가면 안 되는 내용이 없습니다. 그런 스킬은 비공개 저장소에 둡니다.
4. `README.md`의 스킬 목록에 새 스킬을 한 줄 추가했습니다.
5. `CHANGELOG.md`에 한 줄 적고, `.claude-plugin/plugin.json`과 `marketplace.json`의 `version`을 같은 값으로 올렸습니다. 버전을 올리지 않으면 이미 설치한 사람에게 새 내용이 전달되지 않습니다.

## 배포

`main`에는 직접 올릴 수 없습니다. 브랜치를 만들어 PR을 열고, 자동 검사(`validate`)가 통과하고 저장소 관리자(`.github/CODEOWNERS`)가 승인하면 병합합니다. AI 에이전트는 PR까지만 열고 병합하지 않습니다.

```
git checkout -b <브랜치 이름>
git push -u origin <브랜치 이름>     # 그다음 GitHub에서 PR 열기
```

병합한 뒤 새 버전을 내려면 `main`에서 태그를 올립니다.

```
git checkout main && git pull
git tag v1.0.2
git push origin v1.0.2
```

태그를 올리면 스킬별 ZIP이 자동으로 만들어져 Releases에 붙습니다. Claude 앱과 ChatGPT 사용자는 그 ZIP을 받아 씁니다. 손으로 만들려면 `python3 scripts/package.py`.

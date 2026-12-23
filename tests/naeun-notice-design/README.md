# naeun-notice-design 테스트

## 화면 캡처 표시 검사

```
python3 tests/naeun-notice-design/annotate_check.py
```

`scripts/annotate.py`가 받은 빨간 표시·형광펜·검은 막대를 지우고(글자 가장자리 붉은 번짐은 남기고), 기본색 테두리와 태그를 규칙대로 그리는지 봅니다. 검사용 그림은 도형으로 지어내 임시 폴더에서만 쓰고 지웁니다. Pillow가 없으면 건너뜁니다. `annotate.py`나 `references/screenshot-marks.md`를 고친 뒤에 돌립니다.

## 하단 연락처 검사

```
python3 tests/naeun-notice-design/footer_check.py
```

`footer.contact`를 `false`로 하면 기관의 상호·연락처·사업자등록번호가 결과에서 모두 빠지고, 직접 적은 문의처와 관련 자료는 남는지 봅니다. `build.py`의 푸터를 고친 뒤에 돌립니다.

## 면책 문구 검사

```
python3 tests/naeun-notice-design/disclaimer_check.py
```

정한 자리가 아닌 곳의 면책 문구를 빌드가 알리고, 표지 `cover.disclaimer`와 할 일·사실(확정 전 개정안, 계산 기준)은 알리지 않는지 봅니다. `build.py`의 `DISCLAIMER`를 고친 뒤에 돌립니다.

## 반복 테스트

같은 자료를 여러 번, 여러 AI에게 맡겼을 때 같은 구성의 안내문이 나오는지 확인하는 방법입니다. 스킬의 규칙(`references/mapping-rules.md`)을 고친 뒤에 돌립니다.

### 자료

`sources/` 아래에 성격이 다른 자료 네 가지가 있습니다. 모두 테스트용으로 지어낸 내용입니다.

| 폴더 | 자료 | 유형 |
|---|---|---|
| `income-tax-letter` | 종합소득세 자료 제출 요청 공문 + 그림 2장 | 요청형, 일정표·절차 있음 |
| `office-move-memo` | 카톡으로 받은 사무실 이전 메모 + 사진 2장 | 공지형, 번호 없는 줄글 |
| `insurance-email` | 4대보험 취득신고 자료 요청 이메일 + 캡처 1장 | 요청형, 참고표 있음 |
| `fee-change-draft` | 기장료 조정 공지 초안 | 공지형, 금액표 있음 |

### 순서

1. 자료 하나를 `runs/<회차>/<실행 이름>/`으로 복사합니다. 실행마다 폴더를 따로 둡니다(`runs/`는 저장소에 올라가지 않습니다).
2. 서로의 결과를 볼 수 없는 새 AI 세션에 아래처럼 맡깁니다. Claude와 다른 모델을 섞어 4건 이상 돌립니다.

   > skills/naeun-notice-design 스킬의 SKILL.md를 읽고 그대로 따라, 이 폴더의 자료를 안내문으로 만들어줘. content.json과 안내문.html을 이 폴더에 만들고, 다른 실행 폴더는 보지 마. 규칙이 정해 주지 않아 스스로 정한 곳을 마지막에 알려줘.

3. 결과를 비교합니다.

   ```
   python3 tests/naeun-notice-design/compare.py tests/naeun-notice-design/runs/<회차>
   ```

   표지 제목, 구역 수와 제목, 구역별 블록 구성, 그림 사용, 하단 연락처를 넣었는지가 실행끼리 같은지 보여 줍니다.
4. 갈린 곳과, AI가 "스스로 정했다"고 알린 곳을 `mapping-rules.md`에 규칙으로 추가하고 다시 돌립니다.

### 기준

- 표지 제목, 구역 수, 구역 제목, 구역별 블록 구성이 모든 실행에서 같아야 합니다.
- 문장 표현(어미, 단계 제목의 낱말)은 조금 달라도 됩니다.
- 규칙을 만들 때 본 적 없는 새 자료로도 한 번은 돌려 봅니다. 규칙의 예문과 같은 자료만으로는 잘 맞는 것처럼 보이기 쉽습니다.

#!/usr/bin/env python3
"""면책 문구를 정한 자리에만 쓰게 하는지 검사한다. 표준 라이브러리만 쓴다.

    python3 tests/naeun-notice-design/disclaimer_check.py
"""
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "naeun-notice-design"
sys.path.insert(0, str(SKILL / "scripts"))
import build  # noqa: E402

DISCLAIMERS = [
    "이 안내문은 2026년 11월 기준으로 작성했으며, 세부 요건은 다를 수 있습니다.",
    "실제 적용 여부는 개별 상황에 따라 다릅니다.",
    "일반적인 기준이며, 진료과와 지역에 따라 **달라질 수** 있습니다.",
    "노무와 관련한 사항은 참고용으로만 제공하는 자료입니다.",
    "정확한 적용 여부는 담당 세무사에게 문의해 주세요.",
    "이 자료로 생긴 일은 책임지지 않습니다.",
]
# 할 일과 사실은 걸리면 안 된다
KEEP = [
    "금융회사가 제출한 자료라 실제와 다를 수 있으니 금액을 확인해 주세요.",
    "개정안으로, 2026년 12월 국회 본회의와 정부 공표를 거쳐 최종 확정될 예정입니다.",
    "간이세액표로 계산한 금액입니다. 부양가족 수에 따라 달라집니다.",
    "2026년 요율로 계산했습니다.",
    "이 금액이 곧 내실 부가가치세는 아닙니다.",
    "실제 급여는 수당·비과세 항목·부양가족에 따라 달라지니 계약 전에 담당자와 확인해 주세요.",
]


def run(text, **cover):
    build.warnings.clear()
    page = build.build({"org": "naeun", "cover": {"title": ["예시 안내"], **cover},
                        "sections": [{"title": "내용", "blocks": [text]}]}, SKILL)
    return page, [w for w in build.warnings if "면책" in w]


def expect(what, ok):
    print(("✓ " if ok else "✗ ") + what)
    return ok


def main():
    results = [expect(f"알린다: {t}", len(run(t)[1]) == 1) for t in DISCLAIMERS]
    results += [expect(f"그대로 둔다: {t}", not run(t)[1]) for t in KEEP]
    page, found = run("내용입니다.", disclaimer=["노무 내용은 참고용으로만 제공하는 자료입니다."])
    results.append(expect("cover.disclaimer는 표지에 나오고 알리지 않는다", not found and 'class="disclaimer"' in page))
    results.append(expect("도입문에 쓴 면책 문구도 알린다", len(run("내용입니다.", intro=["이 자료는 참고용입니다."])[1]) == 1))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()

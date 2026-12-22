#!/usr/bin/env python3
"""footer.contact를 끄면 기관 연락처만 빠지는지 검사한다. 표준 라이브러리만 쓴다.

    python3 tests/naeun-notice-design/footer_check.py
"""
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "naeun-notice-design"
sys.path.insert(0, str(SKILL / "scripts"))
import build  # noqa: E402

ORG = json.loads((SKILL / "assets" / "orgs" / "naeun.json").read_text(encoding="utf-8"))
# 결과에 남으면 안 되는 기관 정보. 상호는 로고와 제목에도 있으므로 하단의 상호 줄로 본다.
PROFILE = [ORG["phone"], ORG["email"], *ORG["lines"], '<p class="name">']
SOURCES = [{"label": "예시 기관 · 예시 자료", "href": "https://example.com/doc"}]


def body(footer):
    content = {"org": "naeun", "cover": {"title": ["예시 안내"]},
               "sections": [{"title": "내용", "blocks": ["[문의](#contact) 바랍니다."]}]}
    if footer is not None:
        content["footer"] = footer
    page = build.build(content, SKILL)
    # 줄바꿈용 묶음 태그가 글자 사이에 들어가도 찾을 수 있게 지운다
    return page[page.index("<body"):page.index("<script>")].replace('<span class="nw">', "").replace("</span>", "")


def expect(what, ok):
    print(("✓ " if ok else "✗ ") + what)
    return ok


def refuses(value):
    try:
        body({"contact": value})
    except build.ContentError:
        return True
    return False


def main():
    default, on, off = body(None), body({"contact": True}), body({"contact": False})
    own = body({"contact": False, "phone": "02-0000-0000", "contactLabel": "급여팀 문의", "sources": SOURCES})
    results = [
        expect("따로 적지 않으면 전처럼 기관 연락처가 모두 나온다", all(v in default for v in PROFILE)),
        expect("true는 적지 않은 것과 같다", on == default),
        expect("false면 기관 연락처가 하나도 남지 않는다", not any(v in off for v in PROFILE)),
        expect("false면 빈 상자를 남기지 않는다", "<footer" not in off),
        expect("문의 링크가 갈 자리는 하나 남는다", off.count('id="contact"') == 1),
        expect("직접 적은 문의처와 관련 자료는 남는다",
               all(v in own for v in ("tel:0200000000", "급여팀 문의", SOURCES[0]["href"]))),
        expect("그때도 기관 연락처는 없다", not any(v in own for v in PROFILE)),
        expect("true·false가 아니면 거절한다", all(refuses(v) for v in ("false", 0, None))),
    ]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()

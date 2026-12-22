#!/usr/bin/env python3
"""이미 만든 안내문 고치기: '크게 보기'를 스크립트 없이 동작하게 바꾸고, 표의 세로 스크롤을 막는다.

    python3 upgrade_zoom.py 예전_안내문.html -o 고친_안내문.html

1.1.1 이하로 만든 안내문은 '크게 보기'가 스크립트로 열린다. 오토 공문 주소처럼 글 안의 스크립트를
막는 곳에서는 눌러도 열리지 않는다. content.json이 남아 있으면 다시 빌드하는 것이 먼저이고,
이 도구는 HTML만 남아 있을 때 쓴다. 원본은 바꾸지 않고 새 파일을 만든다.

배포된 주소에서 내려받은 파일도 받는다. 배포할 때 덧붙은 <base>와 바깥 스크립트 태그는 지운다.
"""
import argparse
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

FIGURE = re.compile(
    r'<button type="button" class="(?P<cls>open-image[^"]*)"[^>]*?aria-label="(?P<label>[^"]*)"[^>]*>'
    r'(?P<img><img\b[^>]*>)</button>'
    r'<figcaption><span>(?P<cap>.*?)</span>'
    r'<span class="zoom"[^>]*>(?P<zoom>.*?)</span></figcaption>',
    re.S)


def zoom_css():
    css = (ASSETS / "base.css").read_text(encoding="utf-8")
    a, b = css.index("/* 크게 보기"), css.index("/* 좁은 화면 */")
    return (css[a:b].strip()
            + "\n.shot{position:relative}"
            + "\n.grid{overflow-x:auto;overflow-y:hidden}"
            + "\n@media print{.zoom-toggle,.zoom-close{display:none!important}.grid{overflow:visible}}\n")


def upgrade(page):
    if 'class="zoom-toggle"' in page:
        return page, None
    count = 0

    def figure(m):
        nonlocal count
        count += 1
        zid = f"zoom{count}"
        return (f'<input type="checkbox" class="zoom-toggle" id="{zid}" aria-label="{m.group("label")}">'
                f'<label class="{m.group("cls")}" for="{zid}">{m.group("img")}</label>'
                f'<figcaption><span>{m.group("cap")}</span>'
                f'<label class="zoom" for="{zid}" aria-hidden="true">{m.group("zoom")}</label></figcaption>'
                f'<label class="zoom-close" for="{zid}" aria-hidden="true">닫기</label>')

    page = FIGURE.sub(figure, page)
    # 스크립트가 없을 때 '크게 보기' 글자를 숨기던 규칙을 지운다
    page = page.replace(",html:not(.js) .shot figcaption .zoom", "")
    page = re.sub(r"<dialog\b[^>]*class=\"viewer\".*?</dialog>\s*", "", page, flags=re.S)
    # 글 안의 스크립트는 새 것으로 바꾸고, 배포할 때 덧붙은 태그는 지운다
    js = (ASSETS / "base.js").read_text(encoding="utf-8")
    page = re.sub(r"<script\b[^>]*\bsrc=[^>]*>\s*</script>\s*", "", page)
    page = re.sub(r"<base\b[^>]*>\s*", "", page)
    page, n = re.subn(r"<script>.*?</script>", lambda m: "<script>\n" + js + "</script>", page, count=1, flags=re.S)
    if "</style>" not in page:
        raise ValueError("이 스킬로 만든 안내문이 아닙니다(<style>이 없습니다)")
    k = page.rindex("</style>")
    page = page[:k] + "\n/* upgrade_zoom.py */\n" + zoom_css() + page[k:]
    return page, count


def main():
    ap = argparse.ArgumentParser(description="예전 안내문의 '크게 보기'를 스크립트 없이 동작하게 고치기")
    ap.add_argument("html", type=Path, help="예전에 만든 안내문 HTML")
    ap.add_argument("-o", "--output", type=Path, required=True, help="고친 파일을 쓸 경로")
    a = ap.parse_args()
    if not a.html.is_file():
        sys.exit(f"오류: 파일이 없습니다 → {a.html}")
    if a.output.resolve() == a.html.resolve():
        sys.exit("오류: 원본을 덮어쓰지 않습니다. -o에 다른 경로를 적어 주세요.")
    try:
        page, count = upgrade(a.html.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"오류: {e}")
    a.output.write_text(page, encoding="utf-8")
    if count is None:
        print(f"그대로 복사: {a.output} (이미 새 방식의 안내문입니다)")
    else:
        print(f"완성: {a.output} (그림 {count}장의 '크게 보기'를 바꾸고 표의 세로 스크롤을 막음)")


if __name__ == "__main__":
    main()

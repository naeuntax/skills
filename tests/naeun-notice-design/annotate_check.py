#!/usr/bin/env python3
"""annotate.py 검사. 그림은 이 스크립트가 도형으로 지어내 임시 폴더에서만 쓰고 지운다.

    python3 tests/naeun-notice-design/annotate_check.py

Pillow가 없으면 검사를 건너뛴다(종료 코드 0, 안내만 출력).
"""
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("annotate", ROOT / "skills/naeun-notice-design/scripts/annotate.py")
annotate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(annotate)

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("건너뜀: Pillow가 없어 annotate.py를 검사하지 않았습니다 (pip install pillow)")
    sys.exit(0)

PRIMARY = annotate.PRIMARY
failures = []


def check(ok, msg):
    print(("✓ " if ok else "✗ ") + msg)
    if not ok:
        failures.append(msg)


def text_stripe(d, x, y, n, h=12, color=(40, 40, 40)):
    """글자 줄처럼 보이는 세로 획 묶음."""
    for k in range(n):
        d.rectangle((x + k * 7, y, x + k * 7 + 2, y + h), fill=color)


def make_screen():
    """지어낸 화면: 회색 메뉴, 글자 줄, 버튼, 받은 표시(빨간 박스·작은 박스·번호 동그라미·형광펜·검은 막대)."""
    im = Image.new("RGB", (1200, 700), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1199, 60), fill=(244, 244, 245))
    d.rectangle((900, 300, 1080, 340), fill=(0, 102, 204))          # 파란 버튼 (색 있는 UI)
    text_stripe(d, 100, 150, 30)
    text_stripe(d, 100, 400, 20)
    # ClearType 번짐: 글자 획 왼쪽 붉은 1px, 오른쪽 푸른 1px
    for k in range(12):
        x = 600 + k * 9
        d.rectangle((x, 500, x + 2, 514), fill=(20, 20, 20))
        d.line((x - 1, 500, x - 1, 514), fill=(190, 70, 60))
        d.line((x + 3, 500, x + 3, 514), fill=(60, 80, 200))
    # 받은 표시
    d.rectangle((90, 140, 330, 172), outline=(230, 20, 20), width=3)  # 큰 빨간 박스
    d.rectangle((700, 150, 714, 164), outline=(235, 30, 30), width=2)  # 작은 박스
    d.ellipse((60, 380, 88, 408), fill=(225, 25, 25))                   # 번호 동그라미
    d.text((70, 386), "1", fill=(255, 255, 255))
    # 형광펜: 글자 줄 위에 곱하기로 노랑
    hl = (255, 240, 90)
    px = im.load()
    for y in range(396, 418):
        for x in range(96, 250):
            r, g, b = px[x, y]
            px[x, y] = (r * hl[0] // 255, g * hl[1] // 255, b * hl[2] // 255)
    d.rectangle((400, 600, 560, 620), fill=(0, 0, 0))                  # 검은 가림 막대
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=70)                                     # JPEG 번짐까지 재현
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def reds(im, box):
    x0, y0, x1, y1 = box
    n = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = im.getpixel((x, y))
            if r - max(g, b) >= 60 and r >= 120:
                n += 1
    return n


def near(a, b, tol):
    return all(abs(p - q) <= tol for p, q in zip(a, b))


def main():
    fonts = annotate.Fonts()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        raw = make_screen()
        raw.save(tmp / "screen.png")

        # 1. 받은 표시 지우기 (새 표시 없이)
        clean, _ = annotate.render({"src": "screen.png"}, tmp, fonts)
        check(reds(clean, (85, 135, 336, 178)) == 0, "큰 빨간 박스와 JPEG 번짐이 지워졌다")
        check(reds(clean, (695, 145, 720, 170)) == 0, "작은 빨간 박스가 지워졌다")
        check(reds(clean, (55, 375, 94, 414)) == 0 and min(clean.getpixel((74, 394))) >= 200,
              "번호 동그라미가 안쪽 숫자까지 지워졌다")
        fringe = [(600 + k * 9 - 1, 507) for k in range(12)]
        check(all(near(clean.getpixel(p), raw.getpixel(p), 3) for p in fringe),
              "글자 가장자리의 붉은 번짐(ClearType)은 그대로다")
        yellow = sum(1 for y in range(398, 416) for x in range(98, 248)
                     if (lambda c: c[2] < min(c[0], c[1]) - 40)(clean.getpixel((x, y))))
        check(yellow == 0, "노란 형광펜이 지워졌다")
        check(min(clean.getpixel((153, 405))) >= 235, "형광펜 아래 흰 바탕이 되살아났다")
        check(near(clean.getpixel((480, 610)), annotate.BAR_GRAY, 2), "검은 가림 막대가 옅은 회색이 됐다")
        check(near(clean.getpixel((990, 320)), raw.getpixel((990, 320)), 2), "파란 버튼 같은 다른 색은 그대로다")

        # 2. 새 표시: 테두리·태그·바깥 누르기
        fig = {"src": "screen.png", "marks": [{"box": [880, 290, 220, 60], "label": "1", "pos": "tl"}]}
        out, _ = annotate.render(fig, tmp, fonts)
        s = 1200 / 720
        pad = annotate.CSS["pad"] * s
        bx = (880 - pad, 290 - pad, 1100 + pad, 350 + pad)
        edge = out.getpixel((round((bx[0] + bx[2]) / 2), round(bx[1])))
        check(near(edge, PRIMARY, 30), "테두리가 기본색(--primary)이다")
        check(near(out.getpixel((990, 320)), clean.getpixel((990, 320)), 2), "표시 안쪽은 원래 색 그대로다")
        inner_glow = out.getpixel((round(bx[0]) + 4, 320))
        check(near(inner_glow, clean.getpixel((round(bx[0]) + 4, 320)), 3), "빛번짐은 테두리 바깥에만 있다")
        o, c = out.getpixel((150, 600)), clean.getpixel((150, 600))
        check(sum(o) < sum(c) and sum(o) > sum(c) * 0.85, "표시 밖은 아주 살짝 어두워졌다")
        oc, cc = out.getpixel((300, 30)), clean.getpixel((300, 30))
        check(sum(oc) < sum(cc), "표시 밖 회색 메뉴도 살짝 눌렸다")
        # 흑백이 아닌지: 색 있는 버튼을 표시 밖에 두고 다시
        fig2 = {"src": "screen.png", "marks": [{"box": [100, 140, 220, 40], "label": "1"}]}
        out2, _ = annotate.render(fig2, tmp, fonts)
        r, g, b = out2.getpixel((990, 320))
        r0, g0, b0 = clean.getpixel((990, 320))
        check(b - r > 40 and (b - r) < (b0 - r0), "표시 밖은 흑백이 아니라 채도만 조금 낮아졌다")

        # 태그: 기본색 단색, 글자 정중앙
        tw, th, font = annotate.tag_size("1", "tag", s, fonts)
        x, y, _ = annotate.place("tl", bx, tw, th, out.size, s)
        # 오른쪽 끝 요소: 태그 오른쪽이 상자 오른쪽에 맞는다 (그림 밖으로 나가지 않음)
        check(x + tw <= 1200 and x >= 0, "태그가 그림 안에 있다")
        tag_px = [out.getpixel((xx, yy)) for xx in range(x + 2, x + tw - 2) for yy in range(y + 2, y + th - 2)]
        solid = [p for p in tag_px if near(p, PRIMARY, 6)]
        check(len(solid) > len(tag_px) * 0.6, "태그가 기본색 단색이다")
        ink = [(xx, yy) for xx in range(x, x + tw) for yy in range(y, y + th) if min(out.getpixel((xx, yy))) > 200]
        if ink:
            ix0, ix1 = min(p[0] for p in ink), max(p[0] for p in ink)
            iy0, iy1 = min(p[1] for p in ink), max(p[1] for p in ink)
            dx = (ix0 + ix1) / 2 - (x + (tw - 1) / 2)
            dy = (iy0 + iy1) / 2 - (y + (th - 1) / 2)
            check(abs(dx) <= 1.5 and abs(dy) <= 1.5, f"태그 글자가 가로·세로 정중앙이다 (차이 {dx:+.1f}, {dy:+.1f}px)")
        else:
            check(False, "태그 글자를 찾지 못했다")

        # 3. 폭이 다른 그림도 안내문에서 같은 크기로 보인다
        _, h_wide, _ = annotate.tag_size("1", "tag", 1440 / 720, fonts)
        _, h_half, _ = annotate.tag_size("1", "tag", 720 / 720, fonts)
        check(abs(h_wide - 2 * h_half) <= 1, f"태그 높이가 그림 폭에 비례한다 ({h_wide}px / {h_half}px)")
        _, h_narrow, _ = annotate.tag_size("1", "tag", 480 / 480, fonts)
        check(h_narrow == h_half, "좁은 그림(480px 표시)도 같은 크기로 보인다")

        # 4. 오른쪽 끝 요소는 태그를 오른쪽에 맞춘다
        x, _, _ = annotate.place("tl", (1150, 300, 1195, 330), 80, 24, (1200, 700), 1)
        check(x + 80 <= 1195 + 1 and x + 80 >= 1190, "그림 오른쪽 끝 요소의 태그가 오른쪽에 맞춰졌다")

        # 5. 팝업 밝게 남기기(outline: false): 테두리 없음
        fig3 = {"src": "screen.png", "marks": [{"box": [300, 200, 400, 300], "outline": False}]}
        out3, _ = annotate.render(fig3, tmp, fonts)
        edge3 = [out3.getpixel((500, yy)) for yy in range(190, 200)]
        check(not any(near(p, PRIMARY, 40) for p in edge3), "outline:false 이면 테두리를 그리지 않는다")
        check(near(out3.getpixel((500, 350)), clean.getpixel((500, 350)), 2), "outline:false 영역은 밝게 남는다")

        # 6. 번호 동그라미(휴대폰 화면 묶음)
        fig4 = {"src": "screen.png", "style": "dot", "marks": [{"box": [100, 140, 220, 40], "label": "2"}]}
        annotate.render(fig4, tmp, fonts)
        try:
            annotate.render({**fig4, "marks": [{"box": [100, 140, 220, 40], "label": "사업자"}]}, tmp, fonts)
            check(False, "dot 스타일은 숫자만 받는다")
        except annotate.MarkError:
            check(True, "dot 스타일은 숫자만 받는다")

        # 7. 태그 3개 초과, 번호 이어짐
        many = {"src": "screen.png", "marks": [{"box": [10 + 60 * k, 300, 40, 20], "label": str(k + 1)} for k in range(4)]}
        _, notes = annotate.render(many, tmp, fonts)
        check(any("3개 이하" in n for n in notes), "태그가 3개를 넘으면 알려 준다")
        notes = annotate.check_numbers([{"marks": [{"label": "1"}, {"label": "2"}]}, {"marks": [{"label": "4"}]},
                                        {"group": "앱", "marks": [{"label": "1"}]}])
        check(len(notes) == 1 and "3" in notes[0], "번호가 건너뛰면 알려 주고, group이 다르면 1부터 센다")

        # 8. 예시 값 바꾸기
        fig5 = {"src": "screen.png", "replace": [{"box": [100, 148, 120, 18], "text": "123-45-67890"}]}
        out5, _ = annotate.render(fig5, tmp, fonts)
        check(min(out5.getpixel((215, 157))) >= 200, "바꾼 칸 뒤쪽의 원래 글자가 지워졌다")

        # 9. 원본을 덮어쓰지 않는다
        spec_file = tmp / "marks.json"
        spec_file.write_text(json.dumps({"figures": [{"src": "screen.png", "out": "screen.png"}]}), encoding="utf-8")
        try:
            annotate.run(spec_file)
            check(False, "out이 원본과 같으면 멈춘다")
        except annotate.MarkError:
            check(True, "out이 원본과 같으면 멈춘다")
        spec_file.write_text(json.dumps({"figures": [{"src": "screen.png", "out": "out/screen.webp",
                                                      "marks": [{"box": [880, 290, 220, 60], "label": "1"}]}]}),
                             encoding="utf-8")
        before = (tmp / "screen.png").read_bytes()
        made, _ = annotate.run(spec_file)
        check(len(made) == 1 and made[0].is_file() and (tmp / "screen.png").read_bytes() == before,
              "결과 그림을 따로 만들고 원본은 그대로다")
        with Image.open(made[0]) as im:
            check("exif" not in im.info, "결과 그림에 촬영 정보가 없다")

    if failures:
        sys.exit(f"\n실패 {len(failures)}건")
    print(f"\n모두 통과 (한글 글꼴: {'있음' if fonts.korean else '없음, 기본 글꼴로 검사'})")


if __name__ == "__main__":
    main()

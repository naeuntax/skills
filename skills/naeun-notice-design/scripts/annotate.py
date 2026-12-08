#!/usr/bin/env python3
"""화면 캡처 표시기: 받은 캡처의 빨간 표시·형광펜을 지우고 나은 안내문 방식으로 다시 그린다.

    python3 annotate.py marks.json            # marks.json에 적힌 그림을 모두 만든다
    python3 annotate.py marks.json --check    # 검사만 하고 그림은 만들지 않는다

Pillow가 필요하다(`pip install pillow`). 안내문 빌드(build.py)에는 필요 없다.
원본 그림은 덮어쓰지 않는다. 글꼴은 운영체제 기본 글꼴 폴더에서 읽기만 한다.
규칙과 marks.json 형식은 references/screenshot-marks.md 를 본다.
"""
import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except ImportError:  # 검사 도구가 모듈만 불러올 때를 위해 바로 끝내지 않는다
    Image = None

PRIMARY = (0, 120, 111)        # base.css --primary
BAR_GRAY = (228, 228, 231)     # base.css --border. 검은 가림 막대를 바꿀 색
DISPLAY = {"full": 720, "narrow": 480}  # 안내문 안에서 그림이 보이는 폭(CSS px)

# 안내문에 보이는 크기(CSS px). 그림 폭에 맞춰 늘리거나 줄여, 어느 그림이든 같은 크기로 보이게 한다.
CSS = {
    "font": 13, "tag_h": 24, "tag_pad": 9, "tag_radius": 6,
    "dot": 22, "dot_font": 12,
    "line": 1.5, "pad": 3, "radius": 4, "gap": 5,
    "glow": 6, "shadow_blur": 3, "shadow_y": 1, "margin": 4,
}
POSITIONS = ("tl", "tr", "in-tl", "in-tr", "above", "below", "left", "right", "corner")
MAX_MARKS = 3

FONT_CANDIDATES = [
    ("C:/Windows/Fonts/malgunbd.ttf", 0),
    ("C:/Windows/Fonts/malgun.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 6),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
    ("/Library/Fonts/NanumGothicBold.ttf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 1),
    ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),
]


class MarkError(Exception):
    pass


# ───────────────────────── 글꼴 ─────────────────────────
class Fonts:
    """크기별 글꼴. 한글 글꼴을 못 찾으면 Pillow 기본 글꼴(영문·숫자만)을 쓴다."""

    def __init__(self, path=None):
        self.path, self.index = None, 0
        if path:
            if not Path(path).is_file():
                raise MarkError(f"글꼴 파일이 없습니다 → {path}")
            self.path = str(path)
        else:
            for p, idx in FONT_CANDIDATES:
                if Path(p).is_file():
                    self.path, self.index = p, idx
                    break
        self.cache = {}

    @property
    def korean(self):
        return self.path is not None

    def get(self, size):
        size = max(6, int(round(size)))
        if size not in self.cache:
            if self.path:
                try:
                    self.cache[size] = ImageFont.truetype(self.path, size, index=self.index)
                except OSError:
                    self.cache[size] = ImageFont.truetype(self.path, size)
            else:
                try:
                    self.cache[size] = ImageFont.load_default(size)
                except TypeError:  # Pillow 10.1 이전
                    self.cache[size] = ImageFont.load_default()
        return self.cache[size]


# ───────────────────────── 기본 도구 ─────────────────────────
def threshold(band, lo):
    return band.point(lambda v: 255 if v >= lo else 0)


def mask_and(a, b):
    return ImageChops.multiply(a, b)


def components(mask):
    """255인 픽셀의 8방향 연결 덩어리. [(픽셀 번호 목록, (x0, y0, x1, y1))]."""
    w, h = mask.size
    data = bytearray(mask.tobytes())
    out = []
    for start in range(len(data)):
        if not data[start]:
            continue
        data[start] = 0
        q, pix = deque([start]), []
        x0 = y0 = 10 ** 9
        x1 = y1 = -1
        while q:
            i = q.popleft()
            pix.append(i)
            y, x = divmod(i, w)
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for dy in (-1, 0, 1):
                yy = y + dy
                if yy < 0 or yy >= h:
                    continue
                for dx in (-1, 0, 1):
                    xx = x + dx
                    if 0 <= xx < w:
                        j = yy * w + xx
                        if data[j]:
                            data[j] = 0
                            q.append(j)
        out.append((pix, (x0, y0, x1, y1)))
    return out


def paint(mask, pixels, size):
    """픽셀 번호 목록을 255로 칠한 새 마스크."""
    data = bytearray(size[0] * size[1])
    for i in pixels:
        data[i] = 255
    m = Image.frombytes("L", size, bytes(data))
    return ImageChops.lighter(mask, m) if mask else m


def inpaint(img, mask):
    """마스크 자리를 바깥 테두리부터 이웃 평균으로 채운다(가는 선·작은 영역용)."""
    w, h = img.size
    px = img.load()
    known = bytearray(255 if v == 0 else 0 for v in mask.tobytes())
    todo = {i for i, v in enumerate(known) if not v}
    while todo:
        ready = []
        for i in todo:
            y, x = divmod(i, w)
            acc, n = [0, 0, 0], 0
            for dy in (-1, 0, 1):
                yy = y + dy
                if 0 <= yy < h:
                    for dx in (-1, 0, 1):
                        xx = x + dx
                        if (dx or dy) and 0 <= xx < w and known[yy * w + xx]:
                            c = px[xx, yy]
                            acc[0] += c[0]
                            acc[1] += c[1]
                            acc[2] += c[2]
                            n += 1
            if n:
                ready.append((i, x, y, (acc[0] // n, acc[1] // n, acc[2] // n)))
        if not ready:  # 그림 전체가 마스크인 경우
            break
        for i, x, y, c in ready:
            px[x, y] = c
            known[i] = 255
            todo.discard(i)


def box_of(v, where):
    if not (isinstance(v, list) and len(v) == 4 and all(isinstance(n, (int, float)) for n in v)):
        raise MarkError(f"{where}: box는 [x, y, 너비, 높이] 숫자 네 개입니다 → {v!r}")
    x, y, bw, bh = (int(round(n)) for n in v)
    if bw <= 0 or bh <= 0:
        raise MarkError(f"{where}: box의 너비·높이는 0보다 커야 합니다 → {v!r}")
    return x, y, x + bw, y + bh


# ───────────────────────── 받은 표시 지우기 ─────────────────────────
def red_marks(img, keep=()):
    """빨간 박스·밑줄·번호 동그라미 마스크. 글자 가장자리의 붉은 번짐(ClearType)은 넣지 않는다."""
    r, g, b = img.split()
    score = ImageChops.subtract(r, ImageChops.lighter(g, b))      # R - max(G, B)
    seeds = mask_and(threshold(score, 100), threshold(r, 150))   # 진한 빨강만 씨앗으로
    for k in keep:
        seeds.paste(0, k)
    w, h = img.size
    picked, fill = [], None
    for pix, (x0, y0, x1, y1) in components(seeds):
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        n = len(pix)
        if n < 12:
            continue
        aspect = bw / bh
        long_stroke = max(bw, bh) >= 30
        edge = sum(1 for i in pix
                   if min(i % w - x0, x1 - i % w, i // w - y0, y1 - i // w) <= 2)
        box_like = bw >= 8 and bh >= 8 and edge / n >= 0.75
        round_like = 12 <= bw <= 90 and 0.75 <= aspect <= 1.33
        if round_like:
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, bw / 2, bh / 2
            ring = sum(1 for i in pix
                       if 0.6 <= (((i % w - cx) / rx) ** 2 + ((i // w - cy) / ry) ** 2) ** 0.5 <= 1.15)
            disc = n / (bw * bh) >= 0.45
            if disc or ring / n >= 0.7:
                # 번호 동그라미: 안쪽 숫자까지 통째로 지운다
                fill = fill or Image.new("L", img.size, 0)
                ImageDraw.Draw(fill).ellipse((x0 - 3, y0 - 3, x1 + 3, y1 + 3), fill=255)
                continue
        if long_stroke or box_like:
            picked.extend(pix)
    mask = paint(None, picked, img.size)
    if fill:
        mask = ImageChops.lighter(mask, fill)
    if not mask.getbbox():
        return None
    # JPEG로 번진 자국: 찾은 표시 둘레 4px 안에서 무채색이 아닌 픽셀(옅은 빨강, 반대편 청록 번짐)까지
    near = mask.filter(ImageFilter.MaxFilter(9))
    chroma = ImageChops.subtract(ImageChops.lighter(r, ImageChops.lighter(g, b)),
                                 ImageChops.darker(r, ImageChops.darker(g, b)))
    bleed = mask_and(near, threshold(chroma, 10))
    mask = ImageChops.lighter(mask, bleed).filter(ImageFilter.MaxFilter(3))
    for k in keep:
        mask.paste(0, k)
    return mask


def remove_highlight(img, keep=()):
    """노란 형광펜을 걷어낸다. 형광펜이 곱하기로 덮였다고 보고 원래 밝기를 되살린다."""
    r, g, b = img.split()
    yellow = mask_and(mask_and(threshold(r, 190), threshold(g, 170)),
                      threshold(ImageChops.subtract(ImageChops.darker(r, g), b), 70))
    for k in keep:
        yellow.paste(0, k)
    w = img.size[0]
    regions = []
    for pix, (x0, y0, x1, y1) in components(yellow):
        if len(pix) >= 60 and x1 - x0 >= 20:
            regions.append(((x0 - 2, y0 - 2, x1 + 3, y1 + 3), pix))
    if not regions:
        return 0
    px = img.load()
    for (x0, y0, x1, y1), pix in regions:
        cols = [px[i % w, i // w] for i in pix]
        paper = [c for c in cols if c[0] >= 235 and c[1] >= 215] or cols  # 형광펜 아래 흰 바탕
        hr, hg, hb = (max(1, sorted(c[k] for c in paper)[len(paper) // 2]) for k in range(3))
        for y in range(max(0, y0), min(img.size[1], y1)):
            for x in range(max(0, x0), min(w, x1)):
                cr, cg, cb = px[x, y]
                if cb < min(cr, cg) - 10:
                    nr, ng, nb = min(255, cr * 255 // hr), min(255, cg * 255 // hg), min(255, cb * 255 // hb)
                    if nb < min(nr, ng) - 20:  # JPEG로 번진 노란 기운이 남으면 같은 밝기의 회색으로
                        nr = ng = nb = (nr * 299 + ng * 587 + nb * 114) // 1000
                    px[x, y] = (nr, ng, nb)
    return len(regions)


def lighten_bars(img, keep=()):
    """검은 가림 막대(꽉 찬 검은 사각형)를 옅은 회색 막대로 바꾼다."""
    r, g, b = img.split()
    dark = mask_and(mask_and(ImageChops.invert(threshold(r, 41)), ImageChops.invert(threshold(g, 41))),
                    ImageChops.invert(threshold(b, 41)))
    for k in keep:
        dark.paste(0, k)
    draw, n = ImageDraw.Draw(img), 0
    for pix, (x0, y0, x1, y1) in components(dark):
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if bw >= 24 and bh >= 8 and len(pix) / (bw * bh) >= 0.95:
            draw.rectangle((x0, y0, x1, y1), fill=BAR_GRAY)
            n += 1
    return n


# ───────────────────────── 예시 값 바꾸기 ─────────────────────────
def replace_text(img, box, text, fonts, align="left"):
    """box 안의 글자를 지우고 같은 색·크기로 예시 값을 쓴다."""
    x0, y0, x1, y1 = box
    region = img.crop(box)
    border = [region.getpixel((x, y)) for x in range(region.width) for y in (0, region.height - 1)]
    border += [region.getpixel((x, y)) for y in range(region.height) for x in (0, region.width - 1)]
    border.sort(key=sum)
    bg = border[len(border) // 2]
    ink = max(region.getdata(), key=lambda c: abs(sum(c) - sum(bg)))  # 바탕과 가장 다른 색 = 글자색
    if abs(sum(ink) - sum(bg)) < 90:
        ink = (40, 40, 40) if sum(bg) > 380 else (240, 240, 240)
    draw = ImageDraw.Draw(img)
    draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill=bg)
    h = y1 - y0
    size = h * 0.72
    font = fonts.get(size)
    while size > 6 and draw.textlength(text, font=font) > (x1 - x0) - 2:
        size -= 1
        font = fonts.get(size)
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    ty = y0 + (h - (b - t)) / 2 - t
    if align == "center":
        tx = x0 + ((x1 - x0) - (r - l)) / 2 - l
    elif align == "right":
        tx = x1 - 1 - r
    else:
        tx = x0 + 1 - l
    draw.text((tx, ty), text, font=font, fill=ink)


# ───────────────────────── 새 표시 그리기 ─────────────────────────
def rounded_mask(size, rect, radius, width=0):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    if width:
        d.rounded_rectangle(rect, radius=radius, outline=255, width=width)
    else:
        d.rounded_rectangle(rect, radius=radius, fill=255)
    return m


def tag_size(label, style, s, fonts):
    if style == "dot":
        d = round(CSS["dot"] * s)
        return d, d, fonts.get(CSS["dot_font"] * s)
    font = fonts.get(CSS["font"] * s)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, _, r, _ = probe.textbbox((0, 0), label, font=font)
    return round((r - l) + 2 * CSS["tag_pad"] * s), round(CSS["tag_h"] * s), font


def place(pos, box, tw, th, img_size, s):
    """태그 왼쪽 위 좌표. 그림 밖으로 나가면 오른쪽 맞춤·아래로 옮기기·안쪽으로 넣기 순서로 고친다."""
    x0, y0, x1, y1 = box
    g, m = CSS["gap"] * s, CSS["margin"] * s
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    W, H = img_size
    table = {
        "tl": (x0, y0 - g - th), "tr": (x1 - tw, y0 - g - th),
        "in-tl": (x0 + g, y0 + g), "in-tr": (x1 - g - tw, y0 + g),
        "above": (cx - tw / 2, y0 - g - th), "below": (cx - tw / 2, y1 + g),
        "left": (x0 - g - tw, cy - th / 2), "right": (x1 + g, cy - th / 2),
        "corner": (x0 - tw / 2, y0 - th / 2),
    }
    x, y = table[pos]
    moved = None
    if x + tw > W - m and pos in ("tl", "above", "below", "corner", "in-tl"):
        x = (x1 - g - tw) if pos == "in-tl" else (x1 - tw)  # 그림 오른쪽 끝 요소는 오른쪽에 맞춘다
    if y < m and pos in ("tl", "tr", "above"):
        y, moved = y1 + g, "아래"
        if y + th > H - m:
            y, moved = y0 + g, "상자 안"
    if pos == "right" and x + tw > W - m:
        x, moved = x0 - g - tw, "왼쪽"
    if pos == "left" and x < m:
        x, moved = x1 + g, "오른쪽"
    x = min(max(x, m), W - m - tw)
    y = min(max(y, m), H - m - th)
    return round(x), round(y), moved


def render(fig, base, fonts, where="figure"):
    """그림 하나를 만든다. (Image, 주의 목록)."""
    if Image is None:
        raise MarkError("Pillow가 필요합니다: pip install pillow")
    allowed = {"src", "out", "size", "display", "style", "clean", "bars", "keep", "replace", "erase",
               "patch", "dim", "marks", "group"}
    extra = set(fig) - allowed
    if extra:
        raise MarkError(f"{where}: 알 수 없는 항목 {sorted(extra)} (쓸 수 있는 항목: {sorted(allowed)})")
    notes = []
    src = base / fig.get("src", "")
    if not fig.get("src") or not src.is_file():
        raise MarkError(f"{where}: src 그림이 없습니다 → {src}")
    img = Image.open(src)
    img.load()
    img = img.convert("RGB")
    W, H = img.size

    # 1. 밝은 캡처에서 가져다 붙이기 (어두운 화면에 묻힌 버튼)
    for i, p in enumerate(fig.get("patch", [])):
        w2 = f"{where}.patch[{i}]"
        other = base / p.get("src", "")
        if not other.is_file():
            raise MarkError(f"{w2}: src 그림이 없습니다 → {other}")
        box = box_of(p.get("box"), w2)
        at = p.get("at", box[:2])
        with Image.open(other) as o:
            piece = o.convert("RGB").crop(box)
        img.paste(piece, (int(at[0]), int(at[1])))

    keep = [box_of(k, f"{where}.keep[{i}]") for i, k in enumerate(fig.get("keep", []))]
    # 2. 받은 빨간 표시·형광펜 지우기
    if fig.get("clean", True):
        m = red_marks(img, keep)
        if m:
            inpaint(img, m)
        remove_highlight(img, keep)
    # 3. 검은 가림 막대 → 옅은 회색
    if fig.get("bars", True):
        lighten_bars(img, keep)
    # 4. 마우스 커서 등 지우기
    for i, e in enumerate(fig.get("erase", [])):
        m = Image.new("L", img.size, 0)
        m.paste(255, box_of(e, f"{where}.erase[{i}]"))
        inpaint(img, m)
    # 5. 개인정보를 예시 값으로
    for i, r in enumerate(fig.get("replace", [])):
        w2 = f"{where}.replace[{i}]"
        if not isinstance(r, dict) or not r.get("text"):
            raise MarkError(f"{w2}: {{\"box\": [...], \"text\": \"예시 값\"}} 형태여야 합니다")
        if r.get("align", "left") not in ("left", "center", "right"):
            raise MarkError(f"{w2}: align은 left · center · right 중 하나입니다")
        if not fonts.korean and re.search(r"[^\x00-\x7f]", r["text"]):
            notes.append(f"{w2}: 한글 글꼴을 찾지 못했습니다. --font 로 글꼴 파일을 지정해 주세요.")
        replace_text(img, box_of(r.get("box"), w2), r["text"], fonts, r.get("align", "left"))

    # 6. 새 표시
    size = fig.get("size", "auto")
    if size not in ("auto", "full", "narrow"):
        raise MarkError(f"{where}: size는 auto · full · narrow 중 하나입니다")
    display = fig.get("display") or DISPLAY["narrow" if size == "narrow" or (size == "auto" and H > W) else "full"]
    s = W / float(display)
    style = fig.get("style", "tag")
    if style not in ("tag", "dot"):
        raise MarkError(f"{where}: style은 tag 또는 dot 입니다")
    marks = fig.get("marks", [])
    if not isinstance(marks, list):
        raise MarkError(f"{where}: marks는 [ ... ] 목록이어야 합니다")
    tags = [mk for mk in marks if mk.get("label")]
    if len(tags) > MAX_MARKS:
        notes.append(f"{where}: 태그가 {len(tags)}개입니다. 한 그림에 {MAX_MARKS}개 이하로 하고, 넘치면 그림을 나눠 주세요.")
    pad = CSS["pad"] * s
    boxes = []
    for i, mk in enumerate(marks):
        w2 = f"{where}.marks[{i}]"
        x0, y0, x1, y1 = box_of(mk.get("box"), w2)
        boxes.append((max(0, x0 - pad), max(0, y0 - pad), min(W - 1, x1 + pad), min(H - 1, y1 + pad)))
        pos = mk.get("pos", "tl")
        if pos not in POSITIONS:
            raise MarkError(f"{w2}: pos는 {', '.join(POSITIONS)} 중 하나입니다 → {pos!r}")
        label = str(mk.get("label", ""))
        if style == "dot" and label and not re.fullmatch(r"\d{1,2}", label):
            raise MarkError(f"{w2}: dot(번호 동그라미)의 label은 숫자만 씁니다 → {label!r}")
        if label and not fonts.korean and re.search(r"[^\x00-\x7f]", label):
            notes.append(f"{w2}: 한글 글꼴을 찾지 못해 태그 글자가 깨질 수 있습니다. --font 로 글꼴 파일을 지정해 주세요.")

    if boxes and fig.get("dim", True):
        inside = Image.new("L", img.size, 0)
        r = CSS["radius"] * s
        for bx in boxes:
            ImageDraw.Draw(inside).rounded_rectangle(bx, radius=r, fill=255)
        muted = ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(0.6)).enhance(0.93)
        img = Image.composite(img, muted, inside)

    out = img.convert("RGBA")
    for mk, bx in zip(marks, boxes):
        if mk.get("outline", True) is False:
            continue
        lw = max(1, round(CSS["line"] * s))
        r = CSS["radius"] * s
        interior = rounded_mask(out.size, bx, r)
        glow = rounded_mask(out.size, bx, r, width=lw * 3).filter(ImageFilter.GaussianBlur(CSS["glow"] * s / 2))
        glow = ImageChops.subtract(glow, interior).point(lambda v: int(v * 0.55))
        layer = Image.new("RGBA", out.size, PRIMARY + (0,))
        layer.putalpha(glow)
        out = Image.alpha_composite(out, layer)
        ImageDraw.Draw(out).rounded_rectangle(bx, radius=r, outline=PRIMARY + (255,), width=lw)

    for i, (mk, bx) in enumerate(zip(marks, boxes)):
        label = str(mk.get("label", ""))
        if not label:
            continue
        tw, th, font = tag_size(label, style, s, fonts)
        pos = mk.get("pos", "corner" if style == "dot" else "tl")
        x, y, moved = place(pos, bx, tw, th, out.size, s)
        if moved:
            notes.append(f"{where}.marks[{i}]: '{pos}' 자리가 그림 밖이라 태그를 {moved}로 옮겼습니다. 원본 글자를 가리지 않는지 확인해 주세요.")
        rect = (x, y, x + tw - 1, y + th - 1)
        shadow = Image.new("L", out.size, 0)
        dy = round(CSS["shadow_y"] * s)
        sd = ImageDraw.Draw(shadow)
        if style == "dot":
            sd.ellipse((x, y + dy, x + tw - 1, y + th - 1 + dy), fill=255)
        else:
            sd.rounded_rectangle((x, y + dy, x + tw - 1, y + th - 1 + dy), radius=CSS["tag_radius"] * s, fill=255)
        shadow = shadow.filter(ImageFilter.GaussianBlur(CSS["shadow_blur"] * s)).point(lambda v: int(v * 0.22))
        sl = Image.new("RGBA", out.size, (0, 0, 0, 0))
        sl.putalpha(shadow)
        out = Image.alpha_composite(out, sl)
        d = ImageDraw.Draw(out)
        if style == "dot":
            d.ellipse(rect, fill=PRIMARY + (255,))
        else:
            d.rounded_rectangle(rect, radius=CSS["tag_radius"] * s, fill=PRIMARY + (255,))
        l, t, r, b = d.textbbox((0, 0), label, font=font)
        tx = x + (tw - (r - l)) / 2 - l   # 실제 글자 영역 기준 가로 정중앙
        ty = y + (th - (b - t)) / 2 - t   # 세로 정중앙
        d.text((tx, ty), label, font=font, fill=(255, 255, 255, 255))
    return out.convert("RGB"), notes


def check_numbers(figures):
    """같은 group 안에서 태그 번호가 1부터 이어지는지 본다."""
    notes, seen = [], {}
    for i, f in enumerate(figures):
        grp = str(f.get("group", ""))
        for j, mk in enumerate(f.get("marks", [])):
            m = re.match(r"\s*(\d+)", str(mk.get("label", "")))
            if not m:
                continue
            want = seen.get(grp, 0) + 1
            if int(m.group(1)) != want:
                notes.append(f"figures[{i}].marks[{j}]: 번호가 {m.group(1)}입니다. 이 절차에서는 {want}이어야 합니다"
                             " (다른 절차면 figure에 group을 따로 적어 1부터 셉니다).")
            seen[grp] = int(m.group(1))
    return notes


def run(spec_path, check=False, font=None):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    base = Path(spec_path).resolve().parent
    if not isinstance(spec, dict) or not isinstance(spec.get("figures"), list):
        raise MarkError("marks.json은 {\"figures\": [ ... ]} 형태여야 합니다")
    extra = set(spec) - {"figures", "font", "_comment"}
    if extra:
        raise MarkError(f"알 수 없는 항목 {sorted(extra)}")
    fonts = Fonts(font or (base / spec["font"] if spec.get("font") else None))
    notes = check_numbers(spec["figures"])
    made = []
    for i, fig in enumerate(spec["figures"]):
        where = f"figures[{i}]"
        if not isinstance(fig, dict) or not fig.get("out"):
            raise MarkError(f"{where}: out(결과 그림 경로)이 필요합니다")
        src, out = (base / fig.get("src", "")).resolve(), (base / fig["out"]).resolve()
        if src == out:
            raise MarkError(f"{where}: out이 원본과 같습니다. 원본은 덮어쓰지 않으니 다른 이름을 써 주세요.")
        if out.suffix.lower() not in (".png", ".webp", ".jpg", ".jpeg"):
            raise MarkError(f"{where}: out은 .webp · .png · .jpg 중 하나여야 합니다")
        img, n = render(fig, base, fonts, where)
        notes += n
        if not check:
            out.parent.mkdir(parents=True, exist_ok=True)
            kind = {".png": "PNG", ".webp": "WEBP"}.get(out.suffix.lower(), "JPEG")
            opts = {"quality": 90, "method": 6} if kind == "WEBP" else ({"quality": 92} if kind == "JPEG" else {})
            img.save(out, kind, **opts)  # 촬영 정보 없이 새로 저장
            made.append(out)
    return made, notes


def main():
    ap = argparse.ArgumentParser(description="화면 캡처의 받은 표시를 지우고 나은 방식으로 다시 표시")
    ap.add_argument("spec", type=Path, help="marks.json 경로")
    ap.add_argument("--check", action="store_true", help="검사만 하고 그림을 만들지 않음")
    ap.add_argument("--font", type=Path, help="한글 글꼴 파일(.ttf/.ttc/.otf). 기본: 운영체제 글꼴")
    a = ap.parse_args()
    if Image is None:
        sys.exit("오류: Pillow가 필요합니다. `pip install pillow` 후 다시 실행해 주세요.")
    try:
        made, notes = run(a.spec, a.check, a.font)
    except json.JSONDecodeError as e:
        sys.exit(f"오류: marks.json 문법 오류 — {e}")
    except (MarkError, OSError) as e:
        sys.exit(f"오류: {e}")
    for n in notes:
        print(f"주의: {n}", file=sys.stderr)
    if a.check:
        print(f"검사 통과 (주의 {len(notes)}건)")
    for p in made:
        print(f"완성: {p}")


if __name__ == "__main__":
    main()

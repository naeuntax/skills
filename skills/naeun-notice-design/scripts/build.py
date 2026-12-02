#!/usr/bin/env python3
"""안내문 빌더: content.json → 한 파일짜리 HTML.

    python3 build.py content.json                 # content.json 옆에 <이름>.html 생성
    python3 build.py content.json -o 안내문.html
    python3 build.py content.json --check         # 검사만 하고 파일은 만들지 않음

표준 라이브러리만 사용합니다. Pillow가 있으면 큰 사진을 자동으로 줄여 WebP로 넣습니다.
디자인(assets/base.css, assets/base.js)은 고정이고, 이 스크립트는 내용만 끼워 넣습니다.
스키마는 references/content-schema.md 를 보세요.
"""
import argparse
import base64
import html
import io
import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
MAX_IMG_WIDTH = 2048
BIG_IMAGE = 600_000  # 이보다 큰 이미지는 다시 압축을 시도

ICON = {
    "arrow": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "clip": '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
    "ok": '<path d="M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20z"/><path d="m9 12 2 2 4-4"/>',
    "cond": '<path d="M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20z"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
    "no": '<path d="M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20z"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "info": '<path d="M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20z"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "chevron": '<path d="m9 18 6-6-6-6"/>',
    "zoom": '<path d="M11 3a8 8 0 1 0 0 16a8 8 0 1 0 0-16z"/><path d="M21 21l-4.35-4.35"/><path d="M11 8v6"/><path d="M8 11h6"/>',
}

SECTION_BLOCKS = {"table", "appendix", "steps", "paras", "p", "lead", "example", "note",
                  "list", "path", "links", "figure", "gallery", "grid"}
INNER_BLOCKS = {"p", "links", "note", "path", "list", "figure", "gallery", "grid", "table"}


class ContentError(Exception):
    pass


warnings = []


def warn(where, msg):
    warnings.append(f"{where}: {msg}")


def icon(name):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICON[name]}</svg>'


def esc(s):
    return html.escape(str(s), quote=True).replace("\u00a0", "&#160;")


# ───────────────────────── 본문 표기 ─────────────────────────
# **굵게**   [[화면 버튼 이름]]   [링크 글자](주소)   줄바꿈(\n) = PC에서만 줄바꿈
TOKEN = re.compile(
    r"\[\[(?P<ui>.+?)\]\](?P<josa>[가-힣]*)"
    r"|\*\*(?P<b>(?:.|\n)+?)\*\*"
    r"|\[(?P<lt>[^\]\n]+?)\]\((?P<lh>(?:[^()\s]|\([^()\s]*\))+)\)"
    r"|(?P<br>[ \t]*\n[ \t]*)"
)
SENT_END = re.compile(r"(?<=[^\s\u00a0]) (?=[^\s\u00a0\[\]()*]{1,6}[.?!](?:[\s\u00a0\"'”’)]|$))")
DATE = re.compile(r"(\d+월) (?=\d+일)")
SAFE_HREF = re.compile(r"^(https?://|mailto:|tel:|#)", re.I)


def glue(text):
    """문장 끝 두 어절과 'N월 N일'을 줄바꿈되지 않게 붙입니다."""
    text = SENT_END.sub("\u00a0", text)
    return DATE.sub("\\1\u00a0", text)


def link(label_html, href, cls=None, where="link"):
    if not SAFE_HREF.match(href):
        raise ContentError(f"{where}: 링크 주소는 https://, mailto:, tel:, # 로 시작해야 합니다 → {href!r}")
    ext = ' target="_blank" rel="noopener"' if href.lower().startswith("http") else ""
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{esc(href)}"{ext}>{label_html}</a>'


def rich(text, where="text", auto=True):
    if not isinstance(text, str):
        raise ContentError(f"{where}: 글자(문자열)가 와야 합니다 → {text!r}")
    text = text.strip()
    if auto:
        text = glue(text)
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        out.append(esc(text[pos:m.start()]))
        pos = m.end()
        if m.group("ui") is not None:
            ui = f'<strong class="ui">{esc(m.group("ui"))}</strong>'
            josa = m.group("josa")
            out.append(f'<span class="nw">{ui}{esc(josa)}</span>' if josa else ui)
        elif m.group("b") is not None:
            out.append(f'<strong>{rich(m.group("b"), where, False)}</strong>')
        elif m.group("lt") is not None:
            out.append(link(esc(m.group("lt")), m.group("lh"), where=where))
        else:
            out.append(' <br class="pc">')
    out.append(esc(text[pos:]))
    return "".join(out)


def plain(text):
    """표기를 걷어낸 순수 글자 (title, aria-label 용)."""
    text = re.sub(r"\[\[(.+?)\]\]", r"\1", str(text))
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\[([^\]\n]+?)\]\((?:[^()\s]|\([^()\s]*\))+\)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def as_list(v, where):
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, list):
        return v
    raise ContentError(f"{where}: 문자열 또는 목록이 와야 합니다")


def need(d, key, where):
    if not isinstance(d, dict):
        raise ContentError(f"{where}: {{...}} 형태가 와야 합니다")
    if key not in d or d[key] in (None, "", []):
        raise ContentError(f"{where}: '{key}' 항목이 필요합니다")
    return d[key]


def need_list(d, key, where, of=None):
    v = need(d, key, where)
    if not isinstance(v, list):
        raise ContentError(f"{where}: '{key}'는 [ ... ] 목록이어야 합니다")
    if of:
        for i, x in enumerate(v):
            if not isinstance(x, of):
                kind = "{...} 형태" if of is dict else "문자열"
                raise ContentError(f"{where}.{key}[{i}]: {kind}가 와야 합니다 → {x!r}")
    return v


def known(d, allowed, where):
    extra = set(d) - set(allowed)
    if extra:
        raise ContentError(f"{where}: 알 수 없는 항목 {sorted(extra)} (쓸 수 있는 항목: {sorted(allowed)})")


# ───────────────────────── 이미지 ─────────────────────────
def image_size(data):
    """PNG/GIF/JPEG/WebP 머리글에서 (mime, 너비, 높이)를 읽습니다."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return "image/png", w, h
    if data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
        return "image/gif", w, h
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return "image/jpeg", w, h
            i += 2 + seg
        return "image/jpeg", None, None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return "image/webp", w, h
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return "image/webp", w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            b = int.from_bytes(data[21:25], "little")
            return "image/webp", (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        return "image/webp", None, None
    return None, None, None


def exif_orientation(data):
    """JPEG의 EXIF 방향값(1~8). 없으면 1."""
    i = data.find(b"Exif\x00\x00", 0, 262144)
    if i < 0:
        return 1
    t = data[i + 6:i + 6 + 65536]
    if len(t) < 14 or t[:2] not in (b"II", b"MM"):
        return 1
    e = "<" if t[:2] == b"II" else ">"
    try:
        off = struct.unpack(e + "I", t[4:8])[0]
        n = struct.unpack(e + "H", t[off:off + 2])[0]
        for k in range(n):
            ent = t[off + 2 + 12 * k:off + 14 + 12 * k]
            if struct.unpack(e + "H", ent[:2])[0] == 0x0112:
                v = struct.unpack(e + "H", ent[8:10])[0]
                return v if 1 <= v <= 8 else 1
    except struct.error:
        pass
    return 1


def strip_metadata(mime, data):
    """촬영 정보(EXIF·XMP·IPTC·주석)를 화질 손실 없이 떼어 냅니다. 그림 자체는 건드리지 않습니다."""
    try:
        if mime == "image/jpeg":
            out, i = [data[:2]], 2
            while i + 4 <= len(data) and data[i] == 0xFF:
                marker = data[i + 1]
                if marker == 0xDA:  # 그림 데이터 시작
                    break
                seg = struct.unpack(">H", data[i + 2:i + 4])[0]
                if marker not in (0xE1, 0xED, 0xFE):  # APP1(EXIF·XMP), APP13(IPTC), 주석
                    out.append(data[i:i + 2 + seg])
                i += 2 + seg
            out.append(data[i:])
            return b"".join(out)
        if mime == "image/png":
            out, i = [data[:8]], 8
            while i + 12 <= len(data):
                n = struct.unpack(">I", data[i:i + 4])[0]
                if data[i + 4:i + 8] not in (b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"):
                    out.append(data[i:i + 12 + n])
                i += 12 + n
            return b"".join(out)
        if mime == "image/webp" and data[12:16] == b"VP8X":
            out, i = [], 12
            while i + 8 <= len(data):
                n = struct.unpack("<I", data[i + 4:i + 8])[0]
                end = i + 8 + n + (n & 1)
                chunk = data[i:end]
                if chunk[:4] == b"VP8X":
                    chunk = chunk[:8] + bytes([chunk[8] & ~0x0C]) + chunk[9:]  # EXIF·XMP 표시 끔
                if chunk[:4] not in (b"EXIF", b"XMP "):
                    out.append(chunk)
                i = end
            body = b"WEBP" + b"".join(out)
            return b"RIFF" + struct.pack("<I", len(body)) + body
    except struct.error:
        pass
    return data


def looks_complete(mime, data):
    if mime == "image/png":
        return data[-12:-4] == b"\x00\x00\x00\x00IEND"
    if mime == "image/jpeg":
        return b"\xff\xd9" in data[-64:]
    if mime == "image/gif":
        return data.rstrip(b"\x00")[-1:] == b";"
    if mime == "image/webp":
        return len(data) >= struct.unpack("<I", data[4:8])[0] + 8
    return False


def load_image(path, where):
    """(mime, bytes, 너비, 높이). 크거나, 촬영 정보가 있거나, 브라우저가 못 읽는 형식이면 변환합니다."""
    if not path.is_file():
        raise ContentError(f"{where}: 이미지 파일이 없습니다 → {path}")
    data = path.read_bytes()
    mime, w, h = image_size(data)
    if mime and not (w and h and looks_complete(mime, data)):
        raise ContentError(f"{where}: 이미지 파일이 손상되었습니다 → {path.name}")
    turned = mime == "image/jpeg" and exif_orientation(data) != 1
    if mime and not turned:
        data = strip_metadata(mime, data)
    if mime and w <= MAX_IMG_WIDTH and len(data) <= BIG_IMAGE and not turned:
        return mime, data, w, h
    problem = None
    try:
        from PIL import Image, ImageOps  # noqa: PLC0415
        try:
            import pillow_heif  # noqa: PLC0415
            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        try:
            im = Image.open(io.BytesIO(data))
            if getattr(im, "is_animated", False):
                if len(data) > 1_500_000:
                    warn(where, f"{path.name}: 움직이는 그림이라 줄이지 않고 그대로 넣었습니다({len(data) // 1024}KB).")
                return mime, data, w, h
            im = ImageOps.exif_transpose(im)
            if im.width > MAX_IMG_WIDTH:
                im = im.resize((MAX_IMG_WIDTH, round(im.height * MAX_IMG_WIDTH / im.width)), Image.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
            buf = io.BytesIO()
            im.save(buf, "WEBP", quality=82, method=6)
            if mime and not turned and w <= MAX_IMG_WIDTH and buf.tell() >= len(data):
                return mime, data, w, h  # 다시 압축해도 이득이 없으면 원본 유지
            return "image/webp", buf.getvalue(), im.width, im.height
        except Exception as e:  # Pillow가 못 여는 형식(HEIC 등)은 아래 방법으로 넘어감
            problem = e
    except ImportError:
        pass
    oversized = not mime or w > MAX_IMG_WIDTH or len(data) > BIG_IMAGE
    if sys.platform == "darwin" and oversized:  # macOS 기본 도구로 변환 (HEIC 포함, 방향 반영, 촬영 정보는 방향만 남음)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.jpg"
            cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82"]
            if not mime or max(w, h) > MAX_IMG_WIDTH:
                cmd += ["-Z", str(MAX_IMG_WIDTH)]
            r = subprocess.run(cmd + [str(path), "--out", str(out)], capture_output=True)
            if r.returncode == 0 and out.is_file():
                d2 = out.read_bytes()
                m2, w2, h2 = image_size(d2)
                if m2 and w2 and (not mime or len(d2) < len(data)):
                    o2 = exif_orientation(d2)
                    if o2 == 1:
                        return m2, strip_metadata(m2, d2), w2, h2
                    warn(where, f"{path.name}: 회전된 사진이라 촬영 정보(위치·기기 등)를 지우지 못했습니다. `pip install pillow` 후 다시 만들어 주세요.")
                    return (m2, d2, h2, w2) if o2 >= 5 else (m2, d2, w2, h2)
    if not mime:
        hint = f" ({problem})" if problem else ""
        raise ContentError(f"{where}: 지원하지 않는 이미지 형식입니다 → {path.name}{hint} "
                           "(PNG·JPG·WebP·GIF로 바꾸거나 `pip install pillow pillow-heif` 후 다시 실행)")
    if turned:  # 돌려서 다시 저장할 도구가 없음: 방향 정보를 남겨 브라우저가 바로 세우게 함
        if exif_orientation(data) >= 5:
            w, h = h, w
        warn(where, f"{path.name}: 회전된 사진이라 촬영 정보(위치·기기 등)를 지우지 못했습니다. `pip install pillow` 후 다시 만들어 주세요.")
    if len(data) > 1_500_000:
        warn(where, f"{path.name} 용량이 큽니다({len(data) // 1024}KB). Pillow를 설치하면 자동으로 줄입니다.")
    return mime, data, w, h


def data_uri(mime, data):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


# ───────────────────────── 블록 ─────────────────────────
class Builder:
    def __init__(self, base_dir):
        self.base = base_dir
        self.ids = set()
        self.step_no_digits = set()
        self.step_blocks = 0
        self.apx = 0

    def uid(self, want, where):
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", want):
            raise ContentError(f"{where}: id는 영문자로 시작하는 영문·숫자·-·_ 만 쓸 수 있습니다 → {want!r}")
        if want in self.ids:
            raise ContentError(f"{where}: id '{want}'가 중복됩니다")
        self.ids.add(want)
        return want

    # 문단류
    def paragraphs(self, v, where):
        return "".join(f"<p>{rich(t, where)}</p>" for t in as_list(v, where))

    def b_p(self, b, where):
        return f'<p>{rich(need(b, "text", where), where)}</p>'

    def b_paras(self, b, where):
        return f'<div class="paras">{self.paragraphs(need(b, "items", where), where)}</div>'

    def b_lead(self, b, where):
        return f'<p class="lead">{rich(need(b, "text", where), where)}</p>'

    def b_note(self, b, where):
        return f'<p class="note">{icon("info")}<span>{rich(need(b, "text", where), where)}</span></p>'

    def b_list(self, b, where):
        items = "".join(f"<li>{rich(t, where)}</li>" for t in as_list(need(b, "items", where), where))
        return f'<ul class="entries">{items}</ul>'

    def b_path(self, b, where):
        chips = [f'<span class="chip">{esc(t)}</span>' for t in as_list(need(b, "items", where), where)]
        return f'<p class="path">{icon("chevron").join(chips)}</p>'

    def b_links(self, b, where):
        out = []
        for i, l in enumerate(need_list(b, "items", where, dict)):
            w = f"{where}.items[{i}]"
            out.append(link(esc(need(l, "label", w)) + icon("arrow"), need(l, "href", w), "link-btn", w))
        return f'<div class="links">{"".join(out)}</div>'

    # 표
    def b_table(self, b, where):
        rows = []
        for i, r in enumerate(need_list(b, "rows", where, dict)):
            w = f"{where}.rows[{i}]"
            term = need(r, "term", w)
            if len(term) > 12:
                warn(w, f"항목명 '{term}'이 깁니다(12자 이하 권장). PC에서 두 줄로 넘어갑니다.")
            rows.append(f'<div><dt class="t-subtitle">{esc(term)}</dt>'
                        f'<dd>{self.paragraphs(need(r, "body", w), w)}</dd></div>')
        return f'<dl class="table">{"".join(rows)}</dl>'

    def b_appendix(self, b, where):
        self.apx += 1
        aid = self.uid(b.get("id") or f"box{self.apx}", where)
        self.uid(f"{aid}-heading", where)
        ic = b.get("icon", "clip")
        if ic not in ("clip", "info"):
            raise ContentError(f"{where}: icon은 clip 또는 info 입니다")
        rows = []
        for i, r in enumerate(need_list(b, "rows", where, dict)):
            w = f"{where}.rows[{i}]"
            st = r.get("status")
            if st not in (None, "ok", "cond", "no"):
                raise ContentError(f"{w}: status는 ok(가능) · cond(조건부) · no(불가) 중 하나입니다")
            cls = f"t-strong {st}" if st else "t-strong"
            rows.append(f'<div><dt class="{cls}">{icon(st) if st else ""}{esc(need(r, "term", w))}</dt>'
                        f'<dd>{rich(need(r, "body", w), w)}</dd></div>')
        return (f'<div id="{aid}" class="appendix" role="group" aria-labelledby="{aid}-heading">'
                f'<h3 id="{aid}-heading" class="t-strong">{icon(ic)}{esc(need(b, "title", where))}</h3>'
                f'<dl class="t-body">{"".join(rows)}</dl></div>')

    def b_grid(self, b, where):
        cols = need_list(b, "columns", where, (str, dict))
        aligns, head = [], []
        for c in cols:
            c = {"label": c} if isinstance(c, str) else c
            num = c.get("align") == "right"
            aligns.append(num)
            cls = ' class="num"' if num else ""
            head.append(f'<th scope="col"{cls}>{esc(need(c, "label", where))}</th>')
        if len(cols) > 5:
            warn(where, f"열이 {len(cols)}개입니다. 5개 이하로 줄이거나 table(항목·내용)로 바꾸는 편이 읽기 쉽습니다.")
        body = []
        for i, r in enumerate(need_list(b, "rows", where)):
            if not isinstance(r, list) or len(r) != len(cols):
                raise ContentError(f"{where}.rows[{i}]: 칸 수가 열 수({len(cols)})와 같아야 합니다")
            tds = []
            for j, cell in enumerate(r):
                c = ' class="num"' if aligns[j] else ""
                tag = 'th scope="row"' if j == 0 and b.get("rowHeader", True) and not aligns[j] else "td"
                tds.append(f"<{tag}{c}>{rich(str(cell), where)}</{tag.split()[0]}>")
            body.append(f"<tr>{''.join(tds)}</tr>")
        cap = f"<caption>{rich(b['caption'], where)}</caption>" if b.get("caption") else ""
        return (f'<div class="grid" tabindex="0" role="region" aria-label="{esc(plain(b.get("caption") or "표"))}">'
                f'<table>{cap}<thead><tr>{"".join(head)}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')

    # 그림
    def figure(self, f, where):
        known(f, {"type", "src", "alt", "caption", "size", "crop"}, where)
        mime, data, w, h = load_image(self.base / need(f, "src", where), where)
        caption = need(f, "caption", where)
        alt = f.get("alt")
        if not alt:
            warn(where, "alt(그림 설명)가 없어 caption을 대신 썼습니다. 화면에 무엇이 보이는지 한 문장으로 적어 주세요.")
            alt = caption
        size = f.get("size", "auto")
        if size not in ("auto", "full", "narrow"):
            raise ContentError(f"{where}: size는 auto · full · narrow 중 하나입니다")
        narrow = size == "narrow" or (size == "auto" and w and h and h > w)
        dims = f' width="{w}" height="{h}"' if w and h else ""
        btn = "open-image photo" if f.get("crop") else "open-image"
        return (f'<figure class="shot{" narrow" if narrow else ""}">'
                f'<button type="button" class="{btn}" aria-haspopup="dialog" aria-label="{esc(plain(caption))} 크게 보기">'
                f'<img src="{data_uri(mime, data)}" alt="{esc(alt)}"{dims} loading="lazy"></button>'
                f'<figcaption><span>{esc(caption)}</span>'
                f'<span class="zoom" aria-hidden="true">{icon("zoom")}크게 보기</span></figcaption></figure>')

    def b_figure(self, b, where):
        return self.figure(b, where)

    def b_gallery(self, b, where):
        items = need_list(b, "items", where, dict)
        figs = [self.figure({**f, "size": "full", "crop": b.get("crop", True)}, f"{where}.items[{i}]")
                for i, f in enumerate(items)]
        return f'<div class="shots">{"".join(figs)}</div>'

    # 묶음
    def b_example(self, b, where):
        return f'<div class="example">{self.blocks(need_list(b, "blocks", where), where, INNER_BLOCKS)}</div>'

    def b_steps(self, b, where):
        self.step_blocks += 1
        prefix = "step" if self.step_blocks == 1 else f"step{self.step_blocks}-"
        out = []
        for i, s in enumerate(need_list(b, "items", where, dict), 1):
            w = f"{where}.items[{i - 1}]"
            if not isinstance(s.get("blocks", []), list):
                raise ContentError(f"{w}: 'blocks'는 [ ... ] 목록이어야 합니다")
            sid = self.uid(s.get("id") or f"{prefix}{i}", w)
            self.step_no_digits.update(str(i))
            body = self.blocks(s.get("blocks", []), w, INNER_BLOCKS)
            out.append(f'<li class="step" id="{sid}"><div class="rail"><span class="step-num" aria-hidden="true">{i}</span></div>'
                       f'<div class="step-body"><h3 class="t-section">{esc(need(s, "title", w))}</h3>{body}</div></li>')
        return f'<ol class="steps">{"".join(out)}</ol>'

    def one(self, b, w, allowed):
        if not isinstance(b, dict):
            raise ContentError(f"{w}: 블록은 문자열(문단) 또는 {{\"type\": ...}} 형태여야 합니다 → {b!r}")
        t = need(b, "type", w)
        if t not in allowed:
            if t in SECTION_BLOCKS:
                raise ContentError(f"{w}: 이 자리에는 '{t}' 블록을 쓸 수 없습니다 (쓸 수 있는 블록: {sorted(allowed)})")
            raise ContentError(f"{w}: '{t}'라는 블록은 없습니다 (쓸 수 있는 블록: {sorted(allowed)})")
        return getattr(self, f"b_{t}")(b, f"{w}({t})")

    def blocks(self, items, where, allowed):
        if not isinstance(items, list):
            raise ContentError(f"{where}: 'blocks'는 [ ... ] 목록이어야 합니다")
        out = []
        for i, b in enumerate(items):
            w = f"{where}.blocks[{i}]"
            if isinstance(b, str):  # 글자만 쓰면 문단
                b = {"type": "p", "text": b}
            out.append(self.one(b, w, allowed))
        return "\n".join(out)

    def section_blocks(self, items, where):
        """구역 바로 아래의 연속된 문단은 원본처럼 한 묶음(.paras)으로 넣습니다."""
        if not isinstance(items, list):
            raise ContentError(f"{where}: 'blocks'는 [ ... ] 목록이어야 합니다")
        out, run = [], []

        def flush():
            if run:
                out.append(f'<div class="paras">{"".join(run)}</div>')
                run.clear()
        for i, b in enumerate(items):
            w = f"{where}.blocks[{i}]"
            if isinstance(b, str):
                b = {"type": "p", "text": b}
            if isinstance(b, dict) and b.get("type") == "p":
                run.append(self.b_p(b, f"{w}(p)"))
            else:
                flush()
                out.append(self.one(b, w, SECTION_BLOCKS))
        flush()
        return "\n".join(out)


# ───────────────────────── 문서 ─────────────────────────
def load_org(content, base_dir):
    org = content.get("org", "naeun")
    if isinstance(org, str):
        p = ASSETS / "orgs" / f"{org}.json"
        if not p.is_file():
            have = sorted(x.stem for x in (ASSETS / "orgs").glob("*.json"))
            raise ContentError(f"org: '{org}' 프로필이 없습니다 (있는 프로필: {have})")
        return json.loads(p.read_text(encoding="utf-8")), p.parent
    need(org, "name", "org")
    return org, base_dir


def build(content, base_dir):
    known(content, {"org", "lang", "docKind", "meta", "cover", "sections", "footer", "$schema", "_comment"}, "content")
    bd = Builder(base_dir)
    org, org_dir = load_org(content, base_dir)
    kind = content.get("docKind", "안내문")
    if not isinstance(content, dict):
        raise ContentError("content.json의 최상위는 {...} 형태여야 합니다")
    cover = need(content, "cover", "content")
    if not isinstance(cover, dict):
        raise ContentError("cover: {...} 형태가 와야 합니다")
    known(cover, {"title", "scope", "intro", "cta"}, "cover")
    sections = need_list(content, "sections", "content", dict)
    footer = content.get("footer") or {}
    if not isinstance(footer, dict):
        raise ContentError("footer: {...} 형태가 와야 합니다")
    bd.ids.update({"top", "contact", "viewer", "viewer-title", "viewer-img", "viewer-close", "print", "sources-title"})

    # 표지
    title_lines = as_list(need(cover, "title", "cover"), "cover.title")
    for t in title_lines:
        if len(t) > 12:
            warn("cover.title", f"제목 줄 '{t}'이 깁니다(줄당 12자 이하 권장). 줄을 나누어 주세요.")
    if len(title_lines) > 3:
        warn("cover.title", "제목이 3줄을 넘습니다. 2줄 이하가 가장 보기 좋습니다.")
    scope = as_list(cover.get("scope"), "cover.scope")
    scope_html = ""
    if scope:
        rule = '<span class="rule" aria-hidden="true"></span>'
        scope_html = f'<p class="scope t-strong">{rule.join(f"<span>{esc(s)}</span>" for s in scope)}</p>'
    intro = as_list(cover.get("intro"), "cover.intro")
    intro_html = ""
    if intro:
        spans = " ".join("<span>" + rich(t, "cover.intro") + "</span>" for t in intro)
        intro_html = f'<p class="intro">{spans}</p>'
    cta_html = ""
    if cover.get("cta"):
        c = cover["cta"]
        cta_html = f'<p class="cta">{link(esc(need(c, "label", "cover.cta")) + icon("arrow"), need(c, "href", "cover.cta"), "btn-primary", "cover.cta")}</p>'
    cover_html = (f'<div class="cover"><div class="wrap">\n  {scope_html}\n'
                  f'  <h1 class="cover-title">{" ".join(f"<span>{esc(t)}</span>" for t in title_lines)}</h1>\n'
                  f'  {intro_html}\n  {cta_html}\n</div></div>')

    # 구역
    sec_ids = [bd.uid(s.get("id") or f"s{i}", f"sections[{i - 1}]") for i, s in enumerate(sections, 1)]
    sec_html, nav = [], []
    for i, (s, sid) in enumerate(zip(sections, sec_ids), 1):
        w = f"sections[{i - 1}]"
        known(s, {"id", "title", "navTitle", "blocks", "pageBreak"}, w)
        title = need(s, "title", w)
        if len(title) > 16:
            warn(w, f"구역 제목 '{title}'이 깁니다(16자 이하 권장).")
        num = f"{i:02d}"
        body = bd.section_blocks(need(s, "blocks", w), w)
        cls = [c for c, on in (("has-steps", 'class="steps"' in body), ("pb", s.get("pageBreak"))) if on]
        cls_attr = f' class="{" ".join(cls)}"' if cls else ""
        sec_html.append(
            f'<section id="{sid}"{cls_attr}>\n'
            f'  <h2 class="sec-head"><span class="num t-section" aria-hidden="true">{num}</span>'
            f'<span class="t-display">{esc(title)}</span><span class="rule" aria-hidden="true"></span></h2>\n'
            f'{body}\n</section>')
        nav.append(f'<li><a href="#{sid}"><span class="n" aria-hidden="true">{num}</span>{esc(s.get("navTitle") or title)}</a></li>')
    nav_html = ""
    if len(sections) >= 2:
        n = len(sections)
        cols = n if n <= 4 else (3 if n in (5, 6, 9) else 4)
        nav_html = (f'<nav class="wrap" aria-label="{esc(kind)} 목차">\n'
                    f'  <ol class="index" style="--cols:{cols};--mcols:{min(cols, 2)}">\n    '
                    + "\n    ".join(nav) + "\n  </ol>\n</nav>")

    # 머리글 · 푸터
    known(footer, {"contactLabel", "phone", "email", "lines", "sources", "sourcesTitle"}, "footer")
    name = org["name"]
    logo_html = f'<span class="name t-subtitle">{esc(name)}</span>'
    if org.get("logo"):
        mime, data, lw, lh = load_image(org_dir / org["logo"], "org.logo")
        if org.get("logoSize"):
            size = org["logoSize"]
            if not (isinstance(size, list) and len(size) == 2 and all(type(n) is int and n > 0 for n in size)):
                raise ContentError("org.logoSize: [너비, 높이] 양의 정수 두 개여야 합니다")
            lw, lh = size
        logo_html = f'<img width="{lw}" height="{lh}" src="{data_uri(mime, data)}" alt="{esc(name)}">'
    fav_html = ""
    if org.get("favicon"):
        mime, data, _, _ = load_image(org_dir / org["favicon"], "org.favicon")
        fav_html = f'<link rel="icon" href="{data_uri(mime, data)}">\n'
    label = footer.get("contactLabel", org.get("contactLabel", "문의"))
    phone = footer.get("phone", org.get("phone"))
    email = footer.get("email", org.get("email"))
    contacts = [f"<span>{esc(label)}</span>"]
    if phone:
        contacts.append(f'<a href="tel:{re.sub(r"[^0-9+]", "", phone)}">{esc(phone)}</a>')
    if email:
        contacts.append(f'<a href="mailto:{esc(email)}">{esc(email)}</a>')
    lines = "".join(f"\n  <p>{esc(t)}</p>" for t in footer.get("lines", org.get("lines", [])))
    sources_html = ""
    if footer.get("sources"):
        lis = "".join(f'\n      <li>{link(esc(need(s, "label", "footer.sources")), need(s, "href", "footer.sources"), where="footer.sources")}</li>'
                      for s in need_list(footer, "sources", "footer", dict))
        sources_html = (f'\n  <nav class="sources" aria-labelledby="sources-title">\n'
                        f'    <p id="sources-title" class="t-strong">{esc(footer.get("sourcesTitle", "관련 자료"))}</p>\n'
                        f'    <ul>{lis}\n    </ul>\n  </nav>')
    contact_line = f'\n  <p class="contacts">{"".join(contacts)}</p>' if len(contacts) > 1 else ""

    meta = content.get("meta", {})
    page_title = meta.get("title") or f'{" ".join(title_lines)} | {name}'
    desc = meta.get("description") or plain(" ".join(intro)) or page_title
    digits = "".join(sorted(bd.step_no_digits))
    hahmlet = (f'<link href="https://fonts.googleapis.com/css2?family=Hahmlet:wght@400&text={digits}&display=swap" rel="stylesheet">\n'
               if digits else "")
    css = (ASSETS / "base.css").read_text(encoding="utf-8")
    js = (ASSETS / "base.js").read_text(encoding="utf-8")

    page = f'''<!doctype html>
<html lang="{esc(content.get("lang", "ko"))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{esc(desc)}">
<title>{esc(page_title)}</title>
{fav_html}<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600&display=swap" rel="stylesheet">
{hahmlet}<style>
{css}</style>
</head>
<body id="top">
<a class="skip" href="#{sec_ids[0]}">본문으로 이동</a>

<header class="letterhead"><div class="wrap">
  <a href="#top" aria-label="{esc(kind)} 처음으로">{logo_html}</a>
  <div class="tools"><a href="#contact">{esc(label)}</a><span class="bar" aria-hidden="true"></span><button type="button" id="print">인쇄</button></div>
</div></header>

<main>
{cover_html}

{nav_html}

<div class="wrap document">

{chr(10).join(chr(10) + s for s in sec_html).strip()}

</div>
</main>

<footer id="contact" class="footer"><div class="wrap">
  <p class="name">{esc(name)}</p>{contact_line}{lines}{sources_html}
</div></footer>

<dialog class="viewer" id="viewer" aria-labelledby="viewer-title">
  <div class="viewer-bar"><span id="viewer-title"></span><button type="button" id="viewer-close">닫기</button></div>
  <img id="viewer-img" alt="">
</dialog>

<script>
{js}</script>
</body>
</html>
'''
    # 문서 안 링크가 실제로 있는 곳을 가리키는지, id가 겹치지 않는지 최종 결과에서 확인
    body = page[page.index("<body"):page.index("<script>")]
    ids = re.findall(r'\sid="([^"]+)"', body)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise ContentError(f"id가 겹칩니다: {dup}. 구역·단계·상자의 id를 서로 다르게 지어 주세요.")
    hidden = {"viewer", "viewer-title", "viewer-img", "viewer-close", "print", "sources-title"}
    for target in sorted(set(re.findall(r'href="#([^"]+)"', body))):
        if target not in ids:
            raise ContentError(f"문서 안 링크 '#{target}'가 가리키는 곳이 없습니다 (있는 id: {sorted(set(ids) - hidden)})")
    return page


def main():
    ap = argparse.ArgumentParser(description="content.json → 안내문 HTML (한 파일)")
    ap.add_argument("content", type=Path, help="content.json 경로")
    ap.add_argument("-o", "--out", type=Path, help="결과 HTML 경로 (기본: content.json 옆 같은 이름 .html)")
    ap.add_argument("--check", action="store_true", help="검사만 하고 파일을 만들지 않음")
    a = ap.parse_args()
    try:
        content = json.loads(a.content.read_text(encoding="utf-8"))
        page = build(content, a.content.resolve().parent)
    except json.JSONDecodeError as e:
        sys.exit(f"오류: content.json 문법 오류 — {e}")
    except (ContentError, OSError) as e:
        sys.exit(f"오류: {e}")
    except (AttributeError, TypeError, KeyError, ValueError) as e:
        sys.exit(f"오류: content.json의 형식이 스키마와 다릅니다 — {type(e).__name__}: {e} (references/content-schema.md 참고)")
    for w in warnings:
        print(f"주의: {w}", file=sys.stderr)
    if a.check:
        print(f"검사 통과 (주의 {len(warnings)}건)")
        return
    out = a.out or a.content.with_suffix(".html")
    out.write_text(page, encoding="utf-8")
    print(f"완성: {out.resolve()} ({len(page.encode('utf-8')) // 1024}KB, 주의 {len(warnings)}건)")


if __name__ == "__main__":
    main()

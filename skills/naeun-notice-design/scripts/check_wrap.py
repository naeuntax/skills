#!/usr/bin/env python3
"""줄바꿈·스크롤 검사: 만든 안내문을 PC(1200px)·휴대폰(390px) 너비로 열어 어색한 줄바꿈과 뜻밖의 스크롤을 찾는다.

    python3 check_wrap.py 안내문.html
    python3 check_wrap.py 안내문.html --widths 1200 390 360
    python3 check_wrap.py 안내문.html --web-fonts     # 실제 글꼴(Google Fonts)로 검사. 인터넷 접속

찾는 것
  - 괄호·따옴표 안 줄바꿈: 18자 이하 묶음이 두 줄로 갈림
  - 여는 기호 뒤 줄바꿈: '(' '‘' 가 줄 끝에 홀로 남음
  - 끝 글자 떨어짐: 문단 마지막 줄이 3자 이하
  - 뜻밖의 스크롤: 상자 안에 세로 스크롤이 생김, PC에서 표가 옆으로 밀림, 화면이 옆으로 넘침

이 컴퓨터에 설치된 Chrome·Edge·Chromium을 화면 없이 실행해 실제로 줄이 바뀌는 자리를 잰다.
기본은 인터넷에 접속하지 않으므로 글꼴은 운영체제 기본 글꼴(맑은 고딕 등)로 대신한다.
결과 HTML은 바꾸지 않는다(임시 폴더에 사본을 만들어 정해진 폭의 틀 안에서 열고 지운다).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROBE = r"""
<script>
window.addEventListener('load', async () => {
  try { await document.fonts.ready; } catch (e) {}
  const OPEN = '(‘“「『《〈<', CLOSE = ')’”」』》〉>', MAX = 18;
  const found = [];
  let checked = 0;
  const blocks = document.querySelectorAll('main p, main li, main dd, main dt, main h1, main h2, main h3, main td, main th, main figcaption, main caption, footer p');
  const label = el => {
    const sec = el.closest('section');
    const head = sec ? (sec.querySelector('.sec-head .t-display') || {}).textContent : (el.closest('.cover') ? '표지' : '푸터');
    return head || '';
  };
  const blockOf = new Map();
  const container = node => {
    let el = node.parentElement;
    if (blockOf.has(el)) return blockOf.get(el);
    let b = el;
    while (b && getComputedStyle(b).display.startsWith('inline')) b = b.parentElement;
    blockOf.set(el, b);
    return b;
  };
  const text = ls => ls.map(x => x.c).join('').replace(/\s+/g, ' ').trim();
  const checkRun = (run, where) => {
    if (run.filter(x => x.top !== undefined).length < 2) return;
    const lines = [[]];
    let last = null;
    for (const x of run) {
      if (x.top !== undefined && last && x.top > last.top + last.h * 0.5) lines.push([]);
      lines[lines.length - 1].push(x);
      if (x.top !== undefined) last = x;
    }
    if (lines.length < 2) return;
    const flat = [];
    lines.forEach((ln, li) => ln.forEach(x => flat.push({c: x.c, li})));
    const stack = [];
    flat.forEach((x, k) => {
      if (OPEN.includes(x.c)) stack.push(k);
      else if (CLOSE.includes(x.c) && stack.length && OPEN.indexOf(flat[stack[stack.length - 1]].c) === CLOSE.indexOf(x.c)) {
        const s = stack.pop();
        const inner = flat.slice(s, k + 1).map(y => y.c).join('');
        if (flat[s].li !== x.li && inner.replace(/\s/g, '').length <= MAX)
          found.push({kind: '괄호 안 줄바꿈', where, text: inner});
      }
    });
    for (let li = 0; li < lines.length - 1; li++) {
      const end = text(lines[li]);
      if (end && OPEN.includes(end[end.length - 1]))
        found.push({kind: '여는 기호 뒤 줄바꿈', where, text: end.slice(-12) + ' / ' + text(lines[li + 1]).slice(0, 12)});
    }
    const tail = text(lines[lines.length - 1]);
    if (tail && tail.replace(/[.,!?)’”」』》〉\s]/g, '').length <= 3)
      found.push({kind: '끝 글자 떨어짐', where, text: text(run).slice(-24)});
  };
  for (const el of blocks) {
    if (el.querySelector('p, li, dd, dt, td, th, ul, ol, dl, table')) continue;
    const runs = new Map();  // 같은 줄 흐름(블록 상자) 안의 글자끼리만 비교한다
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const box = container(node);
      if (!runs.has(box)) runs.set(box, []);
      const run = runs.get(box);
      const t = node.textContent;
      for (let i = 0; i < t.length; i++) {
        const c = t[i];
        if (/\s/.test(c)) { run.push({c: ' '}); continue; }
        const r = document.createRange();
        r.setStart(node, i); r.setEnd(node, i + 1);
        const rect = r.getClientRects()[0];
        if (!rect || !rect.width) continue;
        run.push({c, top: rect.top, h: rect.height});
      }
    }
    for (const run of runs.values()) checkRun(run, label(el));
  }
  // 뜻밖의 스크롤: 세로 스크롤 상자는 어디에도 없어야 하고, 옆으로 미는 표는 휴대폰에서만 허용한다
  const pc = window.innerWidth >= 769;
  const root = document.documentElement;
  if (root.scrollWidth > root.clientWidth + 1)
    found.push({kind: '화면이 옆으로 넘침', where: '', text: (root.scrollWidth - root.clientWidth) + 'px'});
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.display === 'none') continue;
    const what = (el.getAttribute('aria-label') || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 24);
    if (/auto|scroll/.test(cs.overflowY) && el.scrollHeight > el.clientHeight + 1)
      found.push({kind: '상자 안 세로 스크롤', where: label(el), text: what});
    if (pc && /auto|scroll/.test(cs.overflowX) && el.scrollWidth > el.clientWidth + 1)
      found.push({kind: 'PC에서 표가 옆으로 밀림', where: label(el), text: what});
  }
  checked = window.innerWidth;
  parent.postMessage(JSON.stringify({width: checked, found}), '*');
});
</script>
"""


def find_browser():
    env = os.environ.get("CHROME")
    if env and Path(env).is_file():
        return env
    cands = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    for c in cands:
        if Path(c).is_file():
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def measure(browser, page, width, tmp):
    """안내문을 정해진 폭의 iframe 안에서 연다(화면 없는 브라우저는 창을 500px보다 좁게 만들지 못한다)."""
    target = tmp / f"page{width}.html"
    target.write_text(page, encoding="utf-8")
    frame = tmp / f"frame{width}.html"
    frame.write_text(
        '<!doctype html><meta charset="utf-8"><body style="margin:0">'
        f'<iframe src="{target.name}" style="border:0;width:{width}px;height:4000px"></iframe>'
        '<script>addEventListener("message", e => { const p = document.createElement("pre");'
        ' p.id = "__wrapcheck"; p.textContent = e.data; document.body.appendChild(p); });</script>',
        encoding="utf-8")
    cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
           "--disable-background-networking", "--disable-component-update", "--disable-extensions",
           "--hide-scrollbars", f"--user-data-dir={tmp / 'profile'}", f"--window-size={max(width, 1200) + 100},4200",
           "--virtual-time-budget=8000", "--dump-dom", frame.as_uri()]
    r = subprocess.run(cmd, capture_output=True, timeout=120)
    dom = r.stdout.decode("utf-8", "replace")
    m = re.search(r'<pre id="__wrapcheck">(.*?)</pre>', dom, re.S)
    if not m:
        raise RuntimeError(f"브라우저 결과를 읽지 못했습니다 (종료 코드 {r.returncode}). "
                           f"{r.stderr.decode('utf-8', 'replace')[-300:]}")
    data = json.loads(html.unescape(m.group(1)))
    if data["width"] != width:
        raise RuntimeError(f"화면 폭을 {width}px로 맞추지 못했습니다(실제 {data['width']}px)")
    return data["found"]


def main():
    ap = argparse.ArgumentParser(description="안내문 HTML의 어색한 줄바꿈 찾기")
    ap.add_argument("html", type=Path, help="build.py가 만든 안내문 HTML")
    ap.add_argument("--widths", type=int, nargs="+", default=[1200, 390], help="검사할 화면 너비(px)")
    ap.add_argument("--web-fonts", action="store_true", help="Google Fonts 글꼴을 불러와 검사(인터넷 접속)")
    a = ap.parse_args()
    if not a.html.is_file():
        sys.exit(f"오류: 파일이 없습니다 → {a.html}")
    browser = find_browser()
    if not browser:
        print("건너뜀: Chrome·Edge·Chromium을 찾지 못했습니다. 설치 경로를 CHROME 환경 변수로 알려 주거나 "
              "휴대폰과 PC에서 직접 열어 확인해 주세요.", file=sys.stderr)
        sys.exit(2)
    page = a.html.read_text(encoding="utf-8")
    if not a.web_fonts:  # 인터넷에 접속하지 않게 글꼴 링크를 뺀 사본으로 잰다
        page = re.sub(r'<link[^>]+fonts\.(?:googleapis|gstatic)\.com[^>]*>\n?', "", page)
    page = page.replace("</body>", PROBE + "</body>", 1)
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for w in a.widths:
            try:
                found = measure(browser, page, w, Path(tmp))
            except (RuntimeError, subprocess.TimeoutExpired, OSError) as e:
                sys.exit(f"오류: {w}px 검사 실패 — {e}")
            name = "PC" if w >= 769 else "휴대폰"
            print(f"[{name} {w}px] {'문제 없음' if not found else f'{len(found)}곳'}")
            for f in found:
                print(f"  - {f['kind']} · {f['where'] or '(구역 밖)'} · {f['text']}")
            total += len(found)
    font = "실제 글꼴" if a.web_fonts else "운영체제 기본 글꼴로 대신 잼(--web-fonts로 실제 글꼴)"
    print(f"\n{'통과' if not total else f'고칠 곳 {total}곳'} ({font})")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()

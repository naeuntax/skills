#!/usr/bin/env python3
"""같은 자료로 여러 번 만든 content.json을 나란히 비교한다.

    python3 compare.py round1            # round1/*/content.json 비교
"""
import json
import sys
from collections import Counter
from pathlib import Path


def sig(block):
    if isinstance(block, str):
        return "p"
    t = block.get("type", "?")
    if t == "steps":
        inner = ["[" + " ".join(sig(b) for b in s.get("blocks", [])) + "]" for s in block.get("items", [])]
        return f"steps{len(inner)}" + "".join(inner)
    if t == "example":
        return "example(" + " ".join(sig(b) for b in block.get("blocks", [])) + ")"
    if t in ("table", "appendix", "grid"):
        n = len(block.get("rows", []))
        extra = ""
        if t == "appendix":
            extra = ":" + "".join((r.get("status") or "-")[0] for r in block.get("rows", []))
        if t == "grid":
            extra = f"x{len(block.get('columns', []))}"
        return f"{t}{n}{extra}"
    if t in ("list", "path", "links", "gallery", "paras"):
        return f"{t}{len(block.get('items', []))}"
    return t


def main():
    root = Path(sys.argv[1])
    prefix = sys.argv[2] if len(sys.argv) > 2 else ""
    runs = sorted(p.parent.name for p in root.glob(prefix + "*/content.json"))
    data = {r: json.loads((root / r / "content.json").read_text(encoding="utf-8")) for r in runs}
    print(f"실행 {len(runs)}건: {' '.join(runs)}\n")

    def show(label, fn):
        vals = {r: fn(data[r]) for r in runs}
        c = Counter(json.dumps(v, ensure_ascii=False) for v in vals.values())
        same = "일치" if len(c) == 1 else f"{len(c)}가지"
        print(f"■ {label} — {same}")
        for r in runs:
            print(f"   {r}: {vals[r]}")
        print()

    show("표지 제목", lambda d: " / ".join(d["cover"]["title"]) if isinstance(d["cover"]["title"], list) else d["cover"]["title"])
    show("표지 scope", lambda d: d["cover"].get("scope"))
    show("표지 버튼", lambda d: (d["cover"].get("cta") or {}).get("label"))
    show("구역 수", lambda d: len(d["sections"]))
    show("구역 제목", lambda d: [s["title"] for s in d["sections"]])
    show("구역별 블록", lambda d: [" | ".join(sig(b) for b in s["blocks"]) for s in d["sections"]])

    def figs(d):
        out = []

        def walk(bs):
            for b in bs:
                if isinstance(b, dict):
                    if b.get("type") == "figure":
                        out.append(Path(b["src"]).name)
                    if b.get("type") == "gallery":
                        out.extend(Path(f["src"]).name for f in b.get("items", []))
                    walk(b.get("blocks", []))
                    for it in b.get("items", []):
                        if isinstance(it, dict):
                            walk(it.get("blocks", []))
        for s in d["sections"]:
            walk(s["blocks"])
        return out
    show("그림 사용", figs)
    show("하단 연락처", lambda d: (d.get("footer") or {}).get("contact", True))
    show("관련 자료 수", lambda d: len((d.get("footer") or {}).get("sources", [])))


if __name__ == "__main__":
    main()

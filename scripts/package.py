#!/usr/bin/env python3
"""스킬마다 업로드용 ZIP을 dist/에 만든다 (Claude 앱·ChatGPT에 올릴 때 사용).

    python3 scripts/package.py                # 모든 스킬
    python3 scripts/package.py naeun-notice-design
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"__pycache__", ".DS_Store"}


def package(d):
    out = ROOT / "dist" / f"{d.name}.zip"
    out.parent.mkdir(exist_ok=True)
    files = sorted(p for p in d.rglob("*") if p.is_file() and not (set(p.parts) & SKIP))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(str(Path(d.name) / p.relative_to(d)), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    print(f"{out.relative_to(ROOT)} ({out.stat().st_size // 1024}KB, 파일 {len(files)}개)")


def main():
    names = sys.argv[1:]
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir() and (not names or p.name in names))
    if not skills:
        sys.exit("해당하는 스킬이 없습니다")
    for d in skills:
        package(d)


if __name__ == "__main__":
    main()

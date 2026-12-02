#!/usr/bin/env python3
"""저장소의 모든 스킬이 형식에 맞는지 검사한다. 표준 라이브러리만 쓴다.

    python3 scripts/validate.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []


def err(msg):
    errors.append(msg)
    print(f"✗ {msg}")


def check_skill(d):
    md = d / "SKILL.md"
    if not md.is_file():
        return err(f"{d.name}: SKILL.md가 없습니다")
    text = md.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return err(f"{d.name}: SKILL.md 맨 위에 --- 로 감싼 머리말이 없습니다")
    front = dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M))
    name, desc = front.get("name", ""), front.get("description", "")
    if name != d.name:
        err(f"{d.name}: 머리말의 name('{name}')이 폴더 이름과 다릅니다")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d.name) or len(d.name) > 64:
        err(f"{d.name}: 스킬 이름은 영문 소문자·숫자·하이픈, 64자 이하여야 합니다")
    if not desc:
        err(f"{d.name}: 머리말에 description이 없습니다")
    elif len(desc) > 1024:
        err(f"{d.name}: description이 1024자를 넘습니다({len(desc)}자)")
    if len(text.splitlines()) > 500:
        err(f"{d.name}: SKILL.md가 500줄을 넘습니다. 자세한 내용은 references/로 옮기세요")
    # SKILL.md가 가리키는 파일이 실제로 있는지
    for ref in set(re.findall(r"`((?:scripts|references|assets|examples)/[^`\s<>*]+)`", text)):
        if not (d / ref).exists():
            err(f"{d.name}: SKILL.md가 가리키는 {ref} 가 없습니다")
    # 빌드 스크립트와 예시가 있으면 예시가 실제로 만들어지는지
    build = d / "scripts" / "build.py"
    if build.is_file():
        for content in sorted(d.glob("examples/*/content.json")) + sorted(d.glob("assets/content.template.json")):
            r = subprocess.run([sys.executable, str(build), str(content), "--check"], capture_output=True, text=True)
            if r.returncode != 0:
                err(f"{d.name}: {content.relative_to(d)} 빌드 실패 — {(r.stderr or r.stdout).strip()}")
            elif "주의:" in r.stderr:
                err(f"{d.name}: {content.relative_to(d)} 빌드에 주의가 있습니다 — {r.stderr.strip()}")
    print(f"✓ {d.name}")


def main():
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not skills:
        err("skills/ 아래에 스킬이 없습니다")
    for d in skills:
        check_skill(d)
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    entry = next((p for p in market["plugins"] if p["name"] == plugin["name"]), None)
    if not entry:
        err("marketplace.json에 plugin.json의 name과 같은 항목이 없습니다")
    elif entry.get("version") != plugin.get("version"):
        err(f"버전이 다릅니다: plugin.json {plugin.get('version')} / marketplace.json {entry.get('version')}")
    if plugin.get("version") and f"## {plugin['version']}" not in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"):
        err(f"CHANGELOG.md에 {plugin['version']} 항목이 없습니다")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for d in skills:
        if d.name not in readme:
            err(f"README.md의 스킬 목록에 {d.name} 이 없습니다")
    if errors:
        sys.exit(f"\n문제 {len(errors)}건")
    print(f"\n모두 통과 (스킬 {len(skills)}개, 버전 {plugin.get('version')})")


if __name__ == "__main__":
    main()

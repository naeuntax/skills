#!/usr/bin/env python3
"""공개 저장소에 올라가면 안 되는 것이 섞였는지 검사한다. 표준 라이브러리만 쓴다.

    python3 scripts/check_sensitive.py                 # 저장소 전체 검사
    python3 scripts/check_sensitive.py --author        # 커밋에 찍힐 이메일도 확인 (공개를 원하지 않을 때)
    python3 scripts/check_sensitive.py --approve-image <그림 경로> "<무엇을 확인했는지>"

검사하는 것
  1. 글: 주민등록번호, 카드번호, 사업자등록번호, 전화번호, 이메일, 비밀 키, 내부 주소, 개인 폴더 경로
  2. 파일: 올리면 안 되는 종류(.env, 인증서, 엑셀·한글·PDF 원본 등), 1MB가 넘는 파일
  3. 그림: 촬영 정보(EXIF)가 남은 그림, 사람이 열어 보고 확인 기록을 남기지 않은 그림

기계가 그림 속 글자를 읽지는 못한다. 그래서 그림은 사람이 직접 열어 본 뒤
--approve-image 로 `.sensitive-allow.json`에 기록해야 통과한다. 그림이 바뀌면 다시 확인해야 한다.

허용 목록(`.sensitive-allow.json`)에 값을 추가할 때는 왜 공개해도 되는지 이유를 함께 적는다.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOW_FILE = ROOT / ".sensitive-allow.json"
MAX_BYTES = 1_000_000
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".heic", ".bmp", ".ico"}
TEXT_EXT = {".md", ".txt", ".json", ".py", ".css", ".js", ".html", ".yml", ".yaml", ".sh", ".toml", ".cfg", ""}

FORBIDDEN_NAMES = [
    (r"(^|/)\.env(\..*)?$", "환경 변수 파일"),
    (r"\.(pem|key|p12|pfx|jks|keystore|cer|crt|der)$", "인증서·개인 키"),
    (r"(^|/)(id_rsa|id_ed25519|id_ecdsa)(\.pub)?$", "SSH 키"),
    (r"(^|/)(credentials|secrets?|token)[^/]*\.(json|ya?ml|txt)$", "인증 정보 파일"),
    (r"(^|/)signCert\.der$|(^|/)signPri\.key$|(^|/)NPKI/", "공동인증서"),
    (r"\.(xlsx?|xlsm|csv|tsv|hwpx?|docx?|pptx?|pdf)$", "문서·데이터 원본 (내용을 글로 옮겨 적고 원본은 올리지 않는다)"),
    (r"\.(sqlite3?|db|dump|sql|bak)$", "데이터베이스·백업"),
    (r"\.(zip|7z|tar|gz|tgz|rar)$", "압축 파일 (속을 검사할 수 없다)"),
]

# (이름, 정규식, 설명). 허용 목록에 있는 값은 건너뛴다.
PATTERNS = [
    ("주민등록번호", r"(?<!\d)\d{6}-[1-4]\d{6}(?!\d)", "주민등록번호 형식"),
    ("카드번호", r"(?<!\d)\d{4}[- ]\d{4}[- ]\d{4}[- ]\d{4}(?!\d)", "카드번호 형식"),
    ("사업자등록번호", r"(?<!\d)\d{3}-\d{2}-\d{5}(?!\d)", "사업자등록번호 형식"),
    ("휴대전화", r"(?<!\d)01[016789]-\d{3,4}-\d{4}(?!\d)", "휴대전화 번호"),
    ("전화번호", r"(?<!\d)0(?:2|[3-6]\d|70|80)-\d{3,4}-\d{4}(?!\d)", "전화·팩스 번호"),
    ("이메일", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "이메일 주소"),
    ("비밀 키", r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
                r"|sk-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}"
                r"|-----BEGIN [A-Z ]*PRIVATE KEY-----", "API 키·토큰·개인 키"),
    ("비밀 값", r"(?i)(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)"
                r"\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']", "코드에 적힌 비밀번호·토큰"),
    ("개인 폴더 경로", r"/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[^\\\s]+", "작성자의 컴퓨터 경로"),
    ("내부 주소", r"(?i)\b(?:local" r"host|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}"
                 r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?::\d+)?\b"
                 r"|\b[a-z0-9-]+\.(?:internal|local|lan|corp)\b", "내부망 주소"),
    ("내부 문서 링크", r"(?i)https?://[^\s\"'<>)]*(?:notion\.site|notion\.so|docs\.google\.com|drive\.google\.com"
                     r"|slack\.com/archives|atlassian\.net|sharepoint\.com|dropbox\.com|1drv\.ms)[^\s\"'<>)]*",
     "내부 문서·공유 링크"),
]

problems = []


def load_allow():
    if not ALLOW_FILE.is_file():
        return {"values": {}, "patterns": {}, "images": {}}
    data = json.loads(ALLOW_FILE.read_text(encoding="utf-8"))
    for key in ("values", "patterns", "images"):
        data.setdefault(key, {})
    for kind in ("values", "patterns"):
        for item, reason in data[kind].items():
            if not isinstance(reason, str) or len(reason.strip()) < 5:
                problems.append(f".sensitive-allow.json: '{item}'에 공개해도 되는 이유가 적혀 있지 않습니다")
    return data


def tracked_files():
    """git이 추적하거나 추가하려는 파일. git이 없으면 폴더를 직접 훑는다."""
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        return sorted(ROOT / p for p in out.split("\0") if p and (ROOT / p).is_file())
    except (OSError, subprocess.CalledProcessError):
        skip = {".git", "dist", "__pycache__"}
        return sorted(p for p in ROOT.rglob("*") if p.is_file() and not (set(p.relative_to(ROOT).parts) & skip))


def mask(value):
    """문제의 값을 화면과 CI 기록에 그대로 남기지 않는다."""
    if len(value) <= 6:
        return value[0] + "*" * (len(value) - 1)
    return value[:3] + "*" * (len(value) - 5) + value[-2:]


def has_metadata(path, data):
    """촬영 정보가 든 조각이 실제로 있는지 파일 구조를 따라가며 본다."""
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return any(k in data[:262144] for k in (b"Exif\x00\x00", b"http://ns.adobe.com/xap", b"Photoshop 3.0"))
    if ext == ".png" and data[:8] == b"\x89PNG\r\n\x1a\n":
        pos = 8
        while pos + 8 <= len(data):
            size, kind = int.from_bytes(data[pos:pos + 4], "big"), data[pos + 4:pos + 8]
            if kind in (b"eXIf", b"iTXt", b"tEXt", b"zTXt"):
                return True
            pos += 12 + size
    if ext == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        pos = 12
        while pos + 8 <= len(data):
            kind, size = data[pos:pos + 4], int.from_bytes(data[pos + 4:pos + 8], "little")
            if kind in (b"EXIF", b"XMP "):
                return True
            pos += 8 + size + (size & 1)
    return False


def check_text(rel, text, allow):
    allowed_values = set(allow["values"])
    allowed_patterns = [re.compile(p) for p in allow["patterns"]]
    for no, line in enumerate(text.splitlines(), 1):
        for name, regex, desc in PATTERNS:
            for m in re.finditer(regex, line):
                value = m.group(0).rstrip(".,;")
                if name == "개인 폴더 경로" and re.search(r"/(?:Users|home)/(?:you|me|user|username|<[^>]*>)/", value + "/"):
                    continue
                if value in allowed_values or any(p.fullmatch(value) for p in allowed_patterns):
                    continue
                problems.append(f"{rel}:{no}: {desc} — {mask(value)}")


def check_author(allow):
    try:
        email = subprocess.run(["git", "-C", str(ROOT), "config", "user.email"],
                               capture_output=True, text=True).stdout.strip()
    except OSError:
        return
    ok = email.endswith("@users.noreply.github.com") or email in allow["values"] \
        or any(re.fullmatch(p, email) for p in allow["patterns"])
    if email and not ok:
        problems.append(
            f"커밋에 찍힐 이메일({mask(email)})이 개인 주소입니다. 공개 저장소의 커밋 기록은 누구나 볼 수 있습니다.\n"
            "    이 저장소에서만 GitHub 비공개 주소를 쓰도록 바꿔 주세요:\n"
            "    git config user.email \"<숫자>+<GitHub 아이디>@users.noreply.github.com\"\n"
            "    (주소는 GitHub → Settings → Emails 에서 볼 수 있습니다)")


def approve_image(path_arg, note):
    path = Path(path_arg).resolve()
    if not path.is_file():
        sys.exit(f"그림이 없습니다: {path_arg}")
    if len(note.strip()) < 10:
        sys.exit("무엇을 확인했는지 10자 이상으로 적어 주세요. 예: \"홈택스 화면, 상호·번호 모두 예시 값(나은의원, 123-45-67890)\"")
    allow = load_allow()
    rel = path.relative_to(ROOT).as_posix()
    allow["images"][rel] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "checked": note.strip()}
    allow["images"] = dict(sorted(allow["images"].items()))
    ALLOW_FILE.write_text(json.dumps(allow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"확인 기록을 남겼습니다: {rel}")


def main():
    args = sys.argv[1:]
    if args[:1] == ["--approve-image"]:
        if len(args) != 3:
            sys.exit(__doc__)
        return approve_image(args[1], args[2])

    allow = load_allow()
    files = tracked_files()
    seen_images = set()
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        ext = path.suffix.lower()
        for regex, desc in FORBIDDEN_NAMES:
            if re.search(regex, rel, re.I):
                problems.append(f"{rel}: 올릴 수 없는 파일 종류입니다 — {desc}")
        data = path.read_bytes()
        if len(data) > MAX_BYTES:
            problems.append(f"{rel}: 파일이 1MB를 넘습니다({len(data) // 1024}KB)")
        if ext in IMAGE_EXT:
            seen_images.add(rel)
            if has_metadata(path, data):
                problems.append(f"{rel}: 그림에 촬영 정보(위치·기기·작성자)가 남아 있습니다. 지운 뒤 올려 주세요")
            record = allow["images"].get(rel)
            digest = hashlib.sha256(data).hexdigest()
            if not record:
                problems.append(f"{rel}: 사람이 확인한 기록이 없는 그림입니다. 직접 열어 개인정보가 없는지 본 뒤\n"
                                f"    python3 scripts/check_sensitive.py --approve-image {rel} \"<확인한 내용>\"")
            elif record.get("sha256") != digest:
                problems.append(f"{rel}: 확인 기록을 남긴 뒤에 그림이 바뀌었습니다. 다시 열어 보고 --approve-image 로 기록해 주세요")
            if ext == ".svg":
                check_text(rel, data.decode("utf-8", "replace"), allow)
            continue
        if ext in TEXT_EXT or b"\0" not in data[:8192]:
            check_text(rel, data.decode("utf-8", "replace"), allow)
        else:
            problems.append(f"{rel}: 내용을 검사할 수 없는 파일입니다. 글이나 그림이 아닌 파일은 올리지 않습니다")
    for rel in allow["images"]:
        if rel not in seen_images:
            problems.append(f".sensitive-allow.json: 없어진 그림의 확인 기록이 남아 있습니다 — {rel}")
    if "--author" in args:
        check_author(allow)

    if problems:
        print("공개 저장소에 올리기 전에 확인이 필요합니다.\n")
        for p in problems:
            print(f"✗ {p}")
        print(f"\n문제 {len(problems)}건. 지어낸 예시 값으로 바꾸거나, 정말 공개해도 되는 값이면 "
              ".sensitive-allow.json 에 이유와 함께 추가합니다. (AGENTS.md 참고)")
        sys.exit(1)
    print(f"민감 정보 검사 통과 (파일 {len(files)}개, 그림 {len(seen_images)}개)")


if __name__ == "__main__":
    main()

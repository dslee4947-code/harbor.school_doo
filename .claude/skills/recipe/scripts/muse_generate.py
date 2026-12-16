"""이미지프롬프트 마크다운을 읽어 fal.ai의 Muse Image로 사진을 만들고 저장한다.

사용법 (PowerShell):
    키 찾는 순서: FAL_KEY 환경변수 → 사용자 환경변수(레지스트리) → 프롬프트 파일 폴더에서
    위로 올라가며 처음 만나는 .env 파일의 FAL_KEY=... 줄 (.env는 .gitignore에 넣어 둔다)
    python scripts/muse_generate.py <폴더>/<요리명>_이미지프롬프트.md            # 전부 생성
    python scripts/muse_generate.py <폴더>/<요리명>_이미지프롬프트.md --only 대표  # 일부만
    python scripts/muse_generate.py <폴더>/<요리명>_이미지프롬프트.md --dry-run    # 호출 없이 목록만

프롬프트 파일 형식: "## 제목" 아래에 "파일: 경로"와 "Prompt: ..." 줄.
이미지 경로는 프롬프트 파일이 있는 폴더 기준이다. 이미 있는 파일은 건너뛴다(--force로 덮어쓰기).
요금: Muse Image 한 장에 약 $0.01.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ENDPOINT = "https://fal.run/meta/muse-image/text-to-image"


def parse_prompts(md_path: Path):
    items, title = [], None
    entry = {}
    for line in md_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            title, entry = line[3:].strip(), {}
        elif m := re.match(r"\s*파일:\s*(.+)", line):
            entry["file"] = m.group(1).strip()
        elif m := re.match(r"\s*Prompt:\s*(.+)", line):
            entry["prompt"] = m.group(1).strip()
        if title and "file" in entry and "prompt" in entry:
            items.append({"title": title, **entry})
            entry = {}
    return items


def key_from_dotenv(start: Path):
    """start 폴더부터 위로 올라가며 처음 만나는 .env에서 FAL_KEY 값을 읽는다."""
    for folder in [start, *start.parents]:
        env = folder / ".env"
        if env.is_file():
            for line in env.read_text(encoding="utf-8-sig").splitlines():
                name, sep, value = line.partition("=")
                if sep and name.strip() == "FAL_KEY":
                    return value.strip().strip('"').strip("'") or None
            return None
    return None


def generate(prompt: str, key: str, aspect_ratio: str) -> bytes:
    body = json.dumps({"prompt": prompt, "aspect_ratio": aspect_ratio,
                       "num_images": 1, "output_format": "jpeg"}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": f"Key {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        url = json.load(r)["images"][0]["url"]
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows 콘솔(cp949)에서 '—' 등 출력 오류 방지
        stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt_md")
    ap.add_argument("--only", nargs="*", help="제목에 이 글자가 들어간 항목만 (예: 대표 step1)")
    ap.add_argument("--aspect", default="4:3")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    md = Path(a.prompt_md).resolve()
    items = parse_prompts(md)
    if a.only:
        items = [i for i in items if any(o in i["title"] for o in a.only)]
    if not items:
        sys.exit("생성할 항목이 없습니다.")

    key = os.environ.get("FAL_KEY")
    if not key and sys.platform == "win32":  # 사용자 환경변수에 저장했지만 아직 창을 다시 열지 않은 경우
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = winreg.QueryValueEx(k, "FAL_KEY")[0]
        except OSError:
            pass
    if not key:
        key = key_from_dotenv(md.parent)
    if not key and not a.dry_run:
        sys.exit("FAL_KEY를 찾지 못했습니다. 저장소 루트의 .env 파일에 FAL_KEY=... 줄을 넣거나 환경변수로 등록하세요.")

    for i in items:
        out = md.parent / i["file"]
        if out.exists() and not a.force:
            print(f"건너뜀 (이미 있음): {i['file']}")
            continue
        if a.dry_run:
            print(f"[dry-run] {i['title']} -> {i['file']}")
            continue
        print(f"생성 중: {i['title']} -> {i['file']}", flush=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(generate(i["prompt"], key, a.aspect))
    print("완료")


if __name__ == "__main__":
    main()

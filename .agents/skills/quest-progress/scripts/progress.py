"""퀘스트 진행 상황을 훑어서 마크다운 표로 출력한다.

사용법: python progress.py [저장소 폴더] [--week N]
저장소 폴더를 빼면 현재 폴더를 쓴다.

찾는 퀘스트 폴더: week-N/qN-이름/, week-N/quests/quest-N/
각 폴더에서 README의 '포인트 획득 근거' 표(✅/⏳), '남은 일', 깨진 링크,
스크린샷 수, git에 안 올린 변경(커밋 안 함 / 푸시 안 함)을 본다.
"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        return r.stdout if r.returncode == 0 else None
    except FileNotFoundError:
        return None


def find_quests(repo, week):
    pattern = f"week-{week}" if week else "week-*"
    found = []
    for w in sorted(repo.glob(pattern)):
        if not w.is_dir():
            continue
        found += [d for d in sorted(w.glob("q*-*")) if d.is_dir()]
        found += [d for d in sorted(w.glob("quests/quest-*")) if d.is_dir()]
    return found


def read_points(text):
    """'포인트 획득 근거' 섹션에서 줄별 상태와 남은 일을 뽑는다."""
    m = re.search(r"^##\s*포인트 획득 근거\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if not m:
        return None, [], ""
    sec = m.group(1)
    rows = []
    in_table = False
    for line in sec.splitlines():
        if not line.startswith("|"):
            if in_table:
                break  # 첫 번째 표(근거 표)만 센다. 그 아래 '달성 수준' 표는 빼기
            continue
        in_table = True
        if re.match(r"^\|\s*[-:|\s]+\|?\s*$", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        name = cells[0] if cells else ""
        if name == "항목" or "합계" in name:
            continue
        status = cells[-1]
        mark = "✅" if "✅" in status else "⏳" if "⏳" in status else "?"
        rows.append((name, mark))
    todo = ""
    t = re.search(r"^남은 일\s*:(.*?)(?=^##\s|^\||\Z)", sec, re.S | re.M)
    if t:
        todo = " / ".join(l.strip(" -") for l in t.group(1).strip().splitlines() if l.strip())
    return True, rows, todo


def broken_links(readme, text):
    bad = []
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        path = unquote(target.split("#")[0])
        if path and not (readme.parent / path).exists():
            bad.append(target)
    return sorted(set(bad))


def main():
    args = sys.argv[1:]
    week = None
    if "--week" in args:
        i = args.index("--week")
        week = args[i + 1]
        del args[i:i + 2]
    repo = Path(args[0] if args else ".").resolve()

    upstream = git(repo, "rev-parse", "--abbrev-ref", "@{u}")
    branch = (git(repo, "rev-parse", "--abbrev-ref", "HEAD") or "?").strip()

    quests = find_quests(repo, week)
    if not quests:
        print("퀘스트 폴더를 찾지 못했습니다 (week-N/qN-이름 또는 week-N/quests/quest-N).")
        return

    print(f"브랜치: `{branch}`" + (f" (원격: `{upstream.strip()}`)" if upstream else " (원격 브랜치 없음 — 아직 Push 안 함)"))
    print()
    print("| 퀘스트 | README | 근거 표 | 스크린샷 (대화) | 깨진 링크 | 커밋 안 한 파일 | 푸시 안 한 커밋 |")
    print("|---|:-:|:-:|:-:|:-:|:-:|:-:|")
    details = []
    for q in quests:
        rel = q.relative_to(repo).as_posix()
        readme = q / "README.md"
        shots = [p for p in (q / "screenshots").glob("*") if p.suffix.lower() in IMG_EXT] if (q / "screenshots").is_dir() else []
        chats = [p for p in shots if p.name.startswith("chat")]
        status = git(repo, "status", "--porcelain", "--untracked-files=all", "--", rel)
        dirty = len([l for l in (status or "").splitlines() if l.strip()])
        unpushed = "?"
        if upstream:
            log = git(repo, "log", "--oneline", "@{u}..HEAD", "--", rel)
            unpushed = str(len((log or "").splitlines()))

        if readme.exists():
            text = readme.read_text(encoding="utf-8", errors="replace")
            has, rows, todo = read_points(text)
            bad = broken_links(readme, text)
            if has:
                ok = sum(1 for _, m in rows if m == "✅")
                table = f"✅{ok} / ⏳{len(rows) - ok}"
            else:
                table = "표 없음"
            details.append((rel, rows, todo, bad))
            readme_mark = "✅"
        else:
            table, bad, readme_mark = "-", [], "❌"
            details.append((rel, [], "README 없음", []))
        print(f"| {rel} | {readme_mark} | {table} | {len(shots)} ({len(chats)}) | {len(bad)} | {dirty} | {unpushed} |")

    print()
    for rel, rows, todo, bad in details:
        waiting = [name for name, m in rows if m != "✅"]
        if not (waiting or todo or bad):
            continue
        print(f"### {rel}")
        if waiting:
            print("- 아직 ⏳: " + ", ".join(waiting))
        if todo and todo != "없음":
            print(f"- 남은 일: {todo}")
        if bad:
            print("- 깨진 링크: " + ", ".join(f"`{b}`" for b in bad))
        print()


if __name__ == "__main__":
    main()

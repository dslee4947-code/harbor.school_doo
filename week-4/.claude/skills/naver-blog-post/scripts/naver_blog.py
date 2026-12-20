"""네이버 블로그 글쓰기 도우미. 사용법은 ../SKILL.md 참고.

open | status | draft 글.md | edit 글주소 [--image 파일] | save [--dry-run] | publish --visibility 범위 [--dry-run]
"""
import argparse
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

PORT = 9333
CDP = f"http://127.0.0.1:{PORT}"
PROFILE = Path.home() / "playwright-profiles" / "naver"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
WRITE_URL = "https://blog.naver.com/GoBlogWrite.naver"
SCOPES = ["전체공개", "이웃공개", "서로이웃공개", "비공개"]
TITLE = ".se-section-documentTitle"
PARA = ".se-section-text .se-text-paragraph"


def running():
    try:
        urllib.request.urlopen(CDP + "/json/version", timeout=2).read()
        return True
    except OSError:
        return False


def open_browser():
    if running():
        print("이미 열려 있음")
        return
    subprocess.Popen([CHROME, f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1",
                      f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
                      "--start-maximized", WRITE_URL],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(20):
        time.sleep(1)
        if running():
            print("열었음")
            return
    sys.exit("크롬이 열리지 않았습니다. 같은 프로필 창이 이미 있으면 닫고 다시 실행하세요.")


def get_page(browser):
    pages = browser.contexts[0].pages
    page = next((p for p in pages if "blog.naver.com" in p.url), None) \
        or next((p for p in pages if "naver.com" in p.url), None) or browser.contexts[0].new_page()
    page.bring_to_front()
    # 나가기 확인 창은 editor_text 검사를 통과한 뒤에만 나오므로 수락한다
    page.on("dialog", lambda d: d.accept() if d.type == "beforeunload" else d.dismiss())
    return page


def editor(page):
    f = page.frame(name="mainFrame")
    return f if f and re.search(r"Post(Write|Update)Form", f.url) else None


def editor_text(f):
    texts = f.locator(f"{TITLE} span.__se-node, .se-section-text span.__se-node").all_inner_texts()
    return "".join(texts).strip("\u200b\ufeff \n")


def goto_editor(page, url, discard):
    f = editor(page)
    if f and "PostWriteForm" in f.url and editor_text(f) and not discard:
        sys.exit("편집기에 쓰던 글이 있습니다. 사용자에게 확인한 뒤 --discard를 붙이세요.")
    page.goto(url, wait_until="load")
    for _ in range(20):
        page.wait_for_timeout(1000)
        if "nid.naver.com" in page.url:
            sys.exit("LOGIN_NEEDED: 열린 창에서 직접 로그인해 주세요.")
        f = editor(page)
        if f and f.locator(TITLE).count():
            break
    else:
        sys.exit(f"편집기를 열지 못했습니다: {page.url}")
    page.wait_for_timeout(2000)
    popup = f.locator(".se-popup-alert-confirm")
    if popup.count() and popup.first.is_visible():
        if not discard:
            sys.exit("확인 창이 떴습니다: " + popup.first.inner_text().replace("\n", " "))
        popup.first.locator(".se-popup-button-cancel").click()
        page.wait_for_timeout(1000)
    return f


def insert_image(page, f, index, path):
    """index번째 본문 문단 바로 앞에 이미지를 넣는다."""
    images = f.locator(".se-section-image img")
    before = images.count()
    f.locator(PARA).nth(index).click()
    page.keyboard.press("Home")
    with page.expect_file_chooser(timeout=10000) as fc:
        f.locator("button.se-image-toolbar-button").first.click()
    fc.value.set_files(str(path))
    for _ in range(40):
        page.wait_for_timeout(1000)
        if images.count() > before and f.evaluate(
                "[...document.querySelectorAll('.se-section-image img')]"
                ".every(i => i.src.includes('pstatic.net') && i.naturalWidth > 0)"):
            return
    sys.exit(f"이미지를 넣지 못했습니다: {path}")


def parse_post(md):
    lines = md.read_text(encoding="utf-8-sig").strip().splitlines()
    if not lines or not lines[0].startswith("# "):
        sys.exit("글 파일의 첫 줄은 '# 제목'이어야 합니다.")
    body, images = [], []
    for line in "\n".join(lines[1:]).strip("\n").splitlines():
        m = re.fullmatch(r"!\[.*?\]\((.+?)\)\s*", line)
        if m:
            path = (md.parent / m.group(1)).resolve()
            if not path.is_file():
                sys.exit(f"이미지 파일이 없습니다: {path}")
            images.append((len(body), path))
        else:
            body.append(line.rstrip())
    if not body or (images and images[-1][0] == len(body)):
        body.append("")  # 마지막 이미지 뒤에 둘 빈 문단
    return lines[0][2:].strip(), body, images


def outline(f):
    return f.evaluate("""[...document.querySelectorAll('.se-component')].map(e =>
        e.classList.contains('se-image') ? '[이미지]' : e.innerText.trim())""")


def finish_edit(page, f, shot):
    for part in outline(f):
        print(part)
    if shot:
        f.locator(TITLE).scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=shot)


def draft(page, a):
    title, body, images = parse_post(Path(a.post).resolve())
    f = goto_editor(page, WRITE_URL, a.discard)
    if editor_text(f):
        sys.exit("새 글 화면이 비어 있지 않아 멈췄습니다.")
    f.locator(f"{TITLE} .se-text-paragraph").first.click()
    page.keyboard.type(title, delay=20)
    f.locator(PARA).first.click()
    for i, line in enumerate(body):
        if i:
            page.keyboard.press("Enter")
        if line:
            page.keyboard.type(line, delay=15)
    page.wait_for_timeout(800)
    count = f.locator(PARA).count()
    if count != len(body):
        sys.exit(f"문단 수가 다릅니다 (글 {len(body)}, 편집기 {count}). 화면을 확인하세요.")
    for index, path in reversed(images):
        insert_image(page, f, index, path)
    finish_edit(page, f, a.shot)
    print("입력 완료 (아직 발행 안 함)")


def edit(page, a):
    m = re.search(r"blog\.naver\.com/([\w-]+)/(\d+)", a.url)
    if not m:
        sys.exit("글 주소 형식: https://blog.naver.com/아이디/글번호")
    blog, no = m.groups()
    f = goto_editor(page, f"https://blog.naver.com/{blog}?Redirect=Update&logNo={no}", a.discard)
    if no not in f.url:
        sys.exit("다른 글의 수정 화면이 열려 멈췄습니다.")
    if a.image:
        insert_image(page, f, 0, Path(a.image).resolve())
    finish_edit(page, f, a.shot)
    print("수정 화면 준비 완료 (아직 발행 안 함)")


def save(page, a):
    """편집기 오른쪽 위의 「저장」(임시저장) 버튼만 누른다. 발행은 하지 않는다."""
    f = editor(page)
    if not f or not editor_text(f):
        sys.exit("저장할 글이 편집기에 없습니다.")
    buttons = f.locator("button").filter(has_text=re.compile(r"^\s*저장\s*\d*\s*$"))
    labels = [t.strip() for t in buttons.all_inner_texts()]
    print("저장 버튼 후보:", labels)
    if buttons.count() != 1:
        sys.exit("저장 버튼을 하나로 찾지 못해 누르지 않았습니다.")
    if a.dry_run:
        print("시험 실행: 저장하지 않았습니다.")
        return
    buttons.first.click()
    page.wait_for_timeout(2500)
    if a.shot:
        page.screenshot(path=a.shot)
    print("임시저장 완료 (발행 안 함)")


def publish(page, a):
    f = editor(page)
    if not f or not editor_text(f):
        sys.exit("발행할 글이 편집기에 없습니다.")
    buttons = f.get_by_role("button", name="발행", exact=True)
    if buttons.count() == 1:
        buttons.first.click()
        page.wait_for_timeout(1500)
    f.get_by_text(a.visibility, exact=True).first.click()
    page.wait_for_timeout(700)
    checked = f.evaluate("""[...document.querySelectorAll('input[type=radio]:checked')].map(i =>
        (document.querySelector(`label[for="${i.id}"]`) || i.parentElement).innerText.trim())""")
    print("선택된 설정:", checked)
    if a.visibility not in checked or buttons.count() != 2:
        sys.exit("공개 범위나 발행 버튼이 예상과 달라 발행하지 않았습니다.")
    if a.dry_run:
        print("시험 실행: 발행하지 않았습니다.")
        return
    buttons.nth(1).click()
    for _ in range(20):
        page.wait_for_timeout(1000)
        f = page.frame(name="mainFrame")
        if f and "PostView" in f.url and f.locator(".se-main-container").count():
            break
    else:
        sys.exit("발행 결과를 확인하지 못했습니다. 다시 실행하지 말고 블로그에서 먼저 확인하세요.")
    print("주소:", page.url)
    print("머리글:", " ".join(f.locator(".se-documentTitle").first.inner_text().split()))
    print("이미지 수:", f.locator(".se-main-container .se-image img").count())
    print("본문:", f.locator(".se-main-container").first.inner_text())


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("open")
    sub.add_parser("status")
    d = sub.add_parser("draft")
    d.add_argument("post")
    e = sub.add_parser("edit")
    e.add_argument("url")
    e.add_argument("--image")
    for s in (d, e):
        s.add_argument("--shot")
        s.add_argument("--discard", action="store_true")
    p = sub.add_parser("publish")
    p.add_argument("--visibility", required=True, choices=SCOPES)
    p.add_argument("--dry-run", action="store_true")
    sv = sub.add_parser("save")
    sv.add_argument("--shot")
    sv.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if a.cmd == "open":
        return open_browser()
    if not running():
        sys.exit("브라우저가 열려 있지 않습니다. 먼저 open을 실행하세요.")
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(CDP)
        if a.cmd == "status":
            names = {c["name"] for c in browser.contexts[0].cookies("https://blog.naver.com")}
            print("로그인됨" if "NID_AUT" in names else "LOGIN_NEEDED")
            return
        {"draft": draft, "edit": edit, "save": save, "publish": publish}[a.cmd](get_page(browser), a)


if __name__ == "__main__":
    main()

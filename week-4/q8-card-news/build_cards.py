"""카드뉴스.md 대본을 읽어 cards.html을 만들고, Playwright로 한 장씩 캡처해 cards/01.png ~ 05.png로 저장한다.

사용법 (이 폴더에서):
    python build_cards.py

대본의 "## N장" 섹션마다 "- 키: 값" 줄을 읽는다. ("참고" 아래 링크는 카드에 넣지 않는다.)
    1장: 작은 글씨 / 제목 / 부제      (배경은 images/cover-bg.jpg)
    2~4장: 제목 / 본문 / 그림(침낭·매트·불금지, 없으면 번호만)
    5장: 제목 / 한 줄 정리 / 마무리
문장이 틀리면 대본만, 디자인이 별로면 이 파일의 CSS만 고치고 다시 실행하면 된다.
"""
import html
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
TOTAL = 5


def parse_script(md: Path):
    cards = []
    for block in re.split(r"^## ", md.read_text(encoding="utf-8"), flags=re.M)[1:]:
        fields = {}
        for line in block.splitlines():
            if line.strip() == "참고":
                break
            m = re.match(r"-\s*([^:]+):\s*(.+)", line)
            if m:
                fields[m.group(1).strip()] = m.group(2).strip()
        cards.append(fields)
    return cards


def esc(s):
    return html.escape(s or "")


def keep(s):
    """마지막 두 단어를 붙여서, 단어 하나만 다음 줄로 떨어지지 않게 한다."""
    head, sp, tail = esc(s).rpartition(" ")
    return f"{head}&nbsp;{tail}" if sp else tail


def sentences(text):
    """본문을 문장 단위로 나눠 한 문장씩 한 줄에 둔다."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return "".join(f"<p>{keep(p)}</p>" for p in parts if p)


ART = {
    "침낭": """
<div class="art">
  <div class="thermo">
    <div class="row good"><span class="tag">컴포트</span><span class="bar" style="width:62%"></span><b>-8°</b></div>
    <div class="row"><span class="tag">리미트</span><span class="bar" style="width:84%"></span><b>-14°</b></div>
    <div class="row dim"><span class="tag">익스트림</span><span class="bar" style="width:100%"></span><b>-30°</b></div>
    <div class="note">이 숫자로 고르기 ↑</div>
  </div>
</div>""",
    "매트": """
<div class="art">
  <div class="layers">
    <div class="layer you">침낭 속 나</div>
    <div class="layer air">에어매트 <b>R 3</b></div>
    <div class="layer foam">발포매트 <b>R 2</b></div>
    <div class="layer snow">❄ 눈 · 언 땅 ❄</div>
  </div>
  <div class="sum">= <b>R 5</b></div>
</div>""",
    "불금지": """
<div class="art">
  <svg viewBox="0 0 300 300" width="300" height="300" aria-hidden="true">
    <path d="M40 235 L150 70 L260 235 Z" fill="#F3E3C8" stroke="#3B2A20" stroke-width="10" stroke-linejoin="round"/>
    <path d="M150 70 L150 235" stroke="#3B2A20" stroke-width="8"/>
    <path d="M150 215 C118 205 112 172 135 150 C135 165 145 170 150 160 C150 140 160 125 172 118 C168 140 190 155 185 180 C182 200 168 212 150 215 Z" fill="#E07A2E"/>
    <circle cx="150" cy="160" r="128" fill="none" stroke="#C6452F" stroke-width="18"/>
    <path d="M60 70 L240 250" stroke="#C6452F" stroke-width="18" stroke-linecap="round"/>
  </svg>
</div>""",
}

CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
:root{--cream:#F7EFE1;--paper:#FFF8EC;--ink:#3B2A20;--soft:#7A6553;--accent:#D9772B;--accent2:#F2C48D;--line:#E6D5BC;}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#ddd;font-family:'Pretendard',sans-serif;color:var(--ink);word-break:keep-all;overflow-wrap:break-word;}
.card{width:1080px;height:1350px;position:relative;overflow:hidden;background:var(--cream);margin:0 auto 40px;}
.foot{position:absolute;left:90px;right:90px;bottom:64px;display:flex;justify-content:space-between;align-items:center;
  font-size:28px;font-weight:600;letter-spacing:.12em;color:var(--soft);}
.dots{display:flex;gap:14px}.dots i{width:16px;height:16px;border-radius:50%;background:var(--line)}.dots i.on{background:var(--accent);width:44px;border-radius:8px}

/* 1장 표지 */
.cover{background:#000 url('images/cover-bg.jpg') center/cover no-repeat;}
.cover::before{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(255,246,232,.92) 0%,rgba(255,246,232,.8) 42%,rgba(255,246,232,0) 66%);}
.cover .in{position:absolute;left:90px;right:90px;top:120px}
.kicker{display:inline-block;font-size:30px;font-weight:700;letter-spacing:.22em;color:var(--accent);border:3px solid var(--accent);border-radius:999px;padding:12px 30px;}
.cover h1{margin-top:44px;font-size:112px;line-height:1.18;font-weight:900;letter-spacing:-.03em;}
.cover h1 em{font-style:normal;color:var(--accent)}
.cover .sub{margin-top:34px;font-size:44px;line-height:1.45;font-weight:700;color:var(--ink)}
.cover .foot{color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.35)}
.cover .dots i{background:rgba(255,255,255,.55)}.cover .dots i.on{background:#fff}

/* 2~4장 */
.point .in{position:absolute;left:90px;right:90px;top:110px}
.num{display:flex;align-items:center;gap:26px;font-size:34px;font-weight:800;color:var(--accent);letter-spacing:.08em}
.num span{width:104px;height:104px;border-radius:50%;background:var(--accent);color:#fff;font-size:52px;display:grid;place-items:center;letter-spacing:0}
.point h2{margin-top:34px;font-size:88px;line-height:1.2;font-weight:900;letter-spacing:-.03em}
.art{margin-top:44px;height:340px;background:var(--paper);border:3px solid var(--line);border-radius:40px;display:flex;align-items:center;justify-content:center;gap:40px}
.body{margin-top:44px}
.body p{font-size:46px;line-height:1.5;font-weight:500;letter-spacing:-.01em;margin-bottom:14px}
.body p:first-child{font-weight:700}

.thermo{width:760px}
.thermo .row{display:flex;align-items:center;gap:22px;margin:14px 0;font-size:36px;font-weight:700}
.thermo .tag{width:150px}.thermo .bar{height:34px;border-radius:17px;background:var(--line);flex:none;max-width:430px}
.thermo .row b{width:120px;text-align:right}
.thermo .good .bar{background:var(--accent)}.thermo .good{color:var(--accent)}
.thermo .dim{color:#B9A58F}
.thermo .note{margin-top:14px;font-size:30px;font-weight:700;color:var(--accent);padding-left:172px}

.layers{width:560px;display:flex;flex-direction:column;gap:10px}
.layer{border-radius:18px;font-size:34px;font-weight:700;padding:18px 28px;display:flex;justify-content:space-between}
.layer.you{background:transparent;border:3px dashed var(--accent2);color:var(--soft);justify-content:center}
.layer.air{background:var(--accent2)}.layer.foam{background:var(--accent);color:#fff}
.layer.snow{background:#EAF1F5;color:#7B93A3;justify-content:center;font-size:30px}
.sum{font-size:60px;font-weight:900;color:var(--accent)}

/* 5장 */
.outro .in{position:absolute;left:90px;right:90px;top:130px}
.outro h2{font-size:84px;font-weight:900;letter-spacing:-.03em;line-height:1.2}
.outro h2 em{font-style:normal;color:var(--accent)}
.checks{margin-top:64px;display:flex;flex-direction:column;gap:30px}
.check{display:flex;align-items:center;gap:34px;background:var(--paper);border:3px solid var(--line);border-radius:32px;padding:38px 44px;font-size:52px;font-weight:800}
.check i{flex:none;width:76px;height:76px;border-radius:50%;background:var(--accent);color:#fff;font-style:normal;font-size:46px;display:grid;place-items:center}
.save{margin-top:70px;display:flex;align-items:center;gap:22px;font-size:46px;font-weight:700;color:var(--ink)}
.save .bm{width:64px;height:80px;background:var(--accent);clip-path:polygon(0 0,100% 0,100% 100%,50% 76%,0 100%);flex:none}
"""


def foot(i, label="WINTER BACKPACKING"):
    dots = "".join(f'<i class="{"on" if n == i else ""}"></i>' for n in range(1, TOTAL + 1))
    return f'<div class="foot"><span>{label}</span><div class="dots">{dots}</div><span>{i} / {TOTAL}</span></div>'


def cover_title(t):
    # 쉼표 뒤에서 줄을 바꾸고, 마지막 덩어리를 주황색으로 강조
    head, _, tail = t.partition(",")
    if not tail:
        return esc(t)
    return f"{esc(head)},<br><em>{keep(tail.strip())}</em>"


def build_html(cards):
    out = []
    c = cards[0]
    out.append(f"""<section class="card cover" id="c1"><div class="in">
  <div class="kicker">{esc(c.get('작은 글씨'))}</div>
  <h1>{cover_title(c.get('제목', ''))}</h1>
  <div class="sub">{esc(c.get('부제')).replace(', ', ',<br>')}</div>
</div>{foot(1)}</section>""")
    for i, c in enumerate(cards[1:4], start=2):
        n = i - 1
        art = ART.get(c.get("그림", ""), "")
        out.append(f"""<section class="card point" id="c{i}"><div class="in">
  <div class="num"><span>{n}</span>CHECK {n:02d}</div>
  <h2>{keep(c.get('제목'))}</h2>
  {art}
  <div class="body">{sentences(c.get('본문', ''))}</div>
</div>{foot(i)}</section>""")
    c = cards[4]
    checks = "".join(f'<div class="check"><i>✓</i>{esc(x.strip())}</div>' for x in c.get("한 줄 정리", "").split("·"))
    out.append(f"""<section class="card outro" id="c5"><div class="in">
  <h2>{cover_title(c.get("제목", "겨울 백패킹, 이것만 기억하기!"))}</h2>
  <div class="checks">{checks}</div>
  <div class="save"><span class="bm"></span>{esc(c.get('마무리'))}</div>
</div>{foot(5)}</section>""")
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>카드뉴스</title>
<style>{CSS}</style></head><body>{''.join(out)}</body></html>"""


def main():
    cards = parse_script(HERE / "카드뉴스.md")
    assert len(cards) == TOTAL, f"대본에서 카드 {len(cards)}장을 찾았습니다 (5장이어야 함)"
    page_file = HERE / "cards.html"
    page_file.write_text(build_html(cards), encoding="utf-8")
    (HERE / "cards").mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 1180, "height": 1400}, device_scale_factor=1)
        pg.goto(page_file.as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        for i in range(1, TOTAL + 1):
            path = HERE / "cards" / f"{i:02d}.png"
            pg.locator(f"#c{i}").screenshot(path=str(path))
            print("저장:", path.relative_to(HERE))
        b.close()


if __name__ == "__main__":
    main()

"""AI 배경 그림(images/초대장_배경.jpg) 위에 초대장 글자를 코드로 얹어 초대장.png를 만든다.
AI 그림에 한글을 직접 그리게 하면 글자가 깨지므로, 글자는 Pillow로 그린다.
사용법: python make_invite.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
BG = HERE / "images" / "초대장_배경.jpg"
OUT = HERE / "초대장.png"
BOLD = "C:/Windows/Fonts/malgunbd.ttf"
REG = "C:/Windows/Fonts/malgun.ttf"

TITLE = "가족 연말 모임"
DATE = "12월 26일 토요일 저녁 6시"
PLACE = "신사역 근처  ·  장소는 단톡방 투표로!"
KICKER = "YEAR-END PARTY 2026"
BOTTOM = ["올 한 해도 수고 많으셨어요", "따뜻한 저녁 함께해요"]
GOLD = (245, 205, 120)
CREAM = (255, 246, 230)

img = Image.open(BG).convert("RGB")
W, H = img.size

# 위·아래를 어둡게 해서 글자가 잘 보이게
shade = Image.new("L", (1, H))
for y in range(H):
    t = y / H
    a = 0
    if t < 0.46:
        a = int(215 * (1 - t / 0.46) ** 1.1)
    elif t > 0.80:
        a = int(190 * ((t - 0.80) / 0.20) ** 1.2)
    shade.putpixel((0, y), a)
shade = shade.resize((W, H))
img = Image.composite(Image.new("RGB", (W, H), (10, 12, 20)), img, shade)

d = ImageDraw.Draw(img)


def font(path, size):
    return ImageFont.truetype(path, size)


def center(text, y, f, fill, spacing=0, glow=None):
    """가운데 정렬로 글자를 그린다. glow 색을 주면 뒤에 은은한 빛을 깐다."""
    if spacing:
        widths = [d.textlength(c, font=f) for c in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = (W - total) / 2
        for c, w in zip(text, widths):
            d.text((x, y), c, font=f, fill=fill)
            x += w + spacing
        return
    w = d.textlength(text, font=f)
    x = (W - w) / 2
    if glow:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((x, y), text, font=f, fill=glow)
        layer = layer.filter(ImageFilter.GaussianBlur(18))
        img.paste(layer, (0, 0), layer)
    d.text((x, y), text, font=f, fill=fill, stroke_width=2, stroke_fill=(30, 20, 15))


s = W / 1000  # 그림 크기에 맞춰 글자 크기 조절
center(KICKER, int(70 * s), font(BOLD, int(30 * s)), GOLD, spacing=int(8 * s))
d.line([(W * 0.38, int(122 * s)), (W * 0.62, int(122 * s))], fill=GOLD, width=max(2, int(2 * s)))
center(TITLE, int(140 * s), font(BOLD, int(110 * s)), CREAM, glow=(255, 200, 110, 200))
center(DATE, int(285 * s), font(BOLD, int(52 * s)), GOLD)
center(PLACE, int(360 * s), font(BOLD, int(36 * s)), CREAM)
center(BOTTOM[0], H - int(175 * s), font(BOLD, int(46 * s)), CREAM)
center(BOTTOM[1], H - int(105 * s), font(BOLD, int(46 * s)), GOLD)

img.save(OUT, optimize=True)
print("저장:", OUT.name, img.size)

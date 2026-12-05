import csv, sys, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

src, out = sys.argv[1], sys.argv[2]
with open(src, encoding="utf-8-sig") as f:
    data = list(csv.DictReader(f))

F = "Arial"
hdr_font = Font(name=F, bold=True, color="FFFFFF")
hdr_fill = PatternFill("solid", fgColor="305496")
body = Font(name=F)
bold = Font(name=F, bold=True)
thin = Side(style="thin", color="BFBFBF")
box = Border(top=thin, bottom=thin, left=thin, right=thin)
WON = '#,##0"원"'

def header(ws, cols):
    ws.append(cols)
    for c in ws[1]:
        c.font, c.fill, c.border = hdr_font, hdr_fill, box
        c.alignment = Alignment(horizontal="center")

wb = Workbook()
ws = wb.active
ws.title = "내역"
header(ws, ["날짜", "사용처", "카테고리", "금액"])
for r in data:
    ws.append([dt.date.fromisoformat(r["날짜"]), r["사용처"], r["대분류"], int(r["금액(원)"])])
last = ws.max_row
for row in ws.iter_rows(min_row=2, max_row=last):
    for c in row:
        c.font, c.border = body, box
    row[0].number_format = "yyyy-mm-dd"
    row[3].number_format = WON
tot = last + 1
ws.cell(tot, 3, "합계").font = bold
ws.cell(tot, 4, f"=SUM(D2:D{last})").font = bold
ws.cell(tot, 4).number_format = WON
for c in (ws.cell(tot, 3), ws.cell(tot, 4)):
    c.border = box
for col, w in zip("ABCD", (13, 30, 12, 15)):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"

# 시트 2: 카테고리별 합계 (금액 큰 순)
order = {}
for r in data:
    order[r["대분류"]] = order.get(r["대분류"], 0) + int(r["금액(원)"])
cats = sorted(order, key=lambda k: -order[k])

s2 = wb.create_sheet("카테고리별 합계")
header(s2, ["카테고리", "합계", "건수", "비중"])
rng_c, rng_a = f"내역!$C$2:$C${last}", f"내역!$D$2:$D${last}"
n = len(cats)
tr = n + 2
for i, cat in enumerate(cats, start=2):
    s2.cell(i, 1, cat)
    s2.cell(i, 2, f"=SUMIF({rng_c},A{i},{rng_a})").number_format = WON
    s2.cell(i, 3, f"=COUNTIF({rng_c},A{i})")
    s2.cell(i, 4, f"=IF($B${tr}=0,0,B{i}/$B${tr})").number_format = "0.0%"
    for c in s2[i]:
        c.font, c.border = body, box
s2.cell(tr, 1, "총합계")
s2.cell(tr, 2, f"=SUM(B2:B{tr-1})").number_format = WON
s2.cell(tr, 3, f"=SUM(C2:C{tr-1})")
s2.cell(tr, 4, f"=SUM(D2:D{tr-1})").number_format = "0.0%"
for c in s2[tr]:
    c.font, c.border = bold, box
s2.cell(tr + 2, 1, f"확인: 내역 시트 합계와 차이").font = Font(name=F, italic=True, color="7F7F7F")
s2.cell(tr + 2, 2, f"=B{tr}-내역!D{tot}").number_format = WON
s2.cell(tr + 2, 2).font = Font(name=F, italic=True, color="7F7F7F")
for col, w in zip("ABCD", (24, 15, 8, 10)):
    s2.column_dimensions[col].width = w

wb.save(out)
print("rows", last - 1, "cats", n, "total row", tot, "summary total row", tr)

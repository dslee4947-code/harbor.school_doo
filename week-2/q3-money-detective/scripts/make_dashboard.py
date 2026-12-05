"""budget.xlsx(엑셀이 계산해 저장한 값)와 원본 CSV(소분류)로 dashboard.html을 만든다.

사용법: python make_dashboard.py budget.xlsx 2026-11_지출내역.csv dashboard_template.html dashboard.html
"""
import csv, json, sys, datetime as dt
from openpyxl import load_workbook

xlsx, src_csv, tpl, out = sys.argv[1:5]
wb = load_workbook(xlsx, data_only=True)

rows = []
for d, place, cat, amt in wb["내역"].iter_rows(min_row=2, values_only=True):
    if not isinstance(d, (dt.date, dt.datetime)):
        continue  # 합계 행 건너뜀
    rows.append({"date": d.strftime("%Y-%m-%d"), "place": place, "cat": cat, "amt": int(amt)})

# 소분류는 CSV에만 있으므로 같은 순서의 CSV 행에서 붙인다
with open(src_csv, encoding="utf-8-sig") as f:
    src = list(csv.DictReader(f))
assert len(src) == len(rows), "CSV와 엑셀 내역 건수가 다릅니다"
for r, s in zip(rows, src):
    assert (r["date"], r["place"], r["amt"]) == (s["날짜"], s["사용처"], int(s["금액(원)"])), r
    r["sub"] = s["소분류"]

cats = []
for cat, total, cnt, share in wb["카테고리별 합계"].iter_rows(min_row=2, values_only=True):
    if not cat or cat == "총합계" or str(cat).startswith("확인"):
        continue
    cats.append({"cat": cat, "total": int(total), "count": int(cnt), "share": float(share)})
grand = int(next(r[1] for r in wb["카테고리별 합계"].iter_rows(min_row=2, values_only=True) if r[0] == "총합계"))

# ── 인사이트: 범인과 다음 달 작전에 쓰는 숫자 ──
def weekend(r):
    return dt.date.fromisoformat(r["date"]).weekday() >= 5
def total(rs):
    return sum(r["amt"] for r in rs)

food = [r for r in rows if r["cat"] == "식비"]
wk_food = [r for r in food if weekend(r) and r["sub"] in ("장보기", "외식·배달")]
mart_days = {r["date"] for r in wk_food if r["sub"] == "장보기"}
out_days = {r["date"] for r in wk_food if r["sub"] == "외식·배달"}
both_days = sorted(mart_days & out_days)
eat_out = [r for r in wk_food if r["sub"] == "외식·배달"]
weekdays_food = [r for r in food if not weekend(r) and r["sub"] in ("점심", "카페")]

shop = [r for r in rows if r["cat"] == "쇼핑"]
social = [r for r in rows if r["cat"] == "경조사" or r["sub"] == "술·모임"]
fixed_keys = ("주거", "교육", "보험", "통신", "가족", "구독")
fixed = total([r for r in rows if r["cat"] in fixed_keys and r["sub"] != "도서"])

WK_FOOD_GOAL, SHOP_GOAL, SOCIAL_RESERVE = 600000, 200000, 250000
insights = {
    "wkFood": total(wk_food), "wkFoodCount": len(wk_food), "foodTotal": total(food),
    "bothDays": [int(d[8:]) for d in both_days],
    "bothDaysAmt": total([r for r in wk_food if r["date"] in both_days]),
    "eatOut": total(eat_out), "eatOutCount": len(eat_out),
    "weekdayFood": total(weekdays_food), "weekdayFoodCount": len(weekdays_food),
    "shop": total(shop), "shopBig": max(shop, key=lambda r: r["amt"]),
    "social": total(social), "socialCount": len(social),
    "fixed": fixed,
    "goals": {"wkFood": WK_FOOD_GOAL, "shop": SHOP_GOAL, "social": SOCIAL_RESERVE},
}

data = {"rows": rows, "cats": cats, "total": grand, "month": rows[0]["date"][:7], "insights": insights}
html = open(tpl, encoding="utf-8").read().replace("__DATA__", json.dumps(data, ensure_ascii=False))
open(out, "w", encoding="utf-8").write(html)
print("rows", len(rows), "cats", len(cats), "total", grand)
print(json.dumps(insights, ensure_ascii=False, indent=1))

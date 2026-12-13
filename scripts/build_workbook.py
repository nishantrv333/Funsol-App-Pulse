"""Step 4: write excel/funsol_app_pulse.xlsx - the same analysis as live Excel formulas.

Blue cells are data from the CSVs; black cells are formulas, so the workbook recalculates
if you paste in a fresh review export.  Run from the project root after run_analysis.py.
"""
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
os.makedirs("excel", exist_ok=True)
apps = pd.read_csv("data/apps.csv")
rv = pd.read_csv("data/reviews_tagged.csv")

F = "Arial"
BLUE, BLACK = Font(name=F, color="0000FF", size=10), Font(name=F, color="000000", size=10)
HEAD = Font(name=F, bold=True, size=10, color="000000")
YEL = PatternFill("solid", fgColor="FFD936")
LINE = Border(bottom=Side(style="thin", color="BFBFBF"))
wb = Workbook()

def header(ws, cols, widths):
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        cell = ws.cell(row=1, column=i, value=c)
        cell.font, cell.fill, cell.border = HEAD, YEL, LINE
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "B2"

# ------------------------------------------------------------------ README
ws = wb.active; ws.title = "README"
lines = [
    ("Funsol App Pulse - workbook", HEAD),
    ("Independent analysis by Nishant Vatnal of public Google Play data, read 13 Dec 2026 (US storefront unless stated).", BLACK),
    ("", BLACK),
    ("Sheets", HEAD),
    ("Apps      - one row per Funsol app: store listing data (blue) and rating maths (black formulas).", BLACK),
    ("Reviews   - 1,224 unique recent reviews with theme flags (1 = review mentions the theme).", BLACK),
    ("Summary   - per-app review metrics built with COUNTIFS / AVERAGEIFS / INDEX-MATCH on the Reviews sheet.", BLACK),
    ("Themes    - what 1 and 2-star reviews complain about, counted with COUNTIFS.", BLACK),
    ("", BLACK),
    ("Colour key", HEAD),
    ("Blue text = data exported from data/*.csv. Black text = formula. Yellow = header.", BLACK),
    ("To refresh: paste a new review export into Reviews (same columns); Summary and Themes recalculate.", BLACK),
    ("", BLACK),
    ("Sources", HEAD),
    ("Google Play listings and reviews, collected with Firecrawl's Google Play reader; theme flags from scripts/tag_reviews.py.", BLACK),
]
for i, (t, f) in enumerate(lines, 1):
    ws.cell(row=i, column=1, value=t).font = f
ws.column_dimensions["A"].width = 110

# ------------------------------------------------------------------ Apps
ws = wb.create_sheet("Apps")
cols = ["Package", "App", "Account", "Attribution", "Category", "Installs (Play estimate)", "Rating shown",
        "Rating count", "1 star", "2 stars", "3 stars", "4 stars", "5 stars",
        "Histogram total", "1-star share", "Histogram average", "Ratings per 1K installs", "5-star ratings for +0.1"]
header(ws, cols, [34, 30, 22, 11, 15, 14, 10, 12, 10, 10, 10, 10, 11, 12, 10, 11, 11, 12])
for r, a in enumerate(apps.itertuples(index=False), 2):
    vals = [a.package, a.title, a.account, a.confidence, a.category, a.installs_estimate,
            a.rating_avg, a.rating_count, a.h1, a.h2, a.h3, a.h4, a.h5]
    for c, v in enumerate(vals, 1):
        cell = ws.cell(row=r, column=c, value=None if pd.isna(v) else v)
        cell.font = BLUE
    ws.cell(row=r, column=6).number_format = "#,##0"
    ws.cell(row=r, column=7).number_format = "0.00"
    for c in range(8, 14): ws.cell(row=r, column=c).number_format = "#,##0"
    f = {
        14: f'=IF(COUNT(I{r}:M{r})=0,"",SUM(I{r}:M{r}))',
        15: f'=IF(N{r}="","",I{r}/N{r})',
        16: f'=IF(N{r}="","",SUMPRODUCT(I{r}:M{r},{{1,2,3,4,5}})/N{r})',
        17: f'=IF(H{r}="","",H{r}/F{r}*1000)',
        18: f'=IF(N{r}="","",ROUNDUP(N{r}*0.1/(5-(P{r}+0.1)),0))',
    }
    fmt = {14: "#,##0", 15: "0.0%", 16: "0.000", 17: "0.0", 18: "#,##0"}
    for c, formula in f.items():
        cell = ws.cell(row=r, column=c, value=formula); cell.font = BLACK; cell.number_format = fmt[c]
n_apps = len(apps) + 1
ws.cell(row=n_apps + 2, column=1, value="Note: ratings and histograms are the US storefront view. Google shows each country its own star mix scaled to the global count, so do not add histograms across countries.").font = Font(name=F, italic=True, size=9)

# ------------------------------------------------------------------ Reviews
ws = wb.create_sheet("Reviews")
rcols = ["Review ID", "Package", "App", "Stars", "Date (UTC)", "App version", "Replied", "Hours to reply",
         "Ads", "Not working", "Paywall / price", "Positive words, low stars", "TV / device", "Fake / misleading",
         "Slow / battery", "Reply asks for 5 stars", "Review text"]
header(ws, rcols, [38, 30, 28, 7, 12, 10, 8, 9, 6, 8, 9, 10, 8, 9, 8, 9, 80])
flag_cols = ["t_ads", "t_not_working", "t_paywall_price", "star_text_mismatch", "t_compatibility", "t_misleading", "t_performance", "r_asks_5_stars"]
for r, x in enumerate(rv.itertuples(index=False), 2):
    vals = [x.review_id, x.package, x.title, int(x.stars), pd.Timestamp(x.created_utc).tz_convert(None).date(),
            None if pd.isna(x.app_version) else str(x.app_version), int(bool(x.replied)),
            None if pd.isna(x.reply_hours) else float(x.reply_hours)]
    vals += [int(bool(getattr(x, c))) for c in flag_cols] + [x.text]
    for c, v in enumerate(vals, 1):
        cell = ws.cell(row=r, column=c, value=v); cell.font = BLUE
    ws.cell(row=r, column=5).number_format = "dd mmm yyyy"
N = len(rv) + 1
tab = Table(displayName="ReviewsTbl", ref=f"A1:{get_column_letter(len(rcols))}{N}")
tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
ws.add_table(tab)

# ------------------------------------------------------------------ Summary
ws = wb.create_sheet("Summary")
scols = ["Package", "App", "Reviews in sample", "Average stars", "1-2 star share", "Reply rate",
         "Median hours to reply", "Ads share of 1-2 star", "Store rating", "Sample vs store"]
header(ws, scols, [34, 30, 10, 10, 10, 10, 11, 12, 10, 10])
pk = rv.groupby("package")["title"].first().reset_index()
pk = pk.merge(rv.groupby("package").size().rename("n").reset_index()).sort_values("n", ascending=False)
R = f"Reviews!$B$2:$B${N}"
for r, x in enumerate(pk.itertuples(index=False), 2):
    ws.cell(row=r, column=1, value=x.package).font = BLUE
    ws.cell(row=r, column=2, value=x.title).font = BLUE
    f = {
        3: f"=COUNTIFS({R},A{r})",
        4: f"=AVERAGEIFS(Reviews!$D$2:$D${N},{R},A{r})",
        5: f'=COUNTIFS({R},A{r},Reviews!$D$2:$D${N},"<=2")/C{r}',
        6: f"=COUNTIFS({R},A{r},Reviews!$G$2:$G${N},1)/C{r}",
        7: f"=MEDIAN(IF(({R}=A{r})*(Reviews!$H$2:$H${N}>=0)*(Reviews!$H$2:$H${N}<>\"\"),Reviews!$H$2:$H${N}))",
        8: f'=IFERROR(COUNTIFS({R},A{r},Reviews!$D$2:$D${N},"<=2",Reviews!$I$2:$I${N},1)/COUNTIFS({R},A{r},Reviews!$D$2:$D${N},"<=2"),"")',
        9: f'=IFERROR(INDEX(Apps!$G$2:$G${n_apps},MATCH(A{r},Apps!$A$2:$A${n_apps},0)),"")',
        10: f'=IF(I{r}="","",D{r}-I{r})',
    }
    fmt = {3: "#,##0", 4: "0.00", 5: "0.0%", 6: "0.0%", 7: "0.0", 8: "0.0%", 9: "0.00", 10: "+0.00;-0.00;0.00"}
    for c, formula in f.items():
        if c == 7:
            from openpyxl.worksheet.formula import ArrayFormula
            ws[f"G{r}"] = ArrayFormula(f"G{r}", formula)
        else:
            ws.cell(row=r, column=c, value=formula)
        ws.cell(row=r, column=c).font = BLACK; ws.cell(row=r, column=c).number_format = fmt[c]
last = len(pk) + 1
ws.cell(row=last + 1, column=2, value="All reviews").font = HEAD
ws.cell(row=last + 1, column=3, value=f"=SUM(C2:C{last})").font = HEAD
ws.cell(row=last + 1, column=4, value=f"=AVERAGE(Reviews!$D$2:$D${N})").font = HEAD
ws.cell(row=last + 1, column=4).number_format = "0.00"
ws.cell(row=last + 1, column=6, value=f"=SUM(Reviews!$G$2:$G${N})/C{last + 1}").font = HEAD
ws.cell(row=last + 1, column=6).number_format = "0.0%"
ws.cell(row=last + 3, column=1, value="Sample vs store: written reviews run harsher than star-only ratings, so compare apps with each other rather than with zero.").font = Font(name=F, italic=True, size=9)

# ------------------------------------------------------------------ Themes
ws = wb.create_sheet("Themes")
header(ws, ["Theme", "Flag column on Reviews", "1-2 star reviews mentioning it", "Share of 1-2 star reviews"], [30, 22, 18, 16])
themes = [("Too many ads", "I"), ("Does not work / bugs", "J"), ("Paywall / price / refund", "K"),
          ("Positive words, low stars", "L"), ("Device / TV compatibility", "M"), ("Fake / misleading", "N"), ("Slow / battery", "O")]
for r, (t, col) in enumerate(themes, 2):
    ws.cell(row=r, column=1, value=t).font = BLUE
    ws.cell(row=r, column=2, value=f"Reviews!{col}").font = BLUE
    ws.cell(row=r, column=3, value=f'=COUNTIFS(Reviews!$D$2:$D${N},"<=2",Reviews!${col}$2:${col}${N},1)').font = BLACK
    c = ws.cell(row=r, column=4, value=f"=C{r}/$C${len(themes) + 3}"); c.font = BLACK; c.number_format = "0.0%"
t = len(themes) + 3
ws.cell(row=t, column=1, value="All 1-2 star reviews").font = HEAD
ws.cell(row=t, column=3, value=f'=COUNTIF(Reviews!$D$2:$D${N},"<=2")').font = HEAD
ws.cell(row=t + 2, column=1, value="A review can mention several themes, so shares add up to more than 100%.").font = Font(name=F, italic=True, size=9)

wb.save("excel/funsol_app_pulse.xlsx")
print("saved excel/funsol_app_pulse.xlsx")

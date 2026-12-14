"""Builds docs/finance/financial_model.xlsx (MedAtlas 3D, Phase 11). All outputs are formulas."""

import sys

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

OUT = sys.argv[1]
FONT = "Arial"
BLUE = Font(name=FONT, color="0000FF")
BLACK = Font(name=FONT, color="000000")
GREEN = Font(name=FONT, color="008000")
BOLD = Font(name=FONT, bold=True)
TITLE = Font(name=FONT, bold=True, size=14)
HEAD = Font(name=FONT, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3A5F")
YELLOW = PatternFill("solid", fgColor="FFFF00")
SECTION = PatternFill("solid", fgColor="DCE6F1")
THIN = Border(bottom=Side(style="thin", color="999999"))
USD = '$#,##0;($#,##0);"-"'
USD2 = '$#,##0.000;($#,##0.000);"-"'
NUM = '#,##0;(#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'

YEARS = ["2027", "2028", "2029", "2030", "2031"]
SCEN = ["Pessimistik", "Bazaviy", "Optimistik"]

wb = Workbook()


def style_all(ws):
    for row in ws.iter_rows():
        for c in row:
            if c.font is None or c.font.name != FONT:
                c.font = Font(name=FONT, bold=c.font.bold if c.font else False,
                              color=c.font.color if c.font else None, size=c.font.size if c.font else 11)


# ───────────────────────── Qo'llanma
g = wb.active
g.title = "Qo'llanma"
lines = [
    ("MedAtlas 3D — moliyaviy model (5 yil, 3 ssenariy)", TITLE),
    ("Holat: QORALAMA. Barcha sariq kataklar FARAZ — ular tekshirilmagan va pilot/intervyu natijalari bilan almashtiriladi.", BOLD),
    ("", None),
    ("Qanday ishlatiladi", BOLD),
    ("1. Faqat 'Farazlar' varag'idagi ko'k matnli kataklarni o'zgartiring (sariq fon — eng muhim farazlar).", None),
    ("2. 'Hisob' varag'i uch ssenariyni yonma-yon hisoblaydi; 'Xulosa' — asosiy ko'rsatkichlar va grafiklar.", None),
    ("3. Valyuta: AQSh dollari (USD). So'mga o'tkazish uchun 'Farazlar'dagi kursni kiriting (faqat ko'rsatish uchun).", None),
    ("4. Manbasi bor faktlar 'Manbalar' varag'ida va docs/startup/sources.md da (havolalar bilan).", None),
    ("", None),
    ("Rang belgilari", BOLD),
    ("Ko'k matn — qo'lda kiritiladigan qiymat (faraz yoki manbali fakt)", BLUE),
    ("Qora matn — formula", BLACK),
    ("Yashil matn — boshqa varaqqa havola", GREEN),
    ("Sariq fon — asosiy farazlar, birinchi navbatda tekshirilishi kerak", None),
    ("", None),
    ("Muhim cheklovlar", BOLD),
    ("• Bu prognoz, va'da emas. Hech bir raqam o'lchangan bozor ma'lumoti emas, 'Manbalar'dagi faktlar bundan mustasno.", None),
    ("• O'zbekistondagi tibbiyot talabalari soni ochiq manbalarda topilmadi (A1) — model 'top-down' bozor ulushi o'rniga 'bottom-up' (universitetlar × o'rinlar) hisoblaydi.", None),
    ("• Soliq: IT Park rezidentligi faraz qilingan (foyda solig'i 0 %); muddat va shartlar buxgalter/huquqshunos bilan tekshirilsin.", None),
    ("• AI xarajati bir xabar uchun token farazidan hisoblangan; haqiqiy qiymat pullik eval bilan o'lchanadi.", None),
]
for i, (t, f) in enumerate(lines, start=1):
    c = g.cell(row=i, column=1, value=t)
    c.font = f or Font(name=FONT)
g["A14"].fill = YELLOW
g.column_dimensions["A"].width = 130

# ───────────────────────── Farazlar
a = wb.create_sheet("Farazlar")
a["A1"] = "Farazlar (kirish ma'lumotlari)"
a["A1"].font = TITLE
a["A2"] = "Ko'k — kiritiladi; sariq — asosiy farazlar. Ustunlar: B–D ssenariylar yoki E–I yillar."
a["A2"].font = Font(name=FONT, italic=True)

REF = {}  # name -> (row, kind) ; kind 's' scenario cols B..D, 'y' year cols E..I, 'c' constant col B
row = 4


def header(title, cols):
    global row
    a.cell(row=row, column=1, value=title).font = HEAD
    a.cell(row=row, column=1).fill = HEAD_FILL
    for j, h in enumerate(cols, start=2):
        c = a.cell(row=row, column=j, value=h)
        c.font = HEAD
        c.fill = HEAD_FILL
        c.alignment = Alignment(horizontal="center")
    row += 1


def inp(name, label, values, fmt, kind, note, key=False):
    """values: list of 3 (scenario) / 5 (years) / 1 (constant)."""
    global row
    a.cell(row=row, column=1, value=label).font = Font(name=FONT)
    start = 2 if kind in ("s", "c") else 5
    for j, v in enumerate(values):
        c = a.cell(row=row, column=start + j, value=v)
        c.font = BLUE
        c.number_format = fmt
        if key:
            c.fill = YELLOW
    a.cell(row=row, column=10, value=note).font = Font(name=FONT, size=9, color="555555")
    REF[name] = (row, kind)
    row += 1


header("Ssenariy parametrlari", SCEN + ["", "", "", "", "", "Izoh / manba"])
# Universities: new partner universities per year per scenario → stored as 3 rows by year
a.cell(row=row, column=1, value="Yangi hamkor universitetlar (yil bo'yicha) →").font = BOLD
a.cell(row=row, column=5, value="").font = BOLD
for j, y in enumerate(YEARS, start=5):
    c = a.cell(row=row, column=j, value=y)
    c.font = BOLD
    c.alignment = Alignment(horizontal="center")
row += 1
uni = {"Pessimistik": [1, 1, 2, 2, 2], "Bazaviy": [2, 3, 3, 4, 4], "Optimistik": [3, 4, 5, 6, 6]}
for s in SCEN:
    inp(f"new_uni_{s}", f"  {s}: yangi universitetlar (dona)", uni[s], NUM, "y",
        "FARAZ (A3, A6). Jami bozor sig'imi tekshirilmagan: kumulyativ son mamlakatdagi tibbiyot OTM va kollejlari sonidan oshmasligi kerak.",
        key=True)
inp("seats", "Litsenziyalangan o'rinlar / universitet", [300, 500, 700], NUM, "s",
    "FARAZ: 1–2 kurs talabalari (anatomiya o'qitiladigan kurslar).", key=True)
inp("seat_price", "O'rin narxi, $/yil", [6, 10, 14], USD, "s",
    "FARAZ (A3). Narx AI tannarxidan kamida ~4 barobar yuqori bo'lishi kerak ('Hisob'dagi AI xarajati / o'rin). Taqqoslash: Complete Anatomy talaba $74,99/yil (F6).", key=True)
inp("pilot_share", "Birinchi yil bepul pilot ulushi (yilning qismi)", [0.75, 0.5, 0.5], PCT, "s",
    "FARAZ: yangi hamkor birinchi yilda shuncha qismini bepul pilotda o'tkazadi.")
inp("uni_churn", "Universitet churn, %/yil", [0.2, 0.1, 0.05], PCT, "s", "FARAZ (A5).")
inp("free_start", "Yangi bepul foydalanuvchilar, 1-yil", [1000, 3000, 5000], NUM, "s",
    "FARAZ: hamkor universitetlardan tashqari organik ro'yxatdan o'tishlar.", key=True)
inp("free_growth", "Yangi bepul foydalanuvchilar o'sishi, %/yil", [0.3, 0.6, 0.9], PCT, "s", "FARAZ.")
inp("free_churn", "Bepul foydalanuvchilar yo'qolishi, %/yil", [0.5, 0.4, 0.3], PCT, "s", "FARAZ.")
inp("conv", "Bepul → Pro konversiya (faol bepul foydalanuvchilardan)", [0.01, 0.025, 0.04], PCT, "s",
    "FARAZ (A5).", key=True)
inp("pro_price", "Student Pro narxi, $/oy", [2, 3, 4], USD, "s",
    "FARAZ (A2): pilotda narx testi bilan aniqlanadi.", key=True)
inp("intl_start", "Xorijiy tibbiyot talabalari orasida Pro qamrovi, 1-yil", [0.005, 0.01, 0.02], PCT, "s",
    "FARAZ. Baza — 16 476 xorijiy tibbiyot talabasi (FAKT F2); ular ingliz tilida o'qiydi.", key=True)
inp("intl_growth", "Xorijiy talabalar qamrovining yillik o'sishi (foiz punkt)", [0.005, 0.01, 0.015], PCT, "s", "FARAZ.")
inp("intl_price", "Xorijiy talabalar uchun Pro narxi, $/oy", [4, 5, 6], USD, "s", "FARAZ (A2). Taqqoslash: Kenhub $26–39/oy (F7), Complete Anatomy ≈ $6,25/oy (F6).", key=True)
inp("cac_free", "Marketing xarajati / yangi bepul foydalanuvchi, $", [0.5, 0.3, 0.2], USD2, "s", "FARAZ.")
row += 1

header("Umumiy parametrlar", ["Qiymat", "", "", "", "", "", "", "", "Izoh / manba"])
inp("pro_months", "Pro to'lanadigan oylar soni / yil", [6], NUM, "c", "FARAZ: semestrlar va imtihon davrlari.")
inp("active_free", "Faol bepul foydalanuvchilar ulushi", [0.3], PCT, "c", "FARAZ.")
inp("intl_base", "O'zbekistondagi xorijiy tibbiyot talabalari", [16476], NUM, "c", "FAKT F2 (NQAAE). Modelda o'zgarmas deb olingan.")
inp("msg_free", "AI xabarlari / faol bepul foydalanuvchi / oy", [5], NUM, "c", "FARAZ; ilovadagi kunlik limit (AI_DAILY_LIMIT) bilan cheklanadi.")
inp("msg_pro", "AI xabarlari / Pro foydalanuvchi / oy", [40], NUM, "c", "FARAZ.")
inp("msg_seat", "AI xabarlari / universitet o'rni / oy", [15], NUM, "c", "FARAZ.")
inp("active_months", "Faol o'quv oylari / yil", [8], NUM, "c", "FARAZ.")
inp("tok_in", "Kiruvchi tokenlar / AI xabar", [5000], NUM, "c", "FARAZ (A4): tizim prompti + manba bo'laklari + savol.", key=True)
inp("tok_out", "Chiquvchi tokenlar / AI xabar (thinking bilan)", [1200], NUM, "c", "FARAZ (A4).", key=True)
inp("price_in", "Pullik/universitet AI modeli: $ / 1 mln kiruvchi token", [2], USD2, "c", "FAKT F10: Claude Sonnet 5.5 ($2 / $10). Ilovada hozir Opus 5.5 ($4 / $20) — sifat eval bilan solishtirilib tanlanadi.", key=True)
inp("price_out", "Pullik/universitet AI modeli: $ / 1 mln chiquvchi token", [10], USD2, "c", "FAKT F10 (Sonnet 5.5).", key=True)
inp("cache_share", "Kiruvchi tokenlarning keshdan o'qiladigan ulushi", [0.3], PCT, "c", "FARAZ: tizim prompti keshlanadi (prompt caching); manba bo'laklari har savolda boshqa.")
inp("price_cache", "Keshdan o'qish narxi, $ / 1 mln token", [0.1], USD2, "c", "FAKT F10 (Sonnet 5.5 cache read $0,10).")
inp("price_in_free", "Bepul tarif AI modeli: $ / 1 mln kiruvchi token", [0.1], USD2, "c", "FAKT F10: Claude Haiku 5.5 ($0,10 / $0,50, ≤100K tokenli prompt). Sifati o'zbek tilida eval bilan tekshirilsin.", key=True)
inp("price_out_free", "Bepul tarif AI modeli: $ / 1 mln chiquvchi token", [0.5], USD2, "c", "FAKT F10 (Haiku 5.5).")
inp("pay_fee", "To'lov tizimi komissiyasi (B2C)", [0.03], PCT, "c", "FARAZ: to'lov provayderi tarifi bilan tekshirilsin.")
inp("infra_base", "Infratuzilma bazasi, $/oy", [60], USD, "c", "FARAZ: bitta VPS + domen + zaxira (runbook).")
inp("infra_per_k", "Infratuzilma / 1000 ro'yxatdagi foydalanuvchi, $/oy", [8], USD, "c", "FARAZ.")
inp("sales_per_uni", "Sotuv xarajati / yangi universitet, $", [1500], USD, "c", "FARAZ: tashriflar, demo, pilot qo'llab-quvvatlash.")
inp("legal", "Yuridik va buxgalteriya, $/yil", [4000], USD, "c", "FARAZ.")
inp("contingency", "Kutilmagan xarajatlar zaxirasi (operatsion xarajatlarga %)", [0.1], PCT, "c", "FARAZ.")
inp("tax", "Foyda solig'i stavkasi", [0.0], PCT, "c", "FAKT F9 (IT Park rezidenti, 0 %) — muddat va shartlar tekshirilsin. Rezident bo'lmasa o'zgartiring.", key=True)
inp("cash0", "Boshlang'ich pul mablag'i, $", [0], USD, "c", "Foydalanuvchi kiritadi.")
inp("fx", "Kurs: 1 $ = … so'm (faqat ko'rsatish uchun)", [0], NUM, "c", "Foydalanuvchi kiritadi (Markaziy bank kursi, sana bilan). 0 = so'mda ko'rsatilmaydi.")
row += 1

header("Jamoa (oylik xarajat va yil bo'yicha shtat birligi)", ["$/oy", "", ""] + YEARS + ["Izoh / manba"])
team = [
    ("t_dev", "Full-stack dasturchi (asoschi)", 1500, [1, 1, 1, 1, 1]),
    ("t_dev2", "Qo'shimcha dasturchi", 1200, [0, 1, 1, 2, 2]),
    ("t_expert", "Anatomiya eksperti (qisman bandlik)", 500, [1, 1, 1, 2, 2]),
    ("t_sales", "Hamkorlik / sotuv menejeri", 900, [0, 1, 1, 2, 2]),
    ("t_design", "Dizayner / 3D mutaxassis (qisman)", 600, [0.5, 0.5, 1, 1, 1]),
    ("t_support", "Qo'llab-quvvatlash / kontent menejeri", 600, [0, 0, 1, 1, 2]),
]
TEAM_ROWS = []
for key, label, cost, heads in team:
    a.cell(row=row, column=1, value=label).font = Font(name=FONT)
    c = a.cell(row=row, column=2, value=cost)
    c.font = BLUE
    c.number_format = USD
    c.fill = YELLOW
    for j, h in enumerate(heads, start=5):
        hc = a.cell(row=row, column=j, value=h)
        hc.font = BLUE
        hc.number_format = "0.0"
    a.cell(row=row, column=10,
           value="FARAZ: mahalliy maosh bozori tekshirilmagan; JShDS (rezident 7,5 %) shu summaga kiritilgan deb hisoblanadi.").font = Font(name=FONT, size=9, color="555555")
    TEAM_ROWS.append(row)
    row += 1
row += 1
header("Kontent va mahsulot (yil bo'yicha, $)", ["", "", ""] + YEARS + ["Izoh / manba"])
inp("content", "Kontent: ekspert tekshiruvi, tarjimalar, yangi mintaqalar", [6000, 10000, 15000, 20000, 25000], USD, "y",
    "FARAZ: muchalardan keyin boshqa tizimlar (mushaklar, organlar) va ru/qoraqalpoq tillari.")
inp("models3d", "3D modellar (litsenziya yoki buyurtma)", [3000, 8000, 12000, 15000, 15000], USD, "y",
    "FARAZ: ochiq litsenziyalar yetmaganda buyurtma (Discovery §13).")
inp("events", "Konferensiyalar, hackathon, universitet tadbirlari", [1000, 3000, 5000, 6000, 8000], USD, "y", "FARAZ.")

for col, w in zip("ABCDEFGHIJ", [58, 14, 14, 14, 12, 12, 12, 12, 12, 90]):
    a.column_dimensions[col].width = w
a.freeze_panes = "B4"


def A(name, scen_idx=None, year_idx=None):
    """Absolute reference to an assumption cell for the 'Hisob' sheet (green: other sheet)."""
    r, kind = REF[name]
    if kind == "s":
        col = L(2 + scen_idx)
    elif kind == "y":
        col = L(5 + year_idx)
    else:
        col = "B"
    return f"Farazlar!${col}${r}"


# ───────────────────────── Hisob
h = wb.create_sheet("Hisob")
h["A1"] = "Hisob-kitob (USD, yil bo'yicha) — uchala ssenariy"
h["A1"].font = TITLE
h["A2"] = "Faqat formulalar. Kiritish 'Farazlar' varag'ida."
h["A2"].font = Font(name=FONT, italic=True)
for col, w in zip("ABCDEFG", [52, 14, 14, 14, 14, 14, 40]):
    h.column_dimensions[col].width = w

YC = ["B", "C", "D", "E", "F"]  # year columns
ROWS = {}  # (scenario, key) -> row
r = 4
for si, s in enumerate(SCEN):
    h.cell(row=r, column=1, value=f"Ssenariy: {s}").font = HEAD
    h.cell(row=r, column=1).fill = HEAD_FILL
    for j, y in enumerate(YEARS):
        c = h.cell(row=r, column=2 + j, value=y)
        c.font = HEAD
        c.fill = HEAD_FILL
        c.alignment = Alignment(horizontal="center")
    r += 1

    def line(key, label, fn, fmt, bold=False, section=False):
        """fn(j, col, prev_col) -> formula string for year index j."""
        global r
        ROWS[(s, key)] = r
        h.cell(row=r, column=1, value=label).font = BOLD if bold else Font(name=FONT)
        if section:
            for cc in range(1, 7):
                h.cell(row=r, column=cc).fill = SECTION
        for j, col in enumerate(YC):
            prev = YC[j - 1] if j else None
            c = h.cell(row=r, column=2 + j, value=fn(j, col, prev))
            refs_other = "Farazlar!" in str(c.value) and not any(op in str(c.value) for op in "+-*/(")
            c.font = Font(name=FONT, bold=bold, color="008000" if refs_other else "000000")
            c.number_format = fmt
        ROWS[(s, key)] = r
        r += 1

    R = lambda k: ROWS[(s, k)]  # noqa: E731

    # Universities
    line("new_uni", "Yangi hamkor universitetlar", lambda j, c, p: f"={A(f'new_uni_{s}', year_idx=j)}", NUM)
    line("uni_end", "Faol universitetlar (yil oxiri)",
         lambda j, c, p: f"={c}{R('new_uni')}" if j == 0 else f"={p}{R('uni_end')}*(1-{A('uni_churn', si)})+{c}{R('new_uni')}", '#,##0.0;(#,##0.0);"-"')
    line("paying_uni", "To'lovchi universitetlar (ekvivalent, pilot ulushi chegirilgan)",
         lambda j, c, p: f"={c}{R('uni_end')}-{c}{R('new_uni')}*{A('pilot_share', si)}", '#,##0.0;(#,##0.0);"-"')
    line("seats", "Litsenziyalangan o'rinlar (faol)", lambda j, c, p: f"={c}{R('uni_end')}*{A('seats', si)}", NUM)
    line("rev_b2b", "Daromad: universitet litsenziyalari", lambda j, c, p: f"={c}{R('paying_uni')}*{A('seats', si)}*{A('seat_price', si)}", USD, bold=True)
    # B2C
    line("free_new", "Yangi bepul foydalanuvchilar",
         lambda j, c, p: f"={A('free_start', si)}" if j == 0 else f"={p}{R('free_new')}*(1+{A('free_growth', si)})", NUM)
    line("free_end", "Ro'yxatdagi bepul foydalanuvchilar (yil oxiri)",
         lambda j, c, p: f"={c}{R('free_new')}" if j == 0 else f"={p}{R('free_end')}*(1-{A('free_churn', si)})+{c}{R('free_new')}", NUM)
    line("active_free", "Faol bepul foydalanuvchilar", lambda j, c, p: f"={c}{R('free_end')}*{A('active_free')}", NUM)
    line("pro", "Student Pro obunachilar", lambda j, c, p: f"={c}{R('active_free')}*{A('conv', si)}", NUM)
    line("rev_b2c", "Daromad: Student Pro (mahalliy)", lambda j, c, p: f"={c}{R('pro')}*{A('pro_price', si)}*{A('pro_months')}", USD, bold=True)
    line("intl_share", "Xorijiy talabalar qamrovi, %",
         lambda j, c, p: f"={A('intl_start', si)}" if j == 0 else f"={p}{R('intl_share')}+{A('intl_growth', si)}", PCT)
    line("intl", "Xorijiy talabalar — Pro obunachilar", lambda j, c, p: f"={A('intl_base')}*{c}{R('intl_share')}", NUM)
    line("rev_intl", "Daromad: xorijiy talabalar Pro", lambda j, c, p: f"={c}{R('intl')}*{A('intl_price', si)}*{A('active_months')}", USD, bold=True)
    line("revenue", "JAMI DAROMAD", lambda j, c, p: f"={c}{R('rev_b2b')}+{c}{R('rev_b2c')}+{c}{R('rev_intl')}", USD, bold=True, section=True)
    # COGS
    line("ai_cost_msg", "AI xarajati / xabar, pullik tarif ($)",
         lambda j, c, p: f"=({A('tok_in')}*((1-{A('cache_share')})*{A('price_in')}+{A('cache_share')}*{A('price_cache')})+{A('tok_out')}*{A('price_out')})/1000000", USD2)
    line("ai_cost_free", "AI xarajati / xabar, bepul tarif ($)",
         lambda j, c, p: f"=({A('tok_in')}*{A('price_in_free')}+{A('tok_out')}*{A('price_out_free')})/1000000", USD2)
    line("msgs", "AI xabarlari / yil, pullik (Pro + universitet)",
         lambda j, c, p: f"=(({c}{R('pro')}+{c}{R('intl')})*{A('msg_pro')}+{c}{R('seats')}*{A('msg_seat')})*{A('active_months')}", NUM)
    line("msgs_free", "AI xabarlari / yil, bepul",
         lambda j, c, p: f"={c}{R('active_free')}*{A('msg_free')}*{A('active_months')}", NUM)
    line("ai", "Xarajat: AI (LLM)", lambda j, c, p: f"={c}{R('msgs')}*{c}{R('ai_cost_msg')}+{c}{R('msgs_free')}*{c}{R('ai_cost_free')}", USD)
    line("ai_per_seat", "AI xarajati / universitet o'rni / yil ($)",
         lambda j, c, p: f"={A('msg_seat')}*{A('active_months')}*{c}{R('ai_cost_msg')}", USD2)
    line("infra", "Xarajat: infratuzilma",
         lambda j, c, p: f"=({A('infra_base')}+({c}{R('free_end')}+{c}{R('seats')})/1000*{A('infra_per_k')})*12", USD)
    line("fees", "Xarajat: to'lov komissiyasi", lambda j, c, p: f"=({c}{R('rev_b2c')}+{c}{R('rev_intl')})*{A('pay_fee')}", USD)
    line("cogs", "Tannarx jami", lambda j, c, p: f"={c}{R('ai')}+{c}{R('infra')}+{c}{R('fees')}", USD, bold=True)
    line("gross", "Yalpi foyda", lambda j, c, p: f"={c}{R('revenue')}-{c}{R('cogs')}", USD, bold=True, section=True)
    line("gm", "Yalpi marja, %", lambda j, c, p: f"=IF({c}{R('revenue')}=0,0,{c}{R('gross')}/{c}{R('revenue')})", PCT)
    # Opex
    team_terms = "+".join(f"Farazlar!$B${tr}*Farazlar!{{Y}}${tr}" for tr in TEAM_ROWS)
    line("team", "Operatsion: jamoa",
         lambda j, c, p: "=(" + team_terms.replace("{Y}", "$" + L(5 + j)) + ")*12", USD)
    line("marketing", "Operatsion: marketing (B2C)", lambda j, c, p: f"={c}{R('free_new')}*{A('cac_free', si)}", USD)
    line("sales", "Operatsion: universitet sotuvi", lambda j, c, p: f"={c}{R('new_uni')}*{A('sales_per_uni')}", USD)
    line("content", "Operatsion: kontent va 3D",
         lambda j, c, p: f"={A('content', year_idx=j)}+{A('models3d', year_idx=j)}+{A('events', year_idx=j)}", USD)
    line("legal", "Operatsion: yuridik va buxgalteriya", lambda j, c, p: f"={A('legal')}", USD)
    line("reserve", "Operatsion: zaxira",
         lambda j, c, p: f"=({c}{R('team')}+{c}{R('marketing')}+{c}{R('sales')}+{c}{R('content')}+{c}{R('legal')})*{A('contingency')}", USD)
    line("opex", "Operatsion xarajatlar jami",
         lambda j, c, p: f"={c}{R('team')}+{c}{R('marketing')}+{c}{R('sales')}+{c}{R('content')}+{c}{R('legal')}+{c}{R('reserve')}", USD, bold=True)
    line("ebitda", "EBITDA", lambda j, c, p: f"={c}{R('gross')}-{c}{R('opex')}", USD, bold=True, section=True)
    line("ebitda_pos", "EBITDA ijobiymi (1 = ha)", lambda j, c, p: f"=IF({c}{R('ebitda')}>0,1,0)", NUM)
    line("taxes", "Foyda solig'i", lambda j, c, p: f"=MAX(0,{c}{R('ebitda')})*{A('tax')}", USD)
    line("net", "Sof pul oqimi", lambda j, c, p: f"={c}{R('ebitda')}-{c}{R('taxes')}", USD, bold=True)
    line("cash", "Pul qoldig'i (kumulyativ, moliyalashtirishsiz)",
         lambda j, c, p: f"={A('cash0')}+{c}{R('net')}" if j == 0 else f"={p}{R('cash')}+{c}{R('net')}", USD, bold=True)
    r += 1

# ───────────────────────── Xulosa
x = wb.create_sheet("Xulosa", 1)
x["A1"] = "Xulosa — asosiy ko'rsatkichlar (FARAZLARGA asoslangan prognoz)"
x["A1"].font = TITLE
x["A2"] = "Raqamlar 'Farazlar'dan formulalar orqali; ular tekshirilmagan. Investorga ko'rsatishda ssenariy va farazlar bilan birga bering."
x["A2"].font = Font(name=FONT, italic=True)
for col, w in zip("ABCDEFG", [46, 14, 14, 14, 14, 14, 30]):
    x.column_dimensions[col].width = w

r = 4
x.cell(row=r, column=1, value="Ko'rsatkich").font = HEAD
x.cell(row=r, column=1).fill = HEAD_FILL
for j, s in enumerate(SCEN, start=2):
    c = x.cell(row=r, column=j, value=s)
    c.font = HEAD
    c.fill = HEAD_FILL
    c.alignment = Alignment(horizontal="center")
r += 1


def H(s, key, col):
    return f"Hisob!${col}${ROWS[(s, key)]}"


summary = [
    ("Daromad, 2027 ($)", lambda s: f"={H(s, 'revenue', 'B')}", USD),
    ("Daromad, 2029 ($)", lambda s: f"={H(s, 'revenue', 'D')}", USD),
    ("Daromad, 2031 ($)", lambda s: f"={H(s, 'revenue', 'F')}", USD),
    ("Universitet litsenziyalari ulushi, 2031", lambda s: f"=IF({H(s, 'revenue', 'F')}=0,0,{H(s, 'rev_b2b', 'F')}/{H(s, 'revenue', 'F')})", PCT),
    ("Faol universitetlar, 2031", lambda s: f"={H(s, 'uni_end', 'F')}", '#,##0.0'),
    ("Student Pro obunachilar (mahalliy + xorijiy), 2031", lambda s: f"={H(s, 'pro', 'F')}+{H(s, 'intl', 'F')}", NUM),
    ("Yalpi marja, 2031", lambda s: f"={H(s, 'gm', 'F')}", PCT),
    ("EBITDA, 2031 ($)", lambda s: f"={H(s, 'ebitda', 'F')}", USD),
    ("Kumulyativ EBITDA, 5 yil ($)", lambda s: f"=SUM(Hisob!$B${ROWS[(s, 'ebitda')]}:$F${ROWS[(s, 'ebitda')]})", USD),
    ("Moliyalashtirish ehtiyoji (eng past pul qoldig'i, $)",
     lambda s: f"=MAX(0,-MIN(Hisob!$B${ROWS[(s, 'cash')]}:$F${ROWS[(s, 'cash')]}))", USD),
    ("Birinchi ijobiy EBITDA yili",
     lambda s: "=IFERROR(INDEX(Hisob!$B$4:$F$4,MATCH(1,Hisob!$B${0}:$F${0},0)),\"5 yil ichida yo'q\")".format(ROWS[(s, 'ebitda_pos')]), "@"),
    ("AI xarajati / xabar, pullik tarif ($)", lambda s: f"={H(s, 'ai_cost_msg', 'B')}", USD2),
    ("AI xarajati / universitet o'rni / yil ($)", lambda s: f"={H(s, 'ai_per_seat', 'B')}", USD2),
    ("Moliyalashtirish ehtiyoji: birinchi 18 oy (taxminan, $)",
     lambda s: f"=MAX(0,-({H(s, 'net', 'B')}+{H(s, 'net', 'C')}/2))", USD),
    ("Daromad 2031, mln so'm (kurs kiritilgan bo'lsa)",
     lambda s: f"=IF(Farazlar!$B${REF['fx'][0]}=0,\"kurs kiritilmagan\",{H(s, 'revenue', 'F')}*Farazlar!$B${REF['fx'][0]}/1000000)", '#,##0.0'),
]
SUMROW = {}
for label, fn, fmt in summary:
    x.cell(row=r, column=1, value=label).font = Font(name=FONT)
    for j, s in enumerate(SCEN, start=2):
        c = x.cell(row=r, column=j, value=fn(s))
        c.font = GREEN if fn(s).count("Hisob!") == 1 and fn(s).startswith("=Hisob") else BLACK
        c.number_format = fmt
        c.alignment = Alignment(horizontal="right")
    SUMROW[label] = r
    r += 1

# chart data block: revenue and EBITDA by year per scenario
r += 1
x.cell(row=r, column=1, value="Grafik uchun: daromad ($)").font = BOLD
chart_top = r
for j, y in enumerate(YEARS, start=2):
    x.cell(row=r, column=j, value=y).font = BOLD
r += 1
for s in SCEN:
    x.cell(row=r, column=1, value=s).font = Font(name=FONT)
    for j, col in enumerate(YC, start=2):
        c = x.cell(row=r, column=j, value=f"={H(s, 'revenue', col)}")
        c.font = GREEN
        c.number_format = USD
    r += 1
rev_rows = (chart_top + 1, r - 1)
r += 1
x.cell(row=r, column=1, value="Grafik uchun: pul qoldig'i, moliyalashtirishsiz ($)").font = BOLD
cash_top = r
for j, y in enumerate(YEARS, start=2):
    x.cell(row=r, column=j, value=y).font = BOLD
r += 1
for s in SCEN:
    x.cell(row=r, column=1, value=s).font = Font(name=FONT)
    for j, col in enumerate(YC, start=2):
        c = x.cell(row=r, column=j, value=f"={H(s, 'cash', col)}")
        c.font = GREEN
        c.number_format = USD
    r += 1
cash_rows = (cash_top + 1, r - 1)

bc = BarChart()
bc.type = "col"
bc.title = "Daromad prognozi ($, faraz)"
bc.y_axis.title = "$"
data = Reference(x, min_col=1, max_col=6, min_row=rev_rows[0], max_row=rev_rows[1])
bc.add_data(data, from_rows=True, titles_from_data=True)
bc.set_categories(Reference(x, min_col=2, max_col=6, min_row=chart_top))
bc.roundedCorners = False
bc.legend.overlay = False
bc.title.overlay = False
bc.y_axis.title.overlay = False
bc.x_axis.delete = False
bc.y_axis.delete = False
bc.height, bc.width = 8, 16
x.add_chart(bc, "H4")

lc = LineChart()
lc.title = "Pul qoldig'i, moliyalashtirishsiz ($, faraz)"
lc.add_data(Reference(x, min_col=1, max_col=6, min_row=cash_rows[0], max_row=cash_rows[1]), from_rows=True, titles_from_data=True)
lc.set_categories(Reference(x, min_col=2, max_col=6, min_row=cash_top))
lc.roundedCorners = False
lc.legend.overlay = False
lc.title.overlay = False
lc.x_axis.delete = False
lc.y_axis.delete = False
lc.height, lc.width = 8, 16
x.add_chart(lc, "H22")

# ───────────────────────── Manbalar
m = wb.create_sheet("Manbalar")
m["A1"] = "Manbasi bor faktlar (tekshirilgan: 2026-12-14). To'liq ro'yxat: docs/startup/sources.md"
m["A1"].font = TITLE
src = [
    ("#", "Fakt", "Qiymat", "Manba"),
    ("F1", "Oliy ta'lim talabalari, 2025/26", "≈ 1,535 mln", "https://oz.sputniknews.uz/20260621/talabalar-soni-15-milliondan-oshdi-58480242.html"),
    ("F2", "Tibbiyotda o'qiyotgan xorijiy talabalar", "16 476", "https://nqaae.uz/en/news/students-from-more-than-50-countries-are-studying-in-uzbekistan"),
    ("F5", "YaIM aholi jon boshiga, 2025", "$3 968", "https://data.worldbank.org/?locations=UZ-XN"),
    ("F6", "Complete Anatomy talaba", "$74,99/yil", "https://store.3d4medical.com/complete-anatomy/license/student"),
    ("F7", "Kenhub Premium", "$39/oy dan", "https://www.kenhub.com/en/library/help/what-are-the-available-pricing-and-payment-options"),
    ("F9", "IT Park rezidenti: foyda solig'i 0 %, JShDS 7,5 %", "muddat tekshirilsin", "https://outsource.gov.uz/en/media/tax-incentives-for-startups-and-foreign-investors-in-uzbekistans-it-sector"),
    ("F10", "Claude Opus 5.5 / Sonnet 5.5 / Haiku 5.5", "$4/$20 · $2/$10 (cache $0,10) · $0,10/$0,50 per 1M token", "Anthropic model hujjatlari, 2026-12"),
    ("F11", "Voyage voyage-4", "$0,06 per 1M token", "https://docs.voyageai.com/docs/pricing"),
]
for i, rowv in enumerate(src, start=3):
    for j, v in enumerate(rowv, start=1):
        c = m.cell(row=i, column=j, value=v)
        c.font = HEAD if i == 3 else (BLUE if j == 3 else Font(name=FONT))
        if i == 3:
            c.fill = HEAD_FILL
for col, w in zip("ABCD", [6, 50, 24, 100]):
    m.column_dimensions[col].width = w

a.cell(row=REF["seat_price"][0], column=2).comment = Comment("Faraz. Taqqoslash uchun: Complete Anatomy talaba litsenziyasi $74,99/yil (Manbalar F6).", "MedAtlas")
a.cell(row=REF["tok_in"][0], column=2).comment = Comment("Faraz; pullik eval bilan o'lchanadi (sources.md A4).", "MedAtlas")

for ws in wb.worksheets:
    for rowc in ws.iter_rows():
        for c in rowc:
            if c.font.name != FONT:
                c.font = Font(name=FONT, bold=c.font.bold, italic=c.font.italic, size=c.font.size, color=c.font.color)

wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("saved", OUT, "rows per scenario:", len([k for k in ROWS if k[0] == "Bazaviy"]))

"""
04_build_excel_workbook.py
--------------------------
Step 4 of the pipeline. Builds excel/Retention_Budget_Optimizer.xlsx from the
CSVs that MySQL produced (powerbi/data/customer_360.csv).

The workbook is formula-driven: change a blue cell on the 'Assumptions' sheet
(budget, margin, offer cost, save rate) and everything recalculates.

Sheets
  Guide             what the workbook is and how to use it
  Assumptions       every input in one place + a worked example
  Budget_Simulator  results for the chosen budget, scenarios, sensitivity
  Target_List       top 4,000 customers with live net-benefit and rank
  Segment_Analysis  churn by segment + risk x value grids (formulas)
  Data              customer data exported from MySQL (values)

Run:  python python/04_build_excel_workbook.py
Then recalculate once so values are stored (Excel does this automatically
when you open the file).
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

import config as cfg

FONT = "Arial"
NAVY = "1F3A5F"
LIGHT = "EAF1F8"
INPUT_FILL = PatternFill("solid", fgColor="FFF9DB")      # pale yellow = editable
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
BAND_FILL = PatternFill("solid", fgColor=LIGHT)
thin = Side(style="thin", color="C9D3DF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_HEAD = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=16, bold=True, color=NAVY)
F_SUB = Font(name=FONT, size=10, italic=True, color="5A6B7D")
F_INPUT = Font(name=FONT, size=10, color="0000FF")        # blue = input
F_SECTION = Font(name=FONT, size=12, bold=True, color=NAVY)

USD = '$#,##0;($#,##0);"-"'
USD2 = '$#,##0.00;($#,##0.00);"-"'
PCT = '0.0%'
INT = '#,##0'
MULT = '0.00"x"'

POOL = 4000                      # customers carried into Target_List
TL_LAST = POOL + 1               # last data row on Target_List
DATA_LAST = None                 # set once data is loaded



def style_header(ws, row, first_col, last_col):
    for c in range(first_col, last_col + 1):
        cell = ws.cell(row=row, column=c)
        cell.font, cell.fill = F_HEAD, HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BOX


def put(ws, ref, value, font=F_BASE, fmt=None, fill=None, align=None, border=False):
    c = ws[ref]
    c.value = value
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if align:
        c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    if border:
        c.border = BOX
    return c


def set_widths(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


# ----------------------------------------------------------------------------
def sheet_guide(wb):
    ws = wb.active
    ws.title = "Guide"
    ws.sheet_view.showGridLines = False
    set_widths(ws, {"A": 3, "B": 24, "C": 90})
    put(ws, "B2", "Retention Budget Optimizer", F_TITLE)
    put(ws, "B3", "Telco churn project: which customers should we save, and what should we spend?", F_SUB)

    rows = [
        ("The question", "With a fixed retention budget, which customers should get which offer to earn the highest return?"),
        ("The idea", "Rank every customer by expected NET benefit = (churn probability x offer save rate x 12-month customer value) minus the offer cost. Work down the list until the budget runs out."),
        ("Data", "IBM Telco Customer Churn dataset (7,043 customers). Churn probabilities come from a logistic regression (python/01). Joins and views were built in MySQL (sql/)."),
        ("How to use", "1) Go to 'Assumptions' and change any yellow cell with blue text (budget, margin, offer cost, save rate).  2) Read the results on 'Budget_Simulator'.  3) See exactly who is targeted on 'Target_List'."),
        ("Colour code", "Blue text on yellow = input you can change.  Black = formula or data.  Do not type over black cells."),
        ("IMPORTANT", "Save rates and offer costs are ASSUMPTIONS. The dataset has no past campaign results. Test them with a small A/B campaign before trusting the dollar figures. 'Break-even save-rate multiplier' on Budget_Simulator shows how wrong they can be before the campaign stops paying off."),
        ("Currency", "US dollars (the source dataset is in USD)."),
    ]
    r = 5
    for k, v in rows:
        put(ws, f"B{r}", k, F_BOLD, align="left")
        put(ws, f"C{r}", v, F_BASE, align="left")
        ws.row_dimensions[r].height = 46 if len(v) > 110 else 30
        r += 1

    r += 1
    put(ws, f"B{r}", "Sheets", F_SECTION)
    r += 1
    for k, v in [("Assumptions", "All inputs + a worked example of the maths"),
                 ("Budget_Simulator", "Results for your budget, 6 budget scenarios, sensitivity to save rate"),
                 ("Target_List", "Top 4,000 customers with live net benefit, rank and 'targeted?' flag"),
                 ("Segment_Analysis", "Churn by segment and the risk x value grids; cross-check against MySQL"),
                 ("Data", "Customer data exported from MySQL (values)")]:
        put(ws, f"B{r}", k, F_BOLD)
        put(ws, f"C{r}", v)
        r += 1


# ----------------------------------------------------------------------------
def sheet_assumptions(wb):
    ws = wb.create_sheet("Assumptions")
    ws.sheet_view.showGridLines = False
    set_widths(ws, {"A": 30, "B": 40, "C": 40, "D": 22, "E": 20})
    put(ws, "A1", "Assumptions", F_TITLE)
    put(ws, "A2", "Yellow cells with blue text are inputs. Change them and every sheet updates.", F_SUB)

    put(ws, "A3", "Global assumptions", F_SECTION)
    glob = [
        (4, "Gross margin", 0.60, PCT, "Share of revenue that is profit. Assumption."),
        (5, "Horizon (months)", 12, INT, "We value each customer over the next 12 months."),
        (6, "Retention budget (USD)", 25000, USD, "Total money available for offers."),
        (7, "Save-rate multiplier", 1.0, '0.00', "1.00 = base case. 0.50 = offers work half as well as assumed."),
    ]
    for r, label, val, fmt, note in glob:
        put(ws, f"A{r}", label, F_BOLD, border=True)
        put(ws, f"B{r}", val, F_INPUT, fmt, INPUT_FILL, "right", True)
        put(ws, f"C{r}", note, F_SUB)

    put(ws, "A9", "Offer menu", F_SECTION)
    for i, h in enumerate(["Offer ID", "Offer name", "Churn driver it targets",
                           "Cost per customer (USD)", "Assumed save rate"]):
        ws.cell(row=10, column=i + 1, value=h)
    style_header(ws, 10, 1, 5)
    for i, (oid, name, driver, cost, rate) in enumerate(cfg.OFFERS):
        r = 11 + i
        put(ws, f"A{r}", oid, F_BASE, INT, align="center", border=True)
        put(ws, f"B{r}", name, F_BASE, border=True)
        put(ws, f"C{r}", driver, F_BASE, border=True)
        put(ws, f"D{r}", cost, F_INPUT, USD2, INPUT_FILL, "right", True)
        put(ws, f"E{r}", rate, F_INPUT, PCT, INPUT_FILL, "right", True)
    put(ws, "A16", "Note: which offer is recommended to which customer was decided in Python "
                   "(python/01) using these same defaults. Changing costs here re-ranks "
                   "customers but does not re-assign offers.", F_SUB)

    put(ws, "A18", "Worked example (one customer)", F_SECTION)
    ex = [
        (19, "Monthly bill (USD)", 80, USD2, True),
        (20, "Churn probability (from model)", 0.60, PCT, True),
        (21, "Offer ID used", 2, INT, True),
    ]
    for r, label, val, fmt, is_input in ex:
        put(ws, f"A{r}", label, F_BOLD, border=True)
        put(ws, f"B{r}", val, F_INPUT, fmt, INPUT_FILL, "right", True)
    calc = [
        (22, "12-month customer value", "=B19*B4*B5", USD2,
         "bill x margin x months"),
        (23, "Offer save rate (after multiplier)", "=MIN(1,INDEX($E$11:$E$15,MATCH(B21,$A$11:$A$15,0))*B7)", PCT,
         "from offer menu x multiplier"),
        (24, "Offer cost", "=INDEX($D$11:$D$15,MATCH(B21,$A$11:$A$15,0))", USD2, "from offer menu"),
        (25, "Expected revenue saved", "=B20*B23*B22", USD2,
         "churn prob x save rate x value"),
        (26, "Net benefit of making the offer", "=B25-B24", USD2,
         "positive = offer pays for itself"),
    ]
    for r, label, f, fmt, note in calc:
        put(ws, f"A{r}", label, F_BOLD, border=True)
        put(ws, f"B{r}", f, F_BASE, fmt, align="right", border=True)
        put(ws, f"C{r}", note, F_SUB)


# ----------------------------------------------------------------------------
def sheet_target_list(wb, c360: pd.DataFrame):
    ws = wb.create_sheet("Target_List")
    pool = c360.sort_values("priority_rank").head(POOL).reset_index(drop=True)
    heads = ["customer_id", "contract", "tenure_months", "monthly_charges",
             "churn_probability", "offer_id", "offer_name", "value_12m",
             "save_rate", "offer_cost", "expected_revenue_saved",
             "net_benefit", "rank_helper", "net_benefit_rank",
             "cumulative_cost", "targeted"]
    for i, h in enumerate(heads):
        ws.cell(row=1, column=i + 1, value=h)
    style_header(ws, 1, 1, len(heads))

    rng = lambda col: f"${col}$2:${col}${TL_LAST}"
    for i, row in enumerate(pool.itertuples(index=False)):
        r = i + 2
        ws.cell(r, 1, row.customer_id)
        ws.cell(r, 2, row.contract)
        ws.cell(r, 3, int(row.tenure_months))
        ws.cell(r, 4, float(row.monthly_charges))
        ws.cell(r, 5, float(row.churn_probability))
        ws.cell(r, 6, int(row.offer_id))
        ws.cell(r, 7, f"=INDEX(Assumptions!$B$11:$B$15,MATCH(F{r},Assumptions!$A$11:$A$15,0))")
        ws.cell(r, 8, f"=D{r}*Assumptions!$B$4*Assumptions!$B$5")
        ws.cell(r, 9, f"=MIN(1,INDEX(Assumptions!$E$11:$E$15,MATCH(F{r},Assumptions!$A$11:$A$15,0))*Assumptions!$B$7)")
        ws.cell(r, 10, f"=INDEX(Assumptions!$D$11:$D$15,MATCH(F{r},Assumptions!$A$11:$A$15,0))")
        ws.cell(r, 11, f"=E{r}*I{r}*H{r}")
        ws.cell(r, 12, f"=K{r}-J{r}")
        ws.cell(r, 13, f"=L{r}+ROW()/1000000000")
        ws.cell(r, 14, f"=RANK(M{r},{rng('M')})")
        ws.cell(r, 15, f'=SUMIFS({rng("J")},{rng("N")},"<="&N{r})')
        ws.cell(r, 16, f'=IF(AND(L{r}>0,O{r}<=Assumptions!$B$6),"Yes","No")')
        for c in range(1, 17):
            cell = ws.cell(r, c)
            cell.font = F_BASE
        ws.cell(r, 4).number_format = USD2
        ws.cell(r, 5).number_format = PCT
        ws.cell(r, 8).number_format = USD2
        ws.cell(r, 9).number_format = PCT
        ws.cell(r, 10).number_format = USD2
        ws.cell(r, 11).number_format = USD2
        ws.cell(r, 12).number_format = USD2
        ws.cell(r, 13).number_format = '0.000000000'
        ws.cell(r, 14).number_format = INT
        ws.cell(r, 15).number_format = USD
    set_widths(ws, {"A": 14, "B": 16, "C": 10, "D": 12, "E": 12, "F": 8,
                    "G": 38, "H": 12, "I": 10, "J": 11, "K": 14, "L": 12,
                    "M": 14, "N": 10, "O": 14, "P": 10})
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:P{TL_LAST}"
    ws.sheet_properties.tabColor = "2E7D32"


# ----------------------------------------------------------------------------
def sheet_simulator(wb):
    ws = wb.create_sheet("Budget_Simulator", 2)
    ws.sheet_view.showGridLines = False
    set_widths(ws, {"A": 34, "B": 18, "C": 16, "D": 22, "E": 16, "F": 16, "G": 3})
    put(ws, "A1", "Budget Simulator", F_TITLE)
    put(ws, "A2", "Change the budget (and offer assumptions) on the 'Assumptions' sheet.", F_SUB)

    tl = lambda col: f"Target_List!${col}$2:${col}${TL_LAST}"
    put(ws, "A4", "Results at your budget", F_SECTION)
    kpis = [
        (5, "Budget (USD)", "=Assumptions!B6", USD),
        (6, "Customers targeted", f'=COUNTIF({tl("P")},"Yes")', INT),
        (7, "Total spend", f'=SUMIFS({tl("J")},{tl("P")},"Yes")', USD),
        (8, "Expected revenue saved (12m margin)", f'=SUMIFS({tl("K")},{tl("P")},"Yes")', USD),
        (9, "Net benefit", "=B8-B7", USD),
        (10, "Return per $1 spent (net)", "=IF(B7=0,0,B9/B7)", MULT),
        (11, "Break-even save-rate multiplier", "=IF(B8=0,0,B7*Assumptions!B7/B8)", '0.00'),
    ]
    for r, label, f, fmt in kpis:
        put(ws, f"A{r}", label, F_BOLD, border=True, fill=BAND_FILL)
        put(ws, f"B{r}", f, F_BASE, fmt, align="right", border=True)
    put(ws, "C11", "Offers could work this fraction as well as assumed and the campaign still breaks even.", F_SUB)

    put(ws, "A13", "Budget scenarios (edit the blue budgets)", F_SECTION)
    for i, h in enumerate(["Budget (USD)", "Customers targeted", "Spend",
                           "Expected revenue saved", "Net benefit", "Return per $1"]):
        ws.cell(row=14, column=i + 1, value=h)
    style_header(ws, 14, 1, 6)
    budgets = [5000, 10000, 25000, 50000, 75000, 100000]
    for i, b in enumerate(budgets):
        r = 15 + i
        put(ws, f"A{r}", b, F_INPUT, USD, INPUT_FILL, "right", True)
        crit = f'{tl("O")},"<="&$A{r},{tl("L")},">0"'
        put(ws, f"B{r}", f'=COUNTIFS({crit})', F_BASE, INT, border=True)
        put(ws, f"C{r}", f'=SUMIFS({tl("J")},{crit})', F_BASE, USD, border=True)
        put(ws, f"D{r}", f'=SUMIFS({tl("K")},{crit})', F_BASE, USD, border=True)
        put(ws, f"E{r}", f"=D{r}-C{r}", F_BASE, USD, border=True)
        put(ws, f"F{r}", f"=IF(C{r}=0,0,E{r}/C{r})", F_BASE, MULT, border=True)
    put(ws, "A21", "Diminishing returns: each extra dollar goes to a less valuable customer, so the return per $1 falls as the budget grows.", F_SUB)

    put(ws, "A23", "Sensitivity: what if the offers work better or worse than assumed?", F_SECTION)
    put(ws, "A24", "(Same target list as your budget above)", F_SUB)
    for i, h in enumerate(["Save rate vs assumed", "Expected revenue saved", "Net benefit"]):
        ws.cell(row=25, column=i + 1, value=h)
    style_header(ws, 25, 1, 3)
    for i, m in enumerate([0.25, 0.50, 0.75, 1.00, 1.25]):
        r = 26 + i
        put(ws, f"A{r}", m, F_INPUT, '0.00"x"', INPUT_FILL, "right", True)
        put(ws, f"B{r}", f"=$B$8*A{r}/Assumptions!$B$7", F_BASE, USD, border=True)
        put(ws, f"C{r}", f"=B{r}-$B$7", F_BASE, USD, border=True)

    put(ws, "A32", "Limit: the list covers the top 4,000 customers by net benefit; customers outside it are never profitable to target at the default assumptions.", F_SUB)

    ch = BarChart()
    ch.type = "col"
    ch.title = "Spend vs expected revenue saved, by budget"
    ch.y_axis.title = "USD"
    ch.x_axis.title = "Budget"
    ch.add_data(Reference(ws, min_col=3, max_col=4, min_row=14, max_row=20), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=15, max_row=20))
    ch.height, ch.width = 8.5, 17
    ch.roundedCorners = False
    ch.legend.overlay = False
    ch.legend.position = "b"
    ch.title.overlay = False
    ch.x_axis.title.overlay = False
    ch.y_axis.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.y_axis.numFmt = '$#,##0'
    ch.y_axis.number_format = '$#,##0'
    ws.add_chart(ch, "H4")
    ws.sheet_properties.tabColor = NAVY


# ----------------------------------------------------------------------------
def sheet_data(wb, c360: pd.DataFrame):
    ws = wb.create_sheet("Data")
    cols = ["customer_id", "contract", "tenure_band", "payment_method",
            "internet_service", "tech_support", "monthly_charges", "churn_flag",
            "churn_probability", "risk_tier", "value_tier", "segment",
            "expected_loss_12m"]
    for i, h in enumerate(cols):
        ws.cell(row=1, column=i + 1, value=h)
    style_header(ws, 1, 1, len(cols))
    for r, row in enumerate(c360[cols].itertuples(index=False), start=2):
        for c, v in enumerate(row, start=1):
            cell = ws.cell(r, c, v.item() if hasattr(v, "item") else v)
            cell.font = F_BASE
        ws.cell(r, 7).number_format = USD2
        ws.cell(r, 9).number_format = PCT
        ws.cell(r, 13).number_format = USD2
    set_widths(ws, {"A": 14, "B": 16, "C": 12, "D": 24, "E": 16, "F": 20,
                    "G": 14, "H": 10, "I": 14, "J": 10, "K": 10, "L": 26, "M": 16})
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:M{len(c360) + 1}"
    ws.sheet_properties.tabColor = "7A8794"
    return len(c360) + 1


def sheet_segments(wb, last, sql_churn_rate):
    ws = wb.create_sheet("Segment_Analysis", 3)
    ws.sheet_view.showGridLines = False
    set_widths(ws, {"A": 22, "B": 26, "C": 14, "D": 14, "E": 14, "F": 16, "G": 3,
                    "H": 24, "I": 16, "J": 16})
    put(ws, "A1", "Segment Analysis", F_TITLE)
    put(ws, "A2", "All numbers are formulas on the 'Data' sheet (exported from MySQL).", F_SUB)

    d = lambda col: f"Data!${col}$2:${col}${last}"

    # overall + SQL cross-check
    put(ws, "A4", "Overall", F_SECTION)
    put(ws, "A5", "Customers", F_BOLD, border=True, fill=BAND_FILL)
    put(ws, "B5", f"=COUNTA({d('A')})", F_BASE, INT, border=True)
    put(ws, "A6", "Churned customers", F_BOLD, border=True, fill=BAND_FILL)
    put(ws, "B6", f"=SUM({d('H')})", F_BASE, INT, border=True)
    put(ws, "A7", "Churn rate (Excel)", F_BOLD, border=True, fill=BAND_FILL)
    put(ws, "B7", "=B6/B5", F_BASE, '0.00%', border=True)
    put(ws, "A8", "Churn rate (MySQL Q1)", F_BOLD, border=True, fill=BAND_FILL)
    put(ws, "B8", sql_churn_rate, F_INPUT, '0.00%', INPUT_FILL, "right", True)
    put(ws, "C8", "Typed from sql/03 Query 1 output (26.54%).", F_SUB)
    put(ws, "A9", "Difference (should be 0)", F_BOLD, border=True, fill=BAND_FILL)
    put(ws, "B9", "=ROUND(B7-B8,4)", F_BASE, '0.00%', border=True)

    heads = ["Dimension", "Segment", "Customers", "Churners", "Churn rate", "Lift vs overall"]
    for i, h in enumerate(heads):
        ws.cell(row=11, column=i + 1, value=h)
    style_header(ws, 11, 1, 6)

    dims = [
        ("Contract", "B", ["Month-to-month", "One year", "Two year"]),
        ("Tenure band", "C", ["0-12 mo", "13-24 mo", "25-48 mo", "49-72 mo"]),
        ("Payment method", "D", ["Electronic check", "Mailed check",
                                 "Bank transfer (automatic)", "Credit card (automatic)"]),
        ("Internet service", "E", ["Fiber optic", "DSL", "No"]),
        ("Tech support", "F", ["No", "Yes", "No internet service"]),
    ]
    r = 12
    contract_first = r
    for dim, col, values in dims:
        for v in values:
            put(ws, f"A{r}", dim, F_BASE, border=True)
            put(ws, f"B{r}", v, F_BASE, border=True)
            put(ws, f"C{r}", f"=COUNTIFS({d(col)},$B{r})", F_BASE, INT, border=True)
            put(ws, f"D{r}", f"=SUMIFS({d('H')},{d(col)},$B{r})", F_BASE, INT, border=True)
            put(ws, f"E{r}", f"=IF(C{r}=0,0,D{r}/C{r})", F_BASE, PCT, border=True)
            put(ws, f"F{r}", f"=IF($B$7=0,0,E{r}/$B$7)", F_BASE, MULT, border=True)
            r += 1
    contract_last = contract_first + 2

    # risk x value grids on the right-hand side
    put(ws, "H4", "Risk x Value: customers", F_SECTION)
    for i, h in enumerate(["Risk tier", "High value", "Low value"]):
        ws.cell(row=5, column=8 + i, value=h)
    style_header(ws, 5, 8, 10)
    put(ws, "H12", "Risk x Value: revenue at risk (12m, USD)", F_SECTION)
    for i, h in enumerate(["Risk tier", "High value", "Low value"]):
        ws.cell(row=13, column=8 + i, value=h)
    style_header(ws, 13, 8, 10)
    for k, tier in enumerate(["High", "Medium", "Low"]):
        for base_row, kind in ((6, "n"), (14, "usd")):
            rr = base_row + k
            put(ws, f"H{rr}", tier, F_BOLD, border=True)
            for j, vt in enumerate(["High", "Low"]):
                colL = get_column_letter(9 + j)
                if kind == "n":
                    f = f'=COUNTIFS({d("J")},$H{rr},{d("K")},"{vt}")'
                    put(ws, f"{colL}{rr}", f, F_BASE, INT, border=True)
                else:
                    f = f'=SUMIFS({d("M")},{d("J")},$H{rr},{d("K")},"{vt}")'
                    put(ws, f"{colL}{rr}", f, F_BASE, USD, border=True)
    put(ws, "H18", "Total revenue at risk", F_BOLD)
    put(ws, "I18", "=SUM(I14:J16)", F_BASE, USD, border=True)
    put(ws, "H19", "Share in High risk / High value", F_BOLD)
    put(ws, "I19", "=IF(I18=0,0,I14/I18)", F_BASE, PCT, border=True)

    ch = BarChart()
    ch.type = "bar"
    ch.title = "Churn rate by contract type"
    ch.add_data(Reference(ws, min_col=5, min_row=contract_first - 1, max_row=contract_last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=contract_first, max_row=contract_last))
    ch.legend = None
    ch.height, ch.width = 7, 14
    ch.roundedCorners = False
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.y_axis.numFmt = '0%'
    ch.y_axis.number_format = '0%'
    ws.add_chart(ch, "H22")
    ws.sheet_properties.tabColor = "B26A00"


# ----------------------------------------------------------------------------
def main():
    c360 = pd.read_csv(cfg.POWERBI_DATA_DIR / "customer_360.csv")
    wb = Workbook()
    sheet_guide(wb)
    sheet_assumptions(wb)
    sheet_target_list(wb, c360)
    last = sheet_data(wb, c360)
    sheet_simulator(wb)
    sheet_segments(wb, last, 0.2654)
    # sheet order
    order = ["Guide", "Assumptions", "Budget_Simulator", "Segment_Analysis",
             "Target_List", "Data"]
    wb._sheets = [wb[n] for n in order]
    # tidy printing: landscape, one page wide
    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    wb.active = 0
    wb.save(cfg.EXCEL_FILE)
    print(f"Saved {cfg.EXCEL_FILE}")


if __name__ == "__main__":
    main()

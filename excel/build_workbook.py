#!/usr/bin/env python3
"""Build the Foodify KPI workbook (excel/foodify_kpis.xlsx) with openpyxl.

Usage:
    python excel/build_workbook.py

Reads the query outputs in sql/out/ (written by python/run_sql.py) and produces
a five-sheet workbook:

    KPI Summary        headline scorecard, grouped by metric family
    Funnel             the five funnel steps + a bar chart of step conversion
    Personas           the six behavioural personas + a revenue-share chart
    Monthly Trend      orders / revenue / conversion by month + a line chart
    RFM Detail         per-user RFM scores, formatted as a filterable table
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
import config as cfg  # noqa: E402

OUT_PATH = cfg.EXCEL_DIR / "foodify_kpis.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14, color="1F3864")
GROUP_FONT = Font(bold=True, color="1F3864")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

PCT_FMT = '0.0"%"'
MONEY_FMT = '#,##0'
NUM_FMT = '#,##0.00'


def read(name: str) -> pd.DataFrame:
    path = cfg.SQL_OUT_DIR / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"{path} missing — run python/run_sql.py first")
    return pd.read_csv(path)


def write_title(ws, text: str, subtitle: str, width: int) -> int:
    ws["A1"] = text
    ws["A1"].font = TITLE_FONT
    ws["A2"] = subtitle
    ws["A2"].font = Font(italic=True, size=9, color="595959")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
    return 4  # first free row


def write_frame(ws, frame: pd.DataFrame, start_row: int, number_formats=None) -> int:
    """Write a DataFrame with a styled header. Returns the row after the data."""
    number_formats = number_formats or {}
    for col_idx, name in enumerate(frame.columns, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=name.replace("_", " ").title())
        cell.fill, cell.font, cell.border = HEADER_FILL, HEADER_FONT, BORDER
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

    for r, (_, row) in enumerate(frame.iterrows(), start=start_row + 1):
        for c, name in enumerate(frame.columns, start=1):
            value = row[name]
            cell = ws.cell(row=r, column=c, value=None if pd.isna(value) else value)
            cell.border = BORDER
            if name in number_formats:
                cell.number_format = number_formats[name]

    for col_idx, name in enumerate(frame.columns, start=1):
        longest = max([len(str(name))] + [len(str(v)) for v in frame[name].head(200)])
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(longest + 3, 11), 34)

    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    return start_row + len(frame) + 1


# --------------------------------------------------------------------------- #
def sheet_kpi_summary(wb: Workbook, kpis: pd.DataFrame) -> None:
    ws = wb.active
    ws.title = "KPI Summary"
    row = write_title(
        ws,
        "Foodify — KPI Scorecard",
        "Source: sql/out/08_kpi_summary.csv · regenerate with python/run_sql.py",
        4,
    )

    ws.cell(row=row, column=1, value="Metric").fill = HEADER_FILL
    ws.cell(row=row, column=2, value="Value").fill = HEADER_FILL
    ws.cell(row=row, column=3, value="Unit").fill = HEADER_FILL
    for c in range(1, 4):
        ws.cell(row=row, column=c).font = HEADER_FONT
        ws.cell(row=row, column=c).border = BORDER
    row += 1

    for group, block in kpis.groupby("metric_group", sort=False):
        ws.cell(row=row, column=1, value=group).font = GROUP_FONT
        row += 1
        for _, rec in block.iterrows():
            ws.cell(row=row, column=1, value="   " + rec["metric"]).border = BORDER
            value_cell = ws.cell(row=row, column=2, value=float(rec["value"]))
            value_cell.border = BORDER
            value_cell.number_format = {
                "pct": PCT_FMT, "currency": MONEY_FMT, "minutes": NUM_FMT
            }.get(rec["unit"], MONEY_FMT)
            ws.cell(row=row, column=3, value=rec["unit"]).border = BORDER
            row += 1
        row += 1

    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 12


def sheet_funnel(wb: Workbook, funnel: pd.DataFrame) -> None:
    ws = wb.create_sheet("Funnel")
    row = write_title(
        ws,
        "Session funnel — view to order",
        "Step conversion is relative to the previous step; overall is relative to session_start.",
        len(funnel.columns),
    )
    end = write_frame(
        ws, funnel, row,
        {"step_conv_pct": PCT_FMT, "overall_conv_pct": PCT_FMT,
         "drop_off_pct": PCT_FMT, "sessions": MONEY_FMT, "sessions_lost": MONEY_FMT},
    )

    chart = BarChart()
    chart.type = "col"
    chart.title = "Sessions reaching each funnel step"
    chart.y_axis.title = "Sessions"
    chart.x_axis.title = "Funnel step"
    chart.height, chart.width = 8, 17
    data = Reference(ws, min_col=3, min_row=row, max_row=row + len(funnel))
    cats = Reference(ws, min_col=2, min_row=row + 1, max_row=row + len(funnel))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, f"A{end + 2}")


def sheet_personas(wb: Workbook, personas: pd.DataFrame) -> None:
    ws = wb.create_sheet("Personas")
    row = write_title(
        ws,
        "Six behavioural personas (RFM + diet + engagement)",
        "rule_match_pct scores the SQL rules against the simulation's ground-truth persona.",
        len(personas.columns),
    )
    end = write_frame(
        ws, personas, row,
        {c: PCT_FMT for c in (
            "user_share_pct", "plant_forward_pct", "repeat_order_pct",
            "revenue_share_pct", "rule_match_pct", "avg_discount_pct")}
        | {"revenue": MONEY_FMT, "avg_basket": MONEY_FMT, "users": MONEY_FMT},
    )

    rev_col = list(personas.columns).index("revenue_share_pct") + 1
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Revenue share by persona (%)"
    chart.height, chart.width = 9, 17
    data = Reference(ws, min_col=rev_col, min_row=row, max_row=row + len(personas))
    cats = Reference(ws, min_col=1, min_row=row + 1, max_row=row + len(personas))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, f"A{end + 2}")


def sheet_monthly(wb: Workbook, monthly: pd.DataFrame) -> None:
    ws = wb.create_sheet("Monthly Trend")
    row = write_title(
        ws,
        "Monthly KPI trend",
        "Conversion and cart abandonment are session-level; revenue is net of discount.",
        len(monthly.columns),
    )
    end = write_frame(
        ws, monthly, row,
        {"revenue": MONEY_FMT, "aov": NUM_FMT, "conversion_pct": PCT_FMT,
         "cart_abandon_pct": PCT_FMT, "checkout_completion_pct": PCT_FMT},
    )

    cols = list(monthly.columns)
    chart = LineChart()
    chart.title = "Orders and conversion by month"
    chart.y_axis.title = "Orders"
    chart.x_axis.title = "Month"
    chart.height, chart.width = 8, 19
    for name in ("orders", "buyers"):
        idx = cols.index(name) + 1
        chart.add_data(
            Reference(ws, min_col=idx, min_row=row, max_row=row + len(monthly)),
            titles_from_data=True,
        )
    chart.set_categories(
        Reference(ws, min_col=1, min_row=row + 1, max_row=row + len(monthly))
    )

    conv = LineChart()
    conv_idx = cols.index("conversion_pct") + 1
    conv.add_data(
        Reference(ws, min_col=conv_idx, min_row=row, max_row=row + len(monthly)),
        titles_from_data=True,
    )
    conv.y_axis.axId = 200
    conv.y_axis.title = "Conversion %"
    conv.y_axis.crosses = "max"
    chart += conv
    ws.add_chart(chart, f"A{end + 2}")


def sheet_rfm_detail(wb: Workbook, rfm: pd.DataFrame) -> None:
    ws = wb.create_sheet("RFM Detail")
    columns = [
        "user_id", "persona", "city", "dietary_preference", "acquisition_channel",
        "sessions", "frequency", "monetary", "avg_basket", "recency_days",
        "r_score", "f_score", "m_score", "engagement_score", "rfm_total",
    ]
    frame = rfm[columns].sort_values("rfm_total", ascending=False).reset_index(drop=True)

    row = write_title(
        ws,
        "RFM detail — one row per user",
        f"{len(frame):,} users. Use the table filters to slice by persona or city.",
        len(columns),
    )
    end = write_frame(
        ws, frame, row,
        {"monetary": MONEY_FMT, "avg_basket": MONEY_FMT, "sessions": MONEY_FMT},
    )

    last_col = get_column_letter(len(columns))
    table = Table(displayName="RFMDetail", ref=f"A{row}:{last_col}{end - 1}")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False
    )
    ws.add_table(table)


# --------------------------------------------------------------------------- #
def main() -> None:
    cfg.ensure_dirs()

    kpis = read("08_kpi_summary")
    funnel = read("03_funnel_analysis")
    personas = read("07_persona_profile")
    monthly = read("09_monthly_kpis")
    rfm = read("06_rfm_personas")

    wb = Workbook()
    sheet_kpi_summary(wb, kpis)
    sheet_funnel(wb, funnel)
    sheet_personas(wb, personas)
    sheet_monthly(wb, monthly)
    sheet_rfm_detail(wb, rfm)

    wb.save(OUT_PATH)
    print(f"  wrote {OUT_PATH.relative_to(cfg.ROOT)}")
    print(f"  sheets: {', '.join(wb.sheetnames)}")


if __name__ == "__main__":
    main()

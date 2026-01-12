"""
JSON to Excel Converter for DAP RRI Analytics Data

Converts scraped JSON analytics data to a formatted Excel workbook with multiple sheets.
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    import openpyxl
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    print("❌ openpyxl is required. Installing...")
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl"])
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter


# Styling constants
HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
SUBHEADER_FILL = PatternFill(
    start_color="2E75B6", end_color="2E75B6", fill_type="solid"
)
SUBHEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(bold=True, size=14, color="1F4E79")
NUMBER_FORMAT = "#,##0"
PERCENT_FORMAT = "0.00%"
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def format_number(value: Any) -> Any:
    """Format number values, handling None and non-numeric types."""
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return value
    return value


def apply_header_style(cell):
    """Apply header styling to a cell."""
    cell.fill = HEADER_FILL
    cell.font = HEADER_FONT
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = THIN_BORDER


def apply_subheader_style(cell):
    """Apply subheader styling to a cell."""
    cell.fill = SUBHEADER_FILL
    cell.font = SUBHEADER_FONT
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = THIN_BORDER


def apply_data_style(cell, is_number=False):
    """Apply data cell styling."""
    cell.border = THIN_BORDER
    cell.alignment = Alignment(
        horizontal="right" if is_number else "left", vertical="center"
    )


def auto_fit_columns(ws):
    """Auto-fit column widths based on content."""
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    cell_length = len(str(cell.value))
                    if cell_length > max_length:
                        max_length = cell_length
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width


def create_summary_sheet(wb: Workbook, data: Dict[str, Any]):
    """Create the summary/overview sheet."""
    ws = wb.active
    ws.title = "Summary"

    # Title
    ws["A1"] = "DAP RRI Analytics Report"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:D1")

    # Metadata
    ws["A3"] = "Report Generated:"
    ws["B3"] = data.get("scraped_at", "N/A")
    ws["A4"] = "Date Range:"

    start_date = data.get("start_date", "")
    end_date = data.get("end_date", "")
    if start_date and end_date:
        ws["B4"] = f"{start_date} - {end_date}"
    else:
        ws["B4"] = f"Last {data.get('date_range_days', 7)} days"

    ws["A5"] = "Region:"
    ws["B5"] = data.get("satker", "All Regions")

    # Summary metrics
    row = 7
    ws[f"A{row}"] = "KEY METRICS"
    ws[f"A{row}"].font = Font(bold=True, size=12)
    ws.merge_cells(f"A{row}:D{row}")

    row += 2

    # Headers for metrics table
    headers = ["Metric", "Value", "Short Value", "Source"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    # Extract metrics from weblytic
    weblytic = data.get("weblytic", {})

    if weblytic:
        pv = weblytic.get("page_view_total", {})
        if pv:
            metrics = [
                (
                    "Total Pageviews",
                    pv.get("total", 0),
                    pv.get("total_short", "0"),
                    "Weblytic",
                ),
                (
                    "Total Sessions",
                    pv.get("total_session", 0),
                    pv.get("total_session_short", "0"),
                    "Weblytic",
                ),
                (
                    "Total Users",
                    pv.get("total_user", 0),
                    pv.get("total_user_short", "0"),
                    "Weblytic",
                ),
                (
                    "New Users",
                    pv.get("total_new_user", 0),
                    pv.get("total_new_user_short", "0"),
                    "Weblytic",
                ),
                (
                    "Returning Users",
                    pv.get("total_returning_user", 0),
                    pv.get("total_returning_user_short", "0"),
                    "Weblytic",
                ),
            ]

            for metric in metrics:
                for col, val in enumerate(metric, 1):
                    cell = ws.cell(row=row, column=col, value=val)
                    apply_data_style(cell, is_number=(col == 2))
                    if col == 2:
                        cell.number_format = NUMBER_FORMAT
                row += 1

        session = weblytic.get("session_total", {})
        if session:
            metrics = [
                (
                    "Avg Pages/Session",
                    session.get("avg_page_per_session", 0),
                    session.get("avg_page_per_session_short", "0"),
                    "Weblytic",
                ),
                (
                    "Avg Session Duration",
                    session.get("avg_duration_per_session", 0),
                    session.get("avg_duration_per_session_short", "0"),
                    "Weblytic",
                ),
                (
                    "Bounce Rate",
                    session.get("bounch_rate", 0),
                    f"{session.get('bounch_rate', 0)}%",
                    "Weblytic",
                ),
            ]

            for metric in metrics:
                for col, val in enumerate(metric, 1):
                    cell = ws.cell(row=row, column=col, value=val)
                    apply_data_style(cell, is_number=(col == 2))
                row += 1

    # Streaming data
    streaming = data.get("streaming", {})
    if streaming:
        hits = streaming.get("hits_total", {})
        if hits and hits.get("total"):
            row += 1
            ws[f"A{row}"] = "STREAMING METRICS"
            ws[f"A{row}"].font = Font(bold=True, size=12)
            row += 1

            metrics = [
                (
                    "Total Streaming Hits",
                    hits.get("total", 0),
                    hits.get("total_short", "0"),
                    "Streaming",
                ),
                (
                    "Total Data Transferred",
                    hits.get("total_data", 0),
                    hits.get("total_data_short", "0"),
                    "Streaming",
                ),
                (
                    "Total Users",
                    hits.get("total_user", 0),
                    hits.get("total_user_short", "0"),
                    "Streaming",
                ),
                (
                    "Avg Duration",
                    hits.get("avg_duration", 0),
                    hits.get("avg_duration_short", "0"),
                    "Streaming",
                ),
            ]

            for metric in metrics:
                for col, val in enumerate(metric, 1):
                    cell = ws.cell(row=row, column=col, value=val)
                    apply_data_style(cell, is_number=(col == 2))
                    if col == 2:
                        cell.number_format = NUMBER_FORMAT
                row += 1

    auto_fit_columns(ws)
    return ws


def create_daily_data_sheet(wb: Workbook, data: Dict[str, Any]):
    """Create sheet with daily breakdown data."""
    weblytic = data.get("weblytic", {})
    pv = weblytic.get("page_view_total", {})
    daily_data = pv.get("data", [])

    if not daily_data:
        return None

    ws = wb.create_sheet("Daily Breakdown")

    # Title
    ws["A1"] = "Daily Analytics Breakdown"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:G1")

    # Headers
    row = 3
    headers = [
        "Date",
        "Pageviews",
        "Sessions",
        "Users",
        "New Users",
        "Returning Users",
        "Doc Count",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    # Data rows
    for day in daily_data:
        values = [
            day.get("datetime", ""),
            day.get("total", 0),
            day.get("total_session", 0),
            day.get("total_user", 0),
            day.get("total_new_user", 0),
            day.get("total_returning_user", 0),
            day.get("doc_count", 0),
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col > 1))
            if col > 1:
                cell.number_format = NUMBER_FORMAT
        row += 1

    # Totals row
    ws.cell(row=row, column=1, value="TOTAL").font = Font(bold=True)
    for col in range(2, 8):
        cell = ws.cell(row=row, column=col)
        cell.value = (
            f"=SUM({get_column_letter(col)}4:{get_column_letter(col)}{row - 1})"
        )
        cell.font = Font(bold=True)
        cell.number_format = NUMBER_FORMAT

    auto_fit_columns(ws)
    return ws


def create_traffic_source_sheet(wb: Workbook, data: Dict[str, Any]):
    """Create sheet with traffic source data from Google Analytics."""
    ga = data.get("google_analytics", {})
    session_source = ga.get("session_source", {})
    source_data = session_source.get("data", [])

    if not source_data:
        return None

    ws = wb.create_sheet("Traffic Sources")

    # Title
    ws["A1"] = "Traffic Sources (Google Analytics)"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:H1")

    # Headers
    row = 3
    headers = [
        "Source",
        "Sessions",
        "Event Count",
        "Users",
        "New Users",
        "Bounce Rate",
        "Avg Duration",
        "Engagement Rate",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    # Data rows
    for source in source_data:
        values = [
            source.get("key", ""),
            source.get("sessions", 0),
            source.get("event_count", 0),
            source.get("total_user", 0),
            source.get("new_user", 0),
            source.get("bounce_rate_short", "0"),
            source.get("avg_session_duration_short", "0"),
            source.get("engagement_rate_f", "0"),
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col > 1 and col < 6))
            if 1 < col < 6:
                cell.number_format = NUMBER_FORMAT
        row += 1

    auto_fit_columns(ws)
    return ws


def create_streaming_sheet(wb: Workbook, data: Dict[str, Any]):
    """Create sheet with streaming data."""
    streaming = data.get("streaming", {})
    hits_total = streaming.get("hits_total", {})
    daily_data = hits_total.get("data", [])

    if not daily_data:
        return None

    ws = wb.create_sheet("Streaming Data")

    # Title
    ws["A1"] = "Audio Streaming Analytics"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:F1")

    # Summary section
    ws["A3"] = "Summary"
    ws["A3"].font = Font(bold=True, size=12)

    ws["A4"] = "Total Hits:"
    ws["B4"] = hits_total.get("total_short", "0")
    ws["A5"] = "Total Users:"
    ws["B5"] = hits_total.get("total_user_short", "0")
    ws["A6"] = "Total Data:"
    ws["B6"] = hits_total.get("total_data_short", "0")
    ws["A7"] = "Avg Duration:"
    ws["B7"] = hits_total.get("avg_duration_short", "0")

    # Daily breakdown
    row = 9
    ws[f"A{row}"] = "Daily Breakdown"
    ws[f"A{row}"].font = Font(bold=True, size=12)
    row += 1

    headers = ["Date", "Total Hits", "Users", "Duration", "Data"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    for day in daily_data:
        values = [
            day.get("datetime", ""),
            day.get("total", 0),
            day.get("original", {}).get("total_user", {}).get("value", 0),
            day.get("original", {}).get("total_duration", {}).get("value", 0),
            day.get("original", {}).get("total_data", {}).get("value", 0),
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col > 1))
            if col > 1:
                cell.number_format = NUMBER_FORMAT
        row += 1

    auto_fit_columns(ws)
    return ws


def create_user_pie_sheet(wb: Workbook, data: Dict[str, Any]):
    """Create sheet with user breakdown data."""
    weblytic = data.get("weblytic", {})
    pv = weblytic.get("page_view_total", {})
    pie_data = pv.get("pie_user", [])

    if not pie_data:
        return None

    ws = wb.create_sheet("User Breakdown")

    # Title
    ws["A1"] = "User Type Breakdown"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:D1")

    # Headers
    row = 3
    headers = ["User Type", "Count", "Short", "Percentage"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    for item in pie_data:
        values = [
            item.get("source", ""),
            item.get("total", 0),
            item.get("total_short", ""),
            f"{item.get('percentage', 0)}%",
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col == 2))
            if col == 2:
                cell.number_format = NUMBER_FORMAT
        row += 1

    auto_fit_columns(ws)
    return ws


def convert_json_to_excel(json_path: str, output_path: str = None) -> str:
    """
    Convert a DAP analytics JSON file to a formatted Excel workbook.

    Args:
        json_path: Path to the input JSON file
        output_path: Optional output path for the Excel file

    Returns:
        Path to the generated Excel file
    """
    # Load JSON data
    print(f"📂 Loading JSON from: {json_path}")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Generate output path if not provided
    if not output_path:
        base_name = os.path.splitext(json_path)[0]
        output_path = f"{base_name}.xlsx"

    # Create workbook
    print("📊 Creating Excel workbook...")
    wb = Workbook()

    # Create sheets
    create_summary_sheet(wb, data)
    create_daily_data_sheet(wb, data)
    create_user_pie_sheet(wb, data)
    create_traffic_source_sheet(wb, data)
    create_streaming_sheet(wb, data)

    # Remove empty sheets
    for sheet_name in list(wb.sheetnames):
        if wb[sheet_name].max_row <= 1:
            del wb[sheet_name]

    # Save workbook
    wb.save(output_path)
    print(f"✅ Excel file saved to: {output_path}")

    return output_path


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Convert DAP RRI Analytics JSON to Excel",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert a specific JSON file
  python json_to_excel.py scraped_data/dap_analytics_20260112_065122.json
  
  # Convert with custom output path
  python json_to_excel.py input.json -o output.xlsx
  
  # Convert all JSON files in scraped_data directory
  python json_to_excel.py --all
        """,
    )

    parser.add_argument("json_file", nargs="?", help="Path to the JSON file to convert")
    parser.add_argument("-o", "--output", type=str, help="Output Excel file path")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Convert all JSON files in scraped_data directory",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("📊 DAP RRI Analytics - JSON to Excel Converter")
    print("=" * 60)

    if args.all:
        # Convert all JSON files in scraped_data
        scraped_dir = "scraped_data"
        if not os.path.exists(scraped_dir):
            print(f"❌ Directory not found: {scraped_dir}")
            sys.exit(1)

        json_files = [f for f in os.listdir(scraped_dir) if f.endswith(".json")]
        if not json_files:
            print(f"❌ No JSON files found in {scraped_dir}")
            sys.exit(1)

        print(f"📁 Found {len(json_files)} JSON files")

        for json_file in json_files:
            json_path = os.path.join(scraped_dir, json_file)
            try:
                convert_json_to_excel(json_path)
            except Exception as e:
                print(f"❌ Error converting {json_file}: {e}")

        print(f"\n✅ Converted {len(json_files)} files")

    elif args.json_file:
        # Convert single file
        if not os.path.exists(args.json_file):
            print(f"❌ File not found: {args.json_file}")
            sys.exit(1)

        convert_json_to_excel(args.json_file, args.output)

    else:
        # No arguments - show help
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

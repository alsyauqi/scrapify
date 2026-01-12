"""
Region-based Excel Generator for DAP RRI Analytics

Generates an Excel workbook with separate sheets for each region,
containing the satuan kerja (work units) that belong to that region.

Uses styling from json_to_excel.py and scrapes real data from the DAP API.
"""

import json
import os
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup

try:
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


# ============================================================================
# CONFIGURATION (from dap_scraper.py)
# ============================================================================

EMAIL = "admin@rri.go.id"
PASSWORD = "!@#$ADMIN4daprri!@#$"

BASE_URL = "https://dap.rri.go.id"
LOGIN_URL = f"{BASE_URL}/"
OUTPUT_DIR = "scraped_data"

REQUEST_DELAY = 0.3

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "X-Requested-With": "XMLHttpRequest",
}


# ============================================================================
# STYLING (from json_to_excel.py)
# ============================================================================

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


# ============================================================================
# REGION TO SATKER MAPPING
# ============================================================================

REGION_SATKER_MAPPING = {
    "ACEH": [
        "acehsingkil",
        "bandaaceh",
        "langsa",
        "lhokseumawe",
        "meulaboh",
        "takengon",
    ],
    "SUMATERA UTARA": [
        "bukittinggi",
        "gunungsitoli",
        "medan",
        "padang",
        "pekanbaru",
        "sibolga",
        "tanjungpinang",
    ],
    "SUMATERA SELATAN": ["bengkulu", "jambi", "palembang", "pangkalpinang"],
    "LAMPUNG & BANTEN": [
        "bandarlampung",
        "bandar_lampung",
        "lampung",
        "rri_lampung",
        "serang",
        "banten",
        "rri_serang",
        "rri_banten",
    ],
    "JAKARTA & JAWA BARAT": [
        "bandung",
        "bogor",
        "cirebon",
        "jakarta",
        "pro1",
        "pro2",
        "pro3",
        "pro4",
        "pro1jakarta",
        "pro2jakarta",
        "pro4jakarta",
        "pro3",
        "pro4",
    ],
    "JAWA TENGAH": ["purwokerto", "semarang", "surakarta"],
    "JAWA TIMUR": ["madiun", "malang", "surabaya"],
    "BALI & NUSA TENGGARA": ["denpasar", "ende", "kupang", "mataram", "singaraja"],
    "KALIMANTAN": [
        "balikpapan",
        "banjarmasin",
        "nusantara",
        "palangkaraya",
        "pontianak",
        "samarinda",
        "sampit",
        "singkawang",
        "tarakan",
    ],
    "SULAWESI": ["gorontalo", "kendari", "makassar", "manado", "palu", "tahuna"],
    "MALUKU & PAPUA": [
        "ambon",
        "biak",
        "fakfak",
        "jayapura",
        "manokwari",
        "merauke",
        "nabire",
        "serui",
        "sorong",
        "ternate",
        "timika",
        "wamena",
    ],
    "YOGYAKARTA": ["yogyakarta"],
}

# Display names for satkers
SATKER_DISPLAY_NAMES = {
    "acehsingkil": "Aceh Singkil",
    "bandaaceh": "Banda Aceh",
    "langsa": "Langsa",
    "lhokseumawe": "Lhokseumawe",
    "meulaboh": "Meulaboh",
    "takengon": "Takengon",
    "bukittinggi": "Bukittinggi",
    "gunungsitoli": "Gunung Sitoli",
    "medan": "Medan",
    "padang": "Padang",
    "pekanbaru": "Pekanbaru",
    "sibolga": "Sibolga",
    "tanjungpinang": "Tanjung Pinang",
    "bengkulu": "Bengkulu",
    "jambi": "Jambi",
    "palembang": "Palembang",
    "pangkalpinang": "Pangkal Pinang",
    "bandarlampung": "Bandar Lampung",
    "serang": "Serang",
    "bandung": "Bandung",
    "bogor": "Bogor",
    "cirebon": "Cirebon",
    "jakarta": "Jakarta",
    "pro1": "Pro 1 FM Jakarta",
    "pro2": "Pro 2 FM Jakarta",
    "pro3": "Pro 3 FM Jakarta",
    "pro4": "Pro 4 FM Jakarta",
    "purwokerto": "Purwokerto",
    "semarang": "Semarang",
    "surakarta": "Surakarta",
    "madiun": "Madiun",
    "malang": "Malang",
    "surabaya": "Surabaya",
    "denpasar": "Denpasar",
    "ende": "Ende",
    "kupang": "Kupang",
    "mataram": "Mataram",
    "singaraja": "Singaraja",
    "balikpapan": "Balikpapan",
    "banjarmasin": "Banjarmasin",
    "nusantara": "Nusantara",
    "palangkaraya": "Palangkaraya",
    "pontianak": "Pontianak",
    "samarinda": "Samarinda",
    "sampit": "Sampit",
    "singkawang": "Singkawang",
    "tarakan": "Tarakan",
    "gorontalo": "Gorontalo",
    "kendari": "Kendari",
    "makassar": "Makassar",
    "manado": "Manado",
    "palu": "Palu",
    "tahuna": "Tahuna",
    "ambon": "Ambon",
    "biak": "Biak",
    "fakfak": "Fak Fak",
    "jayapura": "Jayapura",
    "manokwari": "Manokwari",
    "merauke": "Merauke",
    "nabire": "Nabire",
    "serui": "Serui",
    "sorong": "Sorong",
    "ternate": "Ternate",
    "timika": "Timika",
    "wamena": "Wamena",
    "yogyakarta": "Yogyakarta",
}

# Region colors
REGION_COLORS = {
    "ACEH": "FFFF00",  # Yellow
    "SUMATERA UTARA": "FFA500",  # Orange
    "SUMATERA SELATAN": "90EE90",  # Light Green
    "LAMPUNG & BANTEN": "ADD8E6",  # Light Blue
    "JAKARTA & JAWA BARAT": "87CEEB",  # Sky Blue
    "JAWA TENGAH": "DDA0DD",  # Plum
    "JAWA TIMUR": "F0E68C",  # Khaki
    "BALI & NUSA TENGGARA": "98FB98",  # Pale Green
    "KALIMANTAN": "FFB6C1",  # Light Pink
    "SULAWESI": "E6E6FA",  # Lavender
    "MALUKU & PAPUA": "FFDAB9",  # Peach Puff
    "YOGYAKARTA": "B0E0E6",  # Powder Blue
}


# ============================================================================
# STYLING FUNCTIONS (from json_to_excel.py)
# ============================================================================


def apply_header_style(cell, custom_color=None):
    """Apply header styling to a cell."""
    if custom_color:
        cell.fill = PatternFill(
            start_color=custom_color, end_color=custom_color, fill_type="solid"
        )
        cell.font = Font(color="000000", bold=True, size=11)
    else:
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


# ============================================================================
# DATA SCRAPING CLASS
# ============================================================================


class SatkerDataScraper:
    """Scrape per-satker data from DAP RRI API."""

    def __init__(self, email: str = EMAIL, password: str = PASSWORD):
        self.email = email
        self.password = password
        self.session = self._create_session()
        self.csrf_token: Optional[str] = None
        self.logged_in = False

    def _create_session(self) -> requests.Session:
        """Create a session with retry strategy."""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.headers.update(HEADERS)
        return session

    def _extract_csrf_token(self, html: str) -> Optional[str]:
        """Extract CSRF token from page HTML."""
        soup = BeautifulSoup(html, "html.parser")
        meta_tag = soup.find("meta", {"name": "csrf-token"})
        if meta_tag and meta_tag.get("content"):
            return meta_tag["content"]
        return None

    def login(self) -> bool:
        """Login to DAP RRI."""
        print("🔐 Logging in to DAP RRI...")
        try:
            response = self.session.get(LOGIN_URL)
            response.raise_for_status()

            self.csrf_token = self._extract_csrf_token(response.text)
            if not self.csrf_token:
                print("❌ Could not extract CSRF token")
                return False

            login_data = {
                "_token": self.csrf_token,
                "email": self.email,
                "password": self.password,
            }

            self.session.headers.update(
                {
                    "X-CSRF-TOKEN": self.csrf_token,
                    "Referer": LOGIN_URL,
                }
            )

            response = self.session.post(
                LOGIN_URL, data=login_data, allow_redirects=True
            )

            if "dashboard" in response.url or response.status_code == 200:
                if "login" not in response.url.lower():
                    print("   ✓ Login successful!")
                    self.logged_in = True
                    return True

            print("❌ Login failed.")
            return False

        except Exception as e:
            print(f"❌ Login error: {e}")
            return False

    def _get_date_range(
        self, days_back: int = 7, start_date: str = None, end_date: str = None
    ) -> str:
        """Generate date range string for API calls."""
        if start_date and end_date:
            return f"{start_date} 00:00 - {end_date} 23:59"

        end = datetime.now()
        start = end - timedelta(days=days_back)
        return f"{start.strftime('%d/%m/%Y')} 00:00 - {end.strftime('%d/%m/%Y')} 23:59"

    def scrape_satker_data(
        self,
        satker: str,
        days_back: int = 7,
        start_date: str = None,
        end_date: str = None,
    ) -> Dict[str, Any]:
        """Scrape analytics data for a specific satker."""
        if not self.logged_in:
            return None

        params = {
            "date_range": self._get_date_range(days_back, start_date, end_date),
            "time_span": "auto",
            "satker": satker,
        }

        try:
            time.sleep(REQUEST_DELAY)

            url = f"{BASE_URL}/api/weblytic/get_page_view_total"
            response = self.session.get(url, params=params)

            if response.status_code != 200:
                return None

            data = response.json()

            result = {
                "satker": satker,
                "pageview": data.get("total", 0),
                "session": data.get("total_session", 0),
                "new_users": data.get("total_new_user", 0),
                "returning_users": data.get("total_returning_user", 0),
                "total_users": data.get("total_user", 0),
            }

            return result

        except Exception as e:
            print(f"   ❌ Error scraping {satker}: {e}")
            return None

    def get_satker_list(self) -> List[str]:
        """Fetch list of available satkers from dashboard."""
        if not self.logged_in:
            if not self.login():
                return []

        print("📋 Fetching SATKER list from dashboard...")

        # Method 1: Try API endpoint
        try:
            response = self.session.get(f"{BASE_URL}/api/satker/list")
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    # Extract values depending on API structure
                    satkers = []
                    for item in data:
                        if isinstance(item, dict):
                            val = (
                                item.get("value")
                                or item.get("id")
                                or item.get("satker")
                            )
                            if val:
                                satkers.append(str(val))
                        elif isinstance(item, str):
                            satkers.append(item)

                    if satkers:
                        print(f"   ✓ Found {len(satkers)} SATKERs via API")
                        return satkers
        except Exception:
            pass

        # Method 2: Parse Dashboard HTML
        try:
            response = self.session.get(f"{BASE_URL}/dashboard")
            soup = BeautifulSoup(response.text, "html.parser")

            # Look for common dropdown patterns
            options = []

            # Try finding select by name/id
            selects = soup.find_all("select")
            for select in selects:
                name = str(select.get("name", "")).lower()
                id_ = str(select.get("id", "")).lower()

                if "satker" in name or "satker" in id_ or "region" in name:
                    opts = select.find_all("option")
                    for opt in opts:
                        val = opt.get("value")
                        if val and val != "all" and val != "":
                            options.append(val)
                    if options:
                        print(
                            f"   ✓ Found {len(options)} SATKERs in dashboard dropdown"
                        )
                        return options

            # If no select found, might be in a script variable or other structure
            # For now, return what we found or fallback
            return options

        except Exception as e:
            print(f"   ⚠️  Could not fetch SATKER list dynamically: {e}")
            return []

    def scrape_all_satkers(
        self, days_back: int = 7, start_date: str = None, end_date: str = None
    ) -> Dict[str, Dict]:
        """Scrape data for all satkers."""
        if not self.logged_in:
            if not self.login():
                return {}

        # 1. Get dynamic list
        dynamic_satkers = self.get_satker_list()

        # 2. Get static list (fallback/supplement)
        static_satkers = []
        for region, satkers in REGION_SATKER_MAPPING.items():
            static_satkers.extend(satkers)

        # 3. Merge lists (prioritize dynamic if available, but ensure static ones are checked too)
        # We prefer dynamic names because they are what the API expects
        if dynamic_satkers:
            final_list = list(set(dynamic_satkers))  # unique
        else:
            final_list = list(set(static_satkers))

        print(f"\n📊 Scraping data for {len(final_list)} satuan kerja...")

        results = {}
        for i, satker_code in enumerate(final_list, 1):
            # Try to find a nice display name
            display_name = SATKER_DISPLAY_NAMES.get(satker_code.lower(), satker_code)

            print(
                f"   [{i}/{len(final_list)}] Scraping {display_name} ({satker_code})...",
                end=" ",
            )

            data = self.scrape_satker_data(satker_code, days_back, start_date, end_date)

            if data and (data.get("pageview", 0) > 0 or data.get("session", 0) > 0):
                # Try to map this satker_code to a region from our mapping
                found_region = "OTHER / UNKNOWN"

                # Check exact match
                for region, list_codes in REGION_SATKER_MAPPING.items():
                    # Normalize list_codes to lower for comparison
                    if satker_code.lower() in [s.lower() for s in list_codes]:
                        found_region = region
                        break

                # Check partial match if not found (e.g. "pro1jakarta" matching "jakarta")
                if found_region == "OTHER / UNKNOWN":
                    for region, list_codes in REGION_SATKER_MAPPING.items():
                        for code in list_codes:
                            if (
                                code.lower() in satker_code.lower()
                                or satker_code.lower() in code.lower()
                            ):
                                found_region = region
                                break
                        if found_region != "OTHER / UNKNOWN":
                            break

                data["region"] = found_region

                # If we found it dynamically but it wasn't in our static map, we might want to know
                if found_region == "OTHER / UNKNOWN":
                    print(f"⚠️ Unmapped Region!", end=" ")

                results[satker_code] = data
                print(f"✓ (PV: {data['pageview']:,}, Sessions: {data['session']:,})")
            else:
                print("✗ (no data/empty)")

        return results


# ============================================================================
# EXCEL GENERATION
# ============================================================================


def create_summary_sheet(
    wb: Workbook, satker_data: Dict[str, Dict], metadata: Dict = None
):
    """Create the summary sheet with all satkers."""
    ws = wb.active
    ws.title = "Summary"

    # Title
    ws["A1"] = "DAP RRI Analytics - Ringkasan Semua Satuan Kerja"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:H1")

    # Metadata
    ws["A3"] = "Report Generated:"
    ws["B3"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    ws["A4"] = "Date Range:"
    if metadata:
        ws["B4"] = f"{metadata.get('start_date', '')} - {metadata.get('end_date', '')}"
    ws["A5"] = "Total Satuan Kerja:"
    ws["B5"] = len(satker_data)

    # Headers
    row = 7
    headers = [
        "NO",
        "SATKER",
        "REGION",
        "PAGEVIEW",
        "SESSION",
        "NEW USERS",
        "RETURNING USERS",
        "RANK (PV)",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell)

    row += 1

    # Sort satkers by pageview for ranking
    sorted_satkers = sorted(
        satker_data.items(), key=lambda x: x[1].get("pageview", 0), reverse=True
    )

    for rank, (satker, data) in enumerate(sorted_satkers, 1):
        display_name = SATKER_DISPLAY_NAMES.get(satker, satker.title())
        region = data.get("region", "Unknown")

        values = [
            rank,
            display_name,
            region,
            data.get("pageview", 0),
            data.get("session", 0),
            data.get("new_users", 0),
            data.get("returning_users", 0),
            rank,
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col >= 4))
            if col >= 4 and col <= 7:
                cell.number_format = NUMBER_FORMAT
        row += 1

    # Totals row
    total_row = row
    ws.cell(row=total_row, column=1, value="").font = Font(bold=True)
    ws.cell(row=total_row, column=2, value="TOTAL").font = Font(bold=True)
    ws.cell(row=total_row, column=3, value="").font = Font(bold=True)

    for col in range(4, 8):
        cell = ws.cell(row=total_row, column=col)
        cell.value = (
            f"=SUM({get_column_letter(col)}8:{get_column_letter(col)}{row - 1})"
        )
        cell.font = Font(bold=True)
        cell.number_format = NUMBER_FORMAT
        cell.border = THIN_BORDER

    auto_fit_columns(ws)
    return ws


def create_region_sheet(wb: Workbook, region: str, satker_data: Dict[str, Dict]):
    """Create a sheet for a specific region."""
    # Sanitize sheet name
    sheet_name = region[:31].replace("/", "-").replace("\\", "-").replace("&", "+")

    ws = wb.create_sheet(sheet_name)
    region_color = REGION_COLORS.get(region, "C0C0C0")

    # Title
    ws["A1"] = f"Region: {region}"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:H1")

    # Get satkers for this region
    region_satkers = REGION_SATKER_MAPPING.get(region, [])

    # Filter data for this region
    matching_data = []
    for satker in region_satkers:
        if satker in satker_data:
            matching_data.append((satker, satker_data[satker]))
        else:
            matching_data.append(
                (
                    satker,
                    {"pageview": 0, "session": 0, "new_users": 0, "returning_users": 0},
                )
            )

    # Sort by pageview
    matching_data.sort(key=lambda x: x[1].get("pageview", 0), reverse=True)

    ws["A3"] = "Total Satuan Kerja:"
    ws["B3"] = len(region_satkers)
    ws["A4"] = "Active Satuan Kerja:"
    ws["B4"] = sum(1 for _, d in matching_data if d.get("pageview", 0) > 0)

    # Headers
    row = 6
    headers = [
        "NO",
        "SATKER",
        "PAGEVIEW",
        "SESSION",
        "NEW USERS",
        "RETURNING USERS",
        "RANK (PV)",
        "RANK (SESSION)",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        apply_header_style(cell, region_color)

    row += 1
    start_data_row = row

    # Calculate ranks
    pv_sorted = sorted(
        matching_data, key=lambda x: x[1].get("pageview", 0), reverse=True
    )
    session_sorted = sorted(
        matching_data, key=lambda x: x[1].get("session", 0), reverse=True
    )

    pv_ranks = {s: i + 1 for i, (s, _) in enumerate(pv_sorted)}
    session_ranks = {s: i + 1 for i, (s, _) in enumerate(session_sorted)}

    for idx, (satker, data) in enumerate(matching_data, 1):
        display_name = SATKER_DISPLAY_NAMES.get(satker, satker.title())

        values = [
            idx,
            display_name,
            data.get("pageview", 0),
            data.get("session", 0),
            data.get("new_users", 0),
            data.get("returning_users", 0),
            pv_ranks.get(satker, idx),
            session_ranks.get(satker, idx),
        ]

        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            apply_data_style(cell, is_number=(col >= 3))
            if col >= 3 and col <= 6:
                cell.number_format = NUMBER_FORMAT
        row += 1

    # Totals row
    if matching_data:
        total_row = row
        ws.cell(row=total_row, column=1, value="").font = Font(bold=True)
        ws.cell(row=total_row, column=2, value="TOTAL").font = Font(bold=True)

        for col in range(3, 7):
            cell = ws.cell(row=total_row, column=col)
            cell.value = f"=SUM({get_column_letter(col)}{start_data_row}:{get_column_letter(col)}{row - 1})"
            cell.font = Font(bold=True)
            cell.number_format = NUMBER_FORMAT
            cell.border = THIN_BORDER

    auto_fit_columns(ws)
    return ws


def generate_region_excel(
    satker_data: Dict[str, Dict] = None,
    output_path: str = None,
    days_back: int = 7,
    start_date: str = None,
    end_date: str = None,
    scrape_live: bool = True,
) -> str:
    """Generate Excel workbook with regions as separate sheets."""

    # If no data provided and scrape_live is True, scrape from API
    if not satker_data and scrape_live:
        scraper = SatkerDataScraper()
        satker_data = scraper.scrape_all_satkers(days_back, start_date, end_date)

    if not satker_data:
        print("❌ No satker data available")
        return None

    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"scraped_data/satker_by_region_{timestamp}.xlsx"

    metadata = {
        "start_date": start_date or f"Last {days_back} days",
        "end_date": end_date or datetime.now().strftime("%d/%m/%Y"),
    }

    # Create workbook
    print("\n📊 Creating Excel workbook with regional sheets...")
    wb = Workbook()

    # Create summary sheet
    create_summary_sheet(wb, satker_data, metadata)

    # Create sheet for each region
    for region in REGION_SATKER_MAPPING.keys():
        create_region_sheet(wb, region, satker_data)
        print(f"   ✓ Created sheet: {region}")

    # Create 'Other' sheet for any unmapped active satkers
    unmapped_satkers = {
        k: v for k, v in satker_data.items() if v.get("region") == "OTHER / UNKNOWN"
    }
    if unmapped_satkers:
        ws = wb.create_sheet("OTHER")
        ws["A1"] = "Region: OTHER / UNKNOWN"
        ws["A1"].font = TITLE_FONT
        ws.merge_cells("A1:H1")

        row = 3
        headers = [
            "NO",
            "SATKER",
            "PAGEVIEW",
            "SESSION",
            "NEW USERS",
            "RETURNING USERS",
        ]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            apply_header_style(cell, "808080")

        row += 1
        for idx, (satker, data) in enumerate(unmapped_satkers.items(), 1):
            ws.cell(row=row, column=1, value=idx).border = THIN_BORDER
            ws.cell(row=row, column=2, value=satker).border = THIN_BORDER
            ws.cell(
                row=row, column=3, value=data.get("pageview", 0)
            ).border = THIN_BORDER
            ws.cell(
                row=row, column=4, value=data.get("session", 0)
            ).border = THIN_BORDER
            ws.cell(
                row=row, column=5, value=data.get("new_users", 0)
            ).border = THIN_BORDER
            ws.cell(
                row=row, column=6, value=data.get("returning_users", 0)
            ).border = THIN_BORDER
            row += 1

        print(
            f"   ⚠️  Created 'OTHER' sheet with {len(unmapped_satkers)} unmapped satkers"
        )

    # Ensure output directory exists
    os.makedirs(
        os.path.dirname(output_path) if os.path.dirname(output_path) else ".",
        exist_ok=True,
    )

    # Save workbook
    wb.save(output_path)
    print(f"\n✅ Excel file saved to: {output_path}")

    return output_path


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate region-based Excel report for RRI DAP Analytics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape live data and generate report
  python region_excel_generator.py
  
  # Use specific date range
  python region_excel_generator.py --start-date 01/01/2026 --end-date 12/01/2026
  
  # Specify output file
  python region_excel_generator.py -o my_report.xlsx
        """,
    )

    parser.add_argument("-o", "--output", type=str, help="Output Excel file path")
    parser.add_argument(
        "--start-date", type=str, help="Start date in DD/MM/YYYY format"
    )
    parser.add_argument("--end-date", type=str, help="End date in DD/MM/YYYY format")
    parser.add_argument(
        "--days-back", type=int, default=7, help="Days back from today (default: 7)"
    )
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Sync data to Google Sheet (requires existing Excel or live scrape)",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("📊 Region-based Excel Generator for RRI DAP Analytics")
    print("=" * 60)

    # 1. Scrape or Load Data
    scraper = SatkerDataScraper()
    satker_data = scraper.scrape_all_satkers(
        args.days_back, args.start_date, args.end_date
    )

    if not satker_data:
        print("❌ No data found.")
        return

    # 2. Generate Excel
    output_path = generate_region_excel(
        satker_data=satker_data,
        output_path=args.output,
        days_back=args.days_back,
        start_date=args.start_date,
        end_date=args.end_date,
        scrape_live=False,  # Already scraped above
    )

    if output_path:
        print("\n" + "=" * 60)
        print("✅ Generation Complete!")
        print("=" * 60)
        print(f"📁 Excel file: {output_path}")
        print(f"📊 Total regions: {len(REGION_SATKER_MAPPING)}")
        total_satkers = sum(len(s) for s in REGION_SATKER_MAPPING.values())
        print(f"📋 Total satuan kerja: {total_satkers}")

    # 3. Google Sheets Sync
    if args.sync:
        print("\n" + "=" * 60)
        print("🔄 Google Sheets Sync")
        print("=" * 60)
        try:
            import sheets_sync

            sheets_sync.run_sync(satker_data)
        except ImportError:
            print("❌ sheets_sync.py not found or dependencies missing.")
        except Exception as e:
            print(f"❌ Sync failed: {e}")


if __name__ == "__main__":
    main()

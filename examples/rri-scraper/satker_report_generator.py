"""
SATKER Report Generator for RRI DAP Analytics

Generates CSV reports matching the Google Sheets format:
SATKER | PAGEVIEW | SESSION | NEW USERS | RETURNING USERS | RANK (PAGEVIEWS) | RANK (SESSION)

This script can:
1. Scrape per-SATKER data from DAP RRI API
2. Convert existing JSON data to the Google Sheets format
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
import json
import csv
import os
import sys
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from dataclasses import dataclass

# ============================================================================
# CONFIGURATION
# ============================================================================

EMAIL = "admin@rri.go.id"
PASSWORD = "!@#$ADMIN4daprri!@#$"

BASE_URL = "https://dap.rri.go.id"
LOGIN_URL = f"{BASE_URL}/"
OUTPUT_DIR = "scraped_data"

# Rate limiting (seconds between requests)
REQUEST_DELAY = 0.3

# Browser-like headers
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "X-Requested-With": "XMLHttpRequest",
}

# Known RRI SATKER codes - add more as needed
# These are typically RRI station identifiers like "jakarta", "surabaya", etc.
# You may need to get the actual list from the DAP admin panel
KNOWN_SATKERS = [
    # Add SATKER codes here when discovered
    # Example: "jakarta", "surabaya", "medan", "makassar", etc.
]


@dataclass
class SatkerStats:
    """Statistics for a single SATKER."""

    name: str
    pageview: int = 0
    session: int = 0
    new_users: int = 0
    returning_users: int = 0
    rank_pageviews: int = 0
    rank_session: int = 0


class SatkerReportGenerator:
    """Generate SATKER reports matching Google Sheets format."""

    def __init__(self, email: str = EMAIL, password: str = PASSWORD):
        self.email = email
        self.password = password
        self.session = self._create_session()
        self.csrf_token: Optional[str] = None
        self.logged_in = False
        os.makedirs(OUTPUT_DIR, exist_ok=True)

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
                    print(f"   ✓ Login successful!")
                    self.logged_in = True
                    return True

            print(f"❌ Login failed.")
            return False

        except Exception as e:
            print(f"❌ Login error: {e}")
            return False

    def _get_date_range(self, days_back: int = 7) -> str:
        """Generate date range string for API calls."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        return f"{start_date.strftime('%d/%m/%Y')} 00:00 - {end_date.strftime('%d/%m/%Y')} 23:59"

    def get_satker_list(self) -> List[str]:
        """Try to fetch list of available SATKERs from the dashboard."""
        if not self.logged_in:
            if not self.login():
                return []

        print("📋 Fetching SATKER list...")

        # Try to get SATKER list from dashboard or API
        try:
            # Check if there's a satker endpoint
            response = self.session.get(f"{BASE_URL}/api/satker/list")
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    print(f"   ✓ Found {len(data)} SATKERs")
                    return data
        except Exception:
            pass

        # Try to extract from dashboard page
        try:
            response = self.session.get(f"{BASE_URL}/dashboard")
            soup = BeautifulSoup(response.text, "html.parser")

            # Look for select/dropdown with satker options
            selects = soup.find_all("select")
            for select in selects:
                if (
                    "satker" in str(select.get("name", "")).lower()
                    or "satker" in str(select.get("id", "")).lower()
                ):
                    options = select.find_all("option")
                    satkers = [opt.get("value") for opt in options if opt.get("value")]
                    if satkers:
                        print(f"   ✓ Found {len(satkers)} SATKERs from dashboard")
                        return satkers
        except Exception as e:
            print(f"   ⚠️  Could not fetch SATKER list: {e}")

        print("   ⚠️  Using predefined SATKER list")
        return KNOWN_SATKERS

    def scrape_satker_data(
        self, satker: str, days_back: int = 7
    ) -> Optional[SatkerStats]:
        """Scrape analytics data for a specific SATKER."""
        if not self.logged_in:
            return None

        params = {
            "date_range": self._get_date_range(days_back),
            "time_span": "auto",
            "satker": satker,
        }

        try:
            time.sleep(REQUEST_DELAY)

            # Get page view total
            response = self.session.get(
                f"{BASE_URL}/api/weblytic/get_page_view_total", params=params
            )
            if response.status_code != 200:
                return None

            pv_data = response.json()

            stats = SatkerStats(name=satker)

            # Extract pageviews
            if isinstance(pv_data, dict):
                stats.pageview = pv_data.get("total", 0)
                stats.session = pv_data.get("total_session", 0)
                stats.new_users = pv_data.get("total_new_user", 0)
                stats.returning_users = pv_data.get("total_returning_user", 0)

            return stats

        except Exception as e:
            print(f"   ❌ Error scraping {satker}: {e}")
            return None

    def scrape_all_satkers(
        self, satkers: List[str] = None, days_back: int = 7
    ) -> List[SatkerStats]:
        """Scrape data for all SATKERs and calculate rankings."""
        if not self.logged_in:
            if not self.login():
                return []

        if not satkers:
            satkers = self.get_satker_list()

        if not satkers:
            print("❌ No SATKERs to scrape")
            return []

        print(f"\n📊 Scraping data for {len(satkers)} SATKERs...")

        all_stats: List[SatkerStats] = []

        for i, satker in enumerate(satkers, 1):
            print(f"   [{i}/{len(satkers)}] Scraping {satker}...", end=" ")
            stats = self.scrape_satker_data(satker, days_back)
            if stats:
                all_stats.append(stats)
                print(f"✓ (PV: {stats.pageview:,}, Sessions: {stats.session:,})")
            else:
                print("✗")

        # Calculate rankings
        if all_stats:
            # Rank by pageviews
            sorted_by_pv = sorted(all_stats, key=lambda x: x.pageview, reverse=True)
            for rank, stats in enumerate(sorted_by_pv, 1):
                stats.rank_pageviews = rank

            # Rank by sessions
            sorted_by_session = sorted(all_stats, key=lambda x: x.session, reverse=True)
            for rank, stats in enumerate(sorted_by_session, 1):
                stats.rank_session = rank

        return all_stats

    def generate_csv(self, stats_list: List[SatkerStats], filename: str = None) -> str:
        """Generate CSV matching Google Sheets format."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"satker_report_{timestamp}.csv"

        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)

            # Write header matching Google Sheets format
            writer.writerow(
                [
                    "SATKER",
                    "PAGEVIEW",
                    "SESSION",
                    "NEW USERS",
                    "RETURNING USERS",
                    "RANK (PAGEVIEWS)",
                    "RANK (SESSION)",
                ]
            )

            # Sort by pageview rank for output
            sorted_stats = sorted(stats_list, key=lambda x: x.rank_pageviews)

            for stats in sorted_stats:
                writer.writerow(
                    [
                        stats.name,
                        stats.pageview,
                        stats.session,
                        stats.new_users,
                        stats.returning_users,
                        stats.rank_pageviews,
                        stats.rank_session,
                    ]
                )

        print(f"\n💾 CSV saved to: {filepath}")
        return filepath


def convert_existing_json_to_csv(json_path: str, output_path: str = None) -> str:
    """
    Convert an existing JSON file with per-satker data to CSV format.

    This function expects JSON in the format:
    {
        "satkers": [
            {"name": "...", "pageview": N, "session": N, ...},
            ...
        ]
    }
    """
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not output_path:
        base = os.path.splitext(json_path)[0]
        output_path = f"{base}_converted.csv"

    stats_list = []

    # Parse JSON data
    satkers = data.get("satkers", [])
    if not satkers and isinstance(data, list):
        satkers = data

    for item in satkers:
        stats = SatkerStats(
            name=item.get("name", item.get("satker", "Unknown")),
            pageview=item.get("pageview", item.get("total", 0)),
            session=item.get("session", item.get("total_session", 0)),
            new_users=item.get("new_users", item.get("total_new_user", 0)),
            returning_users=item.get(
                "returning_users", item.get("total_returning_user", 0)
            ),
        )
        stats_list.append(stats)

    # Calculate rankings
    sorted_by_pv = sorted(stats_list, key=lambda x: x.pageview, reverse=True)
    for rank, stats in enumerate(sorted_by_pv, 1):
        stats.rank_pageviews = rank

    sorted_by_session = sorted(stats_list, key=lambda x: x.session, reverse=True)
    for rank, stats in enumerate(sorted_by_session, 1):
        stats.rank_session = rank

    # Write CSV
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "SATKER",
                "PAGEVIEW",
                "SESSION",
                "NEW USERS",
                "RETURNING USERS",
                "RANK (PAGEVIEWS)",
                "RANK (SESSION)",
            ]
        )

        sorted_stats = sorted(stats_list, key=lambda x: x.rank_pageviews)
        for stats in sorted_stats:
            writer.writerow(
                [
                    stats.name,
                    stats.pageview,
                    stats.session,
                    stats.new_users,
                    stats.returning_users,
                    stats.rank_pageviews,
                    stats.rank_session,
                ]
            )

    print(f"💾 Converted CSV saved to: {output_path}")
    return output_path


def main():
    """Main entry point."""
    print("=" * 60)
    print("📊 SATKER Report Generator for Google Sheets")
    print("=" * 60)

    # Parse command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--convert" and len(sys.argv) > 2:
            # Convert existing JSON to CSV
            json_path = sys.argv[2]
            output_path = sys.argv[3] if len(sys.argv) > 3 else None
            convert_existing_json_to_csv(json_path, output_path)
            return
        elif sys.argv[1] == "--help":
            print("\nUsage:")
            print(
                "  python satker_report_generator.py              # Scrape all SATKERs"
            )
            print(
                "  python satker_report_generator.py --convert <json_file>  # Convert JSON to CSV"
            )
            print(
                "  python satker_report_generator.py --satkers s1,s2,s3     # Scrape specific SATKERs"
            )
            return
        elif sys.argv[1] == "--satkers" and len(sys.argv) > 2:
            satkers = sys.argv[2].split(",")
        else:
            satkers = None
    else:
        satkers = None

    # Create generator and scrape
    generator = SatkerReportGenerator()

    if not generator.login():
        print("\n❌ Login failed. Exiting.")
        sys.exit(1)

    # Scrape all SATKERs
    stats = generator.scrape_all_satkers(satkers)

    if stats:
        # Generate CSV
        csv_path = generator.generate_csv(stats)

        print("\n" + "=" * 60)
        print("✅ Report Generation Complete!")
        print("=" * 60)
        print(f"📁 CSV Report: {csv_path}")
        print(f"📊 Total SATKERs: {len(stats)}")
    else:
        print("\n⚠️  No SATKER data collected.")
        print("\nTo manually specify SATKERs, run:")
        print("  python satker_report_generator.py --satkers jakarta,surabaya,medan")


if __name__ == "__main__":
    main()

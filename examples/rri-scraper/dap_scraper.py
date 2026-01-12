"""
DAP RRI Analytics Scraper

Scrapes all analytics data from https://dap.rri.go.id with authenticated session.
Discovered endpoints: weblytic, streaming, ga_elastic, and SimilarWeb data.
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

# ============================================================================
# CONFIGURATION
# ============================================================================

EMAIL = "admin@rri.go.id"
PASSWORD = "!@#$ADMIN4daprri!@#$"

BASE_URL = "https://dap.rri.go.id"
LOGIN_URL = f"{BASE_URL}/"
DASHBOARD_URL = f"{BASE_URL}/dashboard"

# Output directory
OUTPUT_DIR = "scraped_data"

# Rate limiting (seconds between requests)
REQUEST_DELAY = 0.5

# Browser-like headers
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "X-Requested-With": "XMLHttpRequest",
}

# ============================================================================
# API ENDPOINTS
# ============================================================================

WEBLYTIC_ENDPOINTS = {
    "page_view_total": "api/weblytic/get_page_view_total",
    "session_total": "api/weblytic/get_session_total",
    "user_total": "api/weblytic/get_user_total",
    "new_user_total": "api/weblytic/get_new_user_total",
    "traffic_hour_day": "api/weblytic/get_traffic_hour_day",
    "traffic_utm_source": "api/weblytic/get_traffic_utm_source_nested_source",
    "traffic_url_path": "api/weblytic/get_traffic_url_path",
}

STREAMING_ENDPOINTS = {
    "hits_hour_day": "api/streaming/get_hits_hour_day",
    "hits_city": "api/streaming/get_hits_city",
    "hits_country": "api/streaming/get_hits_country",
    "hits_programa": "api/streaming/get_hits_programa",
    "hits_total": "api/streaming/get_hits_total",
}

GA_ELASTIC_ENDPOINTS = {
    "page_view_total": "api/ga_elastic/get_page_view_total",
    "session_source": "api/ga_elastic/get_session_source",
    "session_channel_group": "api/ga_elastic/get_session_default_channel_group",
}


class DAPScraper:
    """Scraper for DAP RRI analytics platform."""

    def __init__(self, email: str, password: str, output_dir: str = OUTPUT_DIR):
        self.email = email
        self.password = password
        self.output_dir = output_dir
        self.session = self._create_session()
        self.csrf_token: Optional[str] = None
        self.logged_in = False

        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)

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
        """Login to DAP RRI and establish session."""
        print("🔐 Logging in to DAP RRI...")

        try:
            # Get login page and CSRF token
            response = self.session.get(LOGIN_URL)
            response.raise_for_status()

            self.csrf_token = self._extract_csrf_token(response.text)
            if not self.csrf_token:
                print("❌ Could not extract CSRF token")
                return False

            print(f"   ✓ Got CSRF token: {self.csrf_token[:20]}...")

            # Prepare login data
            login_data = {
                "_token": self.csrf_token,
                "email": self.email,
                "password": self.password,
            }

            # Add CSRF to headers
            self.session.headers.update(
                {
                    "X-CSRF-TOKEN": self.csrf_token,
                    "Referer": LOGIN_URL,
                }
            )

            # Submit login
            response = self.session.post(
                LOGIN_URL, data=login_data, allow_redirects=True
            )

            # Check if redirected to dashboard (success)
            if "dashboard" in response.url or response.status_code == 200:
                # Verify by checking for login indicators
                if "login" not in response.url.lower():
                    print(f"   ✓ Login successful! Redirected to: {response.url}")
                    self.logged_in = True
                    return True

            print(f"❌ Login failed. Final URL: {response.url}")
            return False

        except Exception as e:
            print(f"❌ Login error: {e}")
            return False

    def _get_date_range(
        self, days_back: int = 7, start_date: str = None, end_date: str = None
    ) -> str:
        """Generate date range string for API calls.

        Args:
            days_back: Number of days back from today (used if start_date/end_date not provided)
            start_date: Optional start date in format 'DD/MM/YYYY'
            end_date: Optional end date in format 'DD/MM/YYYY'

        Returns:
            Date range string in format 'DD/MM/YYYY HH:MM - DD/MM/YYYY HH:MM'
        """
        if start_date and end_date:
            return f"{start_date} 00:00 - {end_date} 23:59"

        end = datetime.now()
        start = end - timedelta(days=days_back)
        return f"{start.strftime('%d/%m/%Y')} 00:00 - {end.strftime('%d/%m/%Y')} 23:59"

    def _make_api_request(
        self, endpoint: str, params: Dict[str, Any] = None
    ) -> Optional[Dict]:
        """Make authenticated API request."""
        if not self.logged_in:
            print("⚠️  Not logged in. Call login() first.")
            return None

        url = f"{BASE_URL}/{endpoint}"

        try:
            time.sleep(REQUEST_DELAY)  # Rate limiting
            response = self.session.get(url, params=params)
            response.raise_for_status()

            # Try to parse as JSON
            try:
                return response.json()
            except json.JSONDecodeError:
                return {"raw_html": response.text[:1000]}

        except Exception as e:
            print(f"   ❌ API error for {endpoint}: {e}")
            return None

    def scrape_weblytic(
        self,
        satker: str = None,
        days_back: int = 7,
        start_date: str = None,
        end_date: str = None,
    ) -> Dict[str, Any]:
        """Scrape website portal analytics (weblytic endpoints).

        Args:
            satker: SATKER code to filter by. If None or empty string, fetches all regions.
            days_back: Number of days back from today (used if start_date/end_date not provided)
            start_date: Optional start date in format 'DD/MM/YYYY'
            end_date: Optional end date in format 'DD/MM/YYYY'
        """
        print("\n📊 Scraping Website Portal Analytics...")

        params = {
            "date_range": self._get_date_range(days_back, start_date, end_date),
            "time_span": "auto",
        }
        # Only add satker param if provided - omit for "All Regions"
        if satker:
            params["satker"] = satker

        results = {}
        for name, endpoint in WEBLYTIC_ENDPOINTS.items():
            print(f"   📈 Fetching {name}...")
            data = self._make_api_request(endpoint, params)
            if data:
                results[name] = data
                print(f"      ✓ Got {name}")
            else:
                results[name] = None
                print(f"      ✗ Failed {name}")

        return results

    def scrape_streaming(
        self,
        satker: str = None,
        port: str = None,
        days_back: int = 7,
        start_date: str = None,
        end_date: str = None,
    ) -> Dict[str, Any]:
        """Scrape audio streaming analytics.

        Args:
            satker: SATKER code to filter by. If None or empty string, fetches all regions.
            port: Optional port filter
            days_back: Number of days back from today (used if start_date/end_date not provided)
            start_date: Optional start date in format 'DD/MM/YYYY'
            end_date: Optional end date in format 'DD/MM/YYYY'
        """
        print("\n🎵 Scraping Audio Streaming Analytics...")

        params = {
            "date_range": self._get_date_range(days_back, start_date, end_date),
            "time_span": "auto",
        }
        # Only add satker param if provided - omit for "All Regions"
        if satker:
            params["satker"] = satker
        if port:
            params["port"] = port

        results = {}
        for name, endpoint in STREAMING_ENDPOINTS.items():
            print(f"   📈 Fetching {name}...")
            data = self._make_api_request(endpoint, params)
            if data:
                results[name] = data
                print(f"      ✓ Got {name}")
            else:
                results[name] = None
                print(f"      ✗ Failed {name}")

        return results

    def scrape_google_analytics(
        self,
        domain: str = "rricoid",
        days_back: int = 7,
        start_date: str = None,
        end_date: str = None,
    ) -> Dict[str, Any]:
        """Scrape Google Analytics integration data.

        Args:
            domain: Domain to fetch analytics for
            days_back: Number of days back from today (used if start_date/end_date not provided)
            start_date: Optional start date in format 'DD/MM/YYYY'
            end_date: Optional end date in format 'DD/MM/YYYY'
        """
        print("\n📊 Scraping Google Analytics Data...")

        params = {
            "date_range": self._get_date_range(days_back, start_date, end_date),
            "domain": domain,
            "size": 100,
        }

        results = {}
        for name, endpoint in GA_ELASTIC_ENDPOINTS.items():
            print(f"   📈 Fetching {name}...")
            data = self._make_api_request(endpoint, params)
            if data:
                results[name] = data
                print(f"      ✓ Got {name}")
            else:
                results[name] = None
                print(f"      ✗ Failed {name}")

        return results

    def scrape_similar_web(
        self, primary: str = "rri.co.id", month: str = None, year: str = None
    ) -> Dict[str, Any]:
        """Scrape SimilarWeb traffic engagement data."""
        print("\n🌐 Scraping SimilarWeb Traffic Data...")

        if not month:
            month = datetime.now().strftime("%m")
        if not year:
            year = datetime.now().strftime("%Y")

        url = f"{BASE_URL}/similar/traffic-engagement"
        params = {
            "month": month,
            "year": year,
            "primary": primary,
        }

        try:
            time.sleep(REQUEST_DELAY)
            response = self.session.get(url, params=params)
            response.raise_for_status()

            # Parse HTML for data
            soup = BeautifulSoup(response.text, "html.parser")

            # Extract key metrics from the page
            results = {
                "url": response.url,
                "status": response.status_code,
                "html_length": len(response.text),
            }

            # Try to find data tables or cards
            cards = soup.find_all("div", class_="card")
            if cards:
                results["cards_found"] = len(cards)

            print(f"   ✓ Got SimilarWeb data ({len(response.text)} bytes)")
            return results

        except Exception as e:
            print(f"   ❌ SimilarWeb error: {e}")
            return None

    def scrape_all(
        self,
        satker: str = None,
        days_back: int = 7,
        start_date: str = None,
        end_date: str = None,
    ) -> Dict[str, Any]:
        """Scrape all analytics data.

        Args:
            satker: SATKER code to filter by. If None or empty string, fetches all regions.
            days_back: Number of days back from today (used if start_date/end_date not provided)
            start_date: Optional start date in format 'DD/MM/YYYY' (e.g., '01/01/2026')
            end_date: Optional end date in format 'DD/MM/YYYY' (e.g., '31/01/2026')
        """
        if not self.logged_in:
            if not self.login():
                return None

        print("\n" + "=" * 60)
        print("🚀 Starting Full Analytics Scrape")
        if start_date and end_date:
            print(f"📅 Date Range: {start_date} - {end_date}")
        else:
            print(f"📅 Date Range: Last {days_back} days")
        print(f"🌍 Region: {satker if satker else 'All Regions'}")
        print("=" * 60)

        all_data = {
            "scraped_at": datetime.now().isoformat(),
            "date_range_days": days_back,
            "start_date": start_date,
            "end_date": end_date,
            "satker": satker if satker else "all",
            "weblytic": self.scrape_weblytic(satker, days_back, start_date, end_date),
            "streaming": self.scrape_streaming(
                satker, days_back=days_back, start_date=start_date, end_date=end_date
            ),
            "google_analytics": self.scrape_google_analytics(
                days_back=days_back, start_date=start_date, end_date=end_date
            ),
            "similar_web": self.scrape_similar_web(),
        }

        return all_data

    def save_to_json(self, data: Dict, filename: str = None) -> str:
        """Save scraped data to JSON file."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"dap_analytics_{timestamp}.json"

        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

        print(f"\n💾 Saved to: {filepath}")
        return filepath

    def save_summary_csv(self, data: Dict, filename: str = None) -> str:
        """Save summary metrics to CSV."""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"dap_summary_{timestamp}.csv"

        filepath = os.path.join(self.output_dir, filename)

        rows = []

        # Extract key metrics
        if data.get("weblytic"):
            web = data["weblytic"]
            if web.get("page_view_total"):
                rows.append(["weblytic", "page_views", str(web["page_view_total"])])
            if web.get("session_total"):
                rows.append(["weblytic", "sessions", str(web["session_total"])])
            if web.get("user_total"):
                rows.append(["weblytic", "users", str(web["user_total"])])

        if data.get("streaming"):
            stream = data["streaming"]
            if stream.get("hits_total"):
                rows.append(["streaming", "total_hits", str(stream["hits_total"])])

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["category", "metric", "value"])
            writer.writerows(rows)

        print(f"💾 Saved summary to: {filepath}")
        return filepath


def parse_args():
    """Parse command line arguments."""
    import argparse

    parser = argparse.ArgumentParser(
        description="DAP RRI Analytics Scraper - Scrape analytics data from dap.rri.go.id",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape all regions for the last 7 days
  python dap_scraper.py
  
  # Scrape all regions for a specific date range (matching dashboard filter)
  python dap_scraper.py --start-date 01/01/2026 --end-date 31/01/2026
  
  # Scrape a specific region
  python dap_scraper.py --satker jakarta
  
  # Scrape specific region with date range
  python dap_scraper.py --satker surabaya --start-date 01/01/2026 --end-date 15/01/2026
  
  # Test mode (limited scope)
  python dap_scraper.py --test
        """,
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date in DD/MM/YYYY format (e.g., 01/01/2026)",
    )
    parser.add_argument(
        "--end-date", type=str, help="End date in DD/MM/YYYY format (e.g., 31/01/2026)"
    )
    parser.add_argument(
        "--days-back",
        type=int,
        default=7,
        help="Number of days back from today (default: 7, ignored if start-date/end-date provided)",
    )
    parser.add_argument(
        "--satker",
        type=str,
        default=None,
        help="SATKER/Region code to filter by. Leave empty for 'All Regions'",
    )
    parser.add_argument(
        "--test", action="store_true", help="Run in test mode (limited scope)"
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()

    print("=" * 60)
    print("🔍 DAP RRI Analytics Scraper")
    print("=" * 60)

    # Create scraper
    scraper = DAPScraper(EMAIL, PASSWORD)

    # Login
    if not scraper.login():
        print("\n❌ Failed to login. Exiting.")
        sys.exit(1)

    # Scrape all data
    if args.test:
        print("\n🧪 Running in TEST mode (limited scope)")
        data = {
            "scraped_at": datetime.now().isoformat(),
            "mode": "test",
            "weblytic": scraper.scrape_weblytic(
                satker=args.satker,
                days_back=args.days_back,
                start_date=args.start_date,
                end_date=args.end_date,
            ),
        }
    else:
        data = scraper.scrape_all(
            satker=args.satker,
            days_back=args.days_back,
            start_date=args.start_date,
            end_date=args.end_date,
        )

    if data:
        # Save results
        json_path = scraper.save_to_json(data)
        csv_path = scraper.save_summary_csv(data)

        # Export to Excel
        try:
            from json_to_excel import convert_json_to_excel

            excel_path = convert_json_to_excel(json_path)
        except ImportError:
            print("⚠️  json_to_excel module not found. Skipping Excel export.")
            excel_path = None
        except Exception as e:
            print(f"⚠️  Excel export failed: {e}")
            excel_path = None

        print("\n" + "=" * 60)
        print("✅ Scraping Complete!")
        print("=" * 60)
        print(f"📁 JSON:  {json_path}")
        print(f"📁 CSV:   {csv_path}")
        if excel_path:
            print(f"📁 Excel: {excel_path}")
    else:
        print("\n❌ Scraping failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()

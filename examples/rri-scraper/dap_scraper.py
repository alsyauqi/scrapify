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

    def _get_date_range(self, days_back: int = 7) -> str:
        """Generate date range string for API calls."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        return f"{start_date.strftime('%d/%m/%Y')} 00:00 - {end_date.strftime('%d/%m/%Y')} 23:59"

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

    def scrape_weblytic(self, satker: str = None, days_back: int = 7) -> Dict[str, Any]:
        """Scrape website portal analytics (weblytic endpoints)."""
        print("\n📊 Scraping Website Portal Analytics...")

        params = {
            "date_range": self._get_date_range(days_back),
            "time_span": "auto",
        }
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
        self, satker: str = None, port: str = None, days_back: int = 7
    ) -> Dict[str, Any]:
        """Scrape audio streaming analytics."""
        print("\n🎵 Scraping Audio Streaming Analytics...")

        params = {
            "date_range": self._get_date_range(days_back),
            "time_span": "auto",
        }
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
        self, domain: str = "rricoid", days_back: int = 7
    ) -> Dict[str, Any]:
        """Scrape Google Analytics integration data."""
        print("\n📊 Scraping Google Analytics Data...")

        params = {
            "date_range": self._get_date_range(days_back),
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

    def scrape_all(self, satker: str = None, days_back: int = 7) -> Dict[str, Any]:
        """Scrape all analytics data."""
        if not self.logged_in:
            if not self.login():
                return None

        print("\n" + "=" * 60)
        print("🚀 Starting Full Analytics Scrape")
        print("=" * 60)

        all_data = {
            "scraped_at": datetime.now().isoformat(),
            "date_range_days": days_back,
            "satker": satker,
            "weblytic": self.scrape_weblytic(satker, days_back),
            "streaming": self.scrape_streaming(satker, days_back=days_back),
            "google_analytics": self.scrape_google_analytics(days_back=days_back),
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


def main():
    """Main entry point."""
    print("=" * 60)
    print("🔍 DAP RRI Analytics Scraper")
    print("=" * 60)

    # Check for test mode
    test_mode = "--test" in sys.argv

    # Create scraper
    scraper = DAPScraper(EMAIL, PASSWORD)

    # Login
    if not scraper.login():
        print("\n❌ Failed to login. Exiting.")
        sys.exit(1)

    # Scrape all data
    if test_mode:
        print("\n🧪 Running in TEST mode (limited scope)")
        data = {
            "scraped_at": datetime.now().isoformat(),
            "mode": "test",
            "weblytic": scraper.scrape_weblytic(days_back=1),
        }
    else:
        data = scraper.scrape_all(days_back=7)

    if data:
        # Save results
        json_path = scraper.save_to_json(data)
        csv_path = scraper.save_summary_csv(data)

        print("\n" + "=" * 60)
        print("✅ Scraping Complete!")
        print("=" * 60)
        print(f"📁 JSON: {json_path}")
        print(f"📁 CSV:  {csv_path}")
    else:
        print("\n❌ Scraping failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()

"""
Data Accuracy Verification Script
Validates that scraped data matches the RRI DAP API responses
"""

import requests
from bs4 import BeautifulSoup
import time
import os
from datetime import datetime, timedelta

BASE_URL = "https://dap.rri.go.id"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/html, */*",
    "X-Requested-With": "XMLHttpRequest",
}

# Sample satkers to verify (from different regions)
SAMPLE_SATKERS = [
    ("jakarta", "JAKARTA & JAWA BARAT"),
    ("bandung", "JAKARTA & JAWA BARAT"),
    ("surabaya", "JAWA TIMUR"),
    ("semarang", "JAWA TENGAH"),
    ("bandarlampung", "LAMPUNG & BANTEN"),
    ("medan", "SUMATERA UTARA"),
    ("makassar", "SULAWESI"),
]


def login():
    """Login to RRI DAP"""
    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        r = session.get(BASE_URL)
        soup = BeautifulSoup(r.text, "html.parser")
        token = soup.find("meta", {"name": "csrf-token"})["content"]

        login_data = {
            "_token": token,
            "email": "admin@rri.go.id",
            "password": "!@#$ADMIN4daprri!@#$",
        }

        session.post(BASE_URL, data=login_data)
        return session
    except Exception as e:
        print(f"Login failed: {e}")
        return None


def get_date_range(days_back=7):
    """Generate date range string"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    return f"{start_date.strftime('%d/%m/%Y')} - {end_date.strftime('%d/%m/%Y')}"


def verify_satker(session, satker_code, expected_region):
    """Verify a single satker's data"""
    print(f"\n{'=' * 60}")
    print(f"Verifying: {satker_code.upper()}")
    print(f"Expected Region: {expected_region}")
    print(f"{'=' * 60}")

    params = {
        "date_range": get_date_range(7),
        "time_span": "auto",
        "satker": satker_code,
    }

    try:
        time.sleep(0.3)

        # Get page view data
        r = session.get(f"{BASE_URL}/api/weblytic/get_page_view_total", params=params)

        if r.status_code != 200:
            print(f"❌ API returned status code: {r.status_code}")
            return None

        data = r.json()

        if isinstance(data, dict):
            pageview = data.get("total", 0)
            session_count = data.get("total_session", 0)
            new_users = data.get("total_new_user", 0)
            returning_users = data.get("total_returning_user", 0)

            print(f"✅ Data Retrieved Successfully:")
            print(f"   Pageviews:       {pageview:,}")
            print(f"   Sessions:        {session_count:,}")
            print(f"   New Users:       {new_users:,}")
            print(f"   Returning Users: {returning_users:,}")

            # Validation checks
            if pageview == 0 and session_count == 0:
                print(f"⚠️  WARNING: Zero data - might be inactive or ID mismatch")
            elif pageview < session_count:
                print(f"⚠️  WARNING: Pageviews < Sessions (unusual but possible)")
            else:
                print(f"✓ Data looks consistent")

            return {
                "satker": satker_code,
                "region": expected_region,
                "pageview": pageview,
                "session": session_count,
                "new_users": new_users,
                "returning_users": returning_users,
                "status": "OK" if pageview > 0 else "ZERO_DATA",
            }
        else:
            print(f"❌ Unexpected API response format")
            return None

    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def log(msg):
    """Print and write to file"""
    print(msg)
    with open("verification_report.txt", "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def main():
    # Clear previous report
    if os.path.exists("verification_report.txt"):
        os.remove("verification_report.txt")

    log("=" * 60)
    log("RRI DAP Data Accuracy Verification")
    log("=" * 60)
    log(f"Date Range: Last 7 days")
    log(f"Samples to verify: {len(SAMPLE_SATKERS)}")
    log("")

    session = login()
    if not session:
        log("Failed to login. Cannot proceed.")
        return

    log("Login successful")
    log("")

    results = []
    for satker, region in SAMPLE_SATKERS:
        log(f"\n{'=' * 60}")
        log(f"Verifying: {satker.upper()}")
        log(f"Expected Region: {region}")
        log(f"{'=' * 60}")

        params = {
            "date_range": get_date_range(7),
            "time_span": "auto",
            "satker": satker,
        }

        try:
            time.sleep(0.3)

            r = session.get(
                f"{BASE_URL}/api/weblytic/get_page_view_total", params=params
            )

            if r.status_code != 200:
                log(f"API returned status code: {r.status_code}")
                continue

            data = r.json()

            if isinstance(data, dict):
                pageview = data.get("total", 0)
                session_count = data.get("total_session", 0)
                new_users = data.get("total_new_user", 0)
                returning_users = data.get("total_returning_user", 0)

                log(f"Data Retrieved:")
                log(f"   Pageviews:       {pageview:,}")
                log(f"   Sessions:        {session_count:,}")
                log(f"   New Users:       {new_users:,}")
                log(f"   Returning Users: {returning_users:,}")

                if pageview == 0 and session_count == 0:
                    log(f"WARNING: Zero data - might be inactive or ID mismatch")
                    status = "ZERO_DATA"
                elif pageview < session_count:
                    log(f"WARNING: Pageviews < Sessions (unusual)")
                    status = "OK"
                else:
                    log(f"Data looks consistent")
                    status = "OK"

                results.append(
                    {
                        "satker": satker,
                        "region": region,
                        "pageview": pageview,
                        "session": session_count,
                        "new_users": new_users,
                        "returning_users": returning_users,
                        "status": status,
                    }
                )

        except Exception as e:
            log(f"Error: {e}")

    # Summary
    log("\n" + "=" * 60)
    log("VERIFICATION SUMMARY")
    log("=" * 60)

    total = len(results)
    with_data = sum(1 for r in results if r["status"] == "OK")
    zero_data = sum(1 for r in results if r["status"] == "ZERO_DATA")

    log(f"Total Verified: {total}")
    log(f"With Data:      {with_data} ({with_data / total * 100:.1f}%)")
    log(f"Zero Data:      {zero_data} ({zero_data / total * 100:.1f}%)")

    if zero_data > 0:
        log("\nSatkers with zero data:")
        for r in results:
            if r["status"] == "ZERO_DATA":
                log(f"   - {r['satker']} ({r['region']})")

    log("\nVerification complete!")
    log("\nCompare with Google Sheet:")
    log(
        "https://docs.google.com/spreadsheets/d/1adBiv_zSpTn2ZAzItFtwpNNwTz34U-zE1qjKeaUbQdE/edit"
    )


if __name__ == "__main__":
    main()

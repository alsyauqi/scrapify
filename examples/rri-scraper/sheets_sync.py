"""
Google Sheets Sync for RRI Analytics

Synchronizes generated Excel report data to a Google Sheet.
Requires a Service Account JSON key.
"""

import sys
import os
from typing import Dict, Optional

try:
    import gspread
    from oauth2client.service_account import ServiceAccountCredentials
except ImportError:
    print("❌ gspread or oauth2client is missing. Installing...")
    import subprocess

    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "gspread", "oauth2client"]
    )
    import gspread
    from oauth2client.service_account import ServiceAccountCredentials


# ============================================================================
# CONFIGURATION
# ============================================================================

# Scopes required for Google Sheets API
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Provide the name of your key file here
KEY_FILE_NAMES = [
    "service_account.json",
    "credentials.json",
    "key.json",
    "my-project-44457-a72e7326a0a5.json",
]

# Target Sheet URL
SHEET_URL = "https://docs.google.com/spreadsheets/d/1adBiv_zSpTn2ZAzItFtwpNNwTz34U-zE1qjKeaUbQdE/edit?gid=0#gid=0"


class SheetSyncer:
    def __init__(self, key_file: str = None):
        self.key_file = self._find_key_file(key_file)
        self.client = None

        if self.key_file:
            self._authenticate()
        else:
            print("⚠️  No Google Cloud Service Account key found.")
            print(
                "   Please upload your JSON key file (e.g., 'service_account.json') to this directory."
            )

    def _find_key_file(self, provided_path: str = None) -> Optional[str]:
        """Find the service account key file."""
        if provided_path and os.path.exists(provided_path):
            return provided_path

        for name in KEY_FILE_NAMES:
            if os.path.exists(name):
                return name

        # Access sibling directory if needed (e.g. if running from examples/rri-scraper)
        # Scan current dir
        files = [
            f
            for f in os.listdir(".")
            if f.endswith(".json") and ("service" in f or "cred" in f or "key" in f)
        ]
        if files:
            return files[0]

        return None

    def _authenticate(self):
        """Authenticate with Google Sheets API."""
        try:
            print(f"🔐 Authenticating with {self.key_file}...")
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                self.key_file, SCOPES
            )
            self.client = gspread.authorize(creds)
            print("   ✓ Authentication successful")
        except Exception as e:
            print(f"❌ Authentication failed: {e}")
            self.client = None

    def sync_data(self, satker_data: Dict[str, Dict]):
        """
        Sync data to the Google Sheet.
        Expects satker_data dictionary.
        Target format: SATKER | PAGEVIEW | SESSION | NEW USERS | RETURNING USERS | RANK (PAGEVIEWS) | RANK (SESSION)
        """
        if not self.client:
            print("❌ Cannot sync: Not authenticated.")
            return

        try:
            print("📄 Opening Google Sheet...")
            sheet = self.client.open_by_url(SHEET_URL)
            worksheet = sheet.get_worksheet(
                0
            )  # Assume first sheet, or find by name if needed

            print(f"   ✓ Opened '{sheet.title}'")

            # Prepare data rows
            print("📦 Preparing data for upload...")

            # 1. Flatten and sort data
            all_items = []
            for satker, metrics in satker_data.items():
                if metrics.get("pageview", 0) > 0 or metrics.get("session", 0) > 0:
                    all_items.append({"satker": satker, **metrics})

            # 2. Calculate ranks
            all_items.sort(key=lambda x: x.get("pageview", 0), reverse=True)
            for i, item in enumerate(all_items, 1):
                item["rank_pv"] = i

            all_items.sort(key=lambda x: x.get("session", 0), reverse=True)
            for i, item in enumerate(all_items, 1):
                item["rank_session"] = i

            # 3. Sort by rank_pv for final display
            all_items.sort(key=lambda x: x["rank_pv"])

            # 4. Create row data (list of lists)
            headers = [
                "SATKER",
                "PAGEVIEW",
                "SESSION",
                "NEW USERS",
                "RETURNING USERS",
                "RANK (PAGEVIEWS)",
                "RANK (SESSION)",
            ]
            rows = [headers]

            for item in all_items:
                # Use display name if available, handle imports cleanly by simple capitalization
                name = item["satker"]
                display_name = name.replace("_", " ").title()

                rows.append(
                    [
                        display_name,
                        item.get("pageview", 0),
                        item.get("session", 0),
                        item.get("new_users", 0),
                        item.get("returning_users", 0),
                        item.get("rank_pv", 0),
                        item.get("rank_session", 0),
                    ]
                )

            # 5. Clear and Update
            print(f"🚀 Uploading {len(rows) - 1} rows to Google Sheet...")
            worksheet.clear()
            worksheet.update(values=rows)

            # 6. Apply formatting (optional but nice)
            try:
                # Header bold
                worksheet.format("A1:G1", {"textFormat": {"bold": True}})
            except Exception:
                pass

            print("\n✅ Google Sheet sync complete!")
            print(f"🔗 URL: {SHEET_URL}")

        except Exception as e:
            print(f"❌ Google Sheet Sync Error: {e}")
            if "insufficient permissions" in str(e).lower():
                print("\n⚠️  PERMISSION ERROR:")
                print(
                    f"   Please share the Google Sheet with the client email found in {self.key_file}"
                )


def run_sync(satker_data: Dict[str, Dict]):
    syncer = SheetSyncer()
    syncer.sync_data(satker_data)


if __name__ == "__main__":
    print("Please run region_excel_generator.py which calls this script.")

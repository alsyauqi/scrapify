import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
KEY_FILE = "my-project-44457-a72e7326a0a5.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1adBiv_zSpTn2ZAzItFtwpNNwTz34U-zE1qjKeaUbQdE/edit?gid=0#gid=0"


def test_access():
    print(f"Testing access with key: {KEY_FILE}")
    if not os.path.exists(KEY_FILE):
        print("Key file not found!")
        return

    try:
        creds = ServiceAccountCredentials.from_json_keyfile_name(KEY_FILE, SCOPES)
        print("Credentials loaded.")
        client = gspread.authorize(creds)
        print("Client authorized.")

        print(f"Opening sheet: {SHEET_URL}")
        sheet = client.open_by_url(SHEET_URL)
        print(f"SUCCESS! Sheet title: {sheet.title}")

    except:
        print("FAILED. Check error_log.txt")
        import traceback

        with open("error_log.txt", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())


if __name__ == "__main__":
    test_access()

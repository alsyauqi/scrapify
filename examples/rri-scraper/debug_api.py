import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os
import traceback

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
KEY_FILE = "my-project-44457-a72e7326a0a5.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1adBiv_zSpTn2ZAzItFtwpNNwTz34U-zE1qjKeaUbQdE/edit?gid=0#gid=0"


def log(msg):
    print(msg)
    with open("debug_log.txt", "a", encoding="utf-8") as f:
        f.write(msg + "\n")


if os.path.exists("debug_log.txt"):
    os.remove("debug_log.txt")

try:
    log(f"Testing key: {KEY_FILE}")
    creds = ServiceAccountCredentials.from_json_keyfile_name(KEY_FILE, SCOPES)
    log("Creds loaded.")

    client = gspread.authorize(creds)
    log("Client authorized.")

    log(f"Opening sheet: {SHEET_URL}")
    sheet = client.open_by_url(SHEET_URL)
    log(f"SUCCESS! Sheet: {sheet.title}")

except Exception:
    log("FAILED.")
    log(traceback.format_exc())

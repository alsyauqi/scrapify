import requests
from bs4 import BeautifulSoup
import re

URL = "https://dap.rri.go.id/dashboard"
API_URL = "https://dap.rri.go.id/api/satker/list"

# Use HEADERS from region_excel_generator
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "application/json, text/html, */*",
    "X-Requested-With": "XMLHttpRequest",
}


def check_satkers():
    print("Checking available Satkers...")
    session = requests.Session()
    session.headers.update(HEADERS)

    # 1. Login
    try:
        resp = session.get("https://dap.rri.go.id/")
        soup = BeautifulSoup(resp.text, "html.parser")
        token = soup.find("meta", {"name": "csrf-token"})["content"]

        login_data = {
            "_token": token,
            "email": "admin@rri.go.id",
            "password": "!@#$ADMIN4daprri!@#$",
        }

        session.post("https://dap.rri.go.id/", data=login_data)
        print("Logged in.")
    except Exception as e:
        print(f"Login failed: {e}")
        return

    # 2. Get List from API
    try:
        resp = session.get(API_URL)
        if resp.status_code == 200:
            data = resp.json()
            print("\nAPI Satkers:")
            if isinstance(data, list):
                for item in data:
                    print(f" - {item}")
    except Exception as e:
        print(f"API failed: {e}")

    # 3. Get List from Dashboard HTML
    try:
        resp = session.get(URL)
        soup = BeautifulSoup(resp.text, "html.parser")

        print("\nDashboard Select Options:")
        selects = soup.find_all("select")
        for s in selects:
            print(f"Select name={s.get('name')} id={s.get('id')}")
            opts = s.find_all("option")
            for opt in opts:
                val = opt.get("value")
                text = opt.text.strip()
                if val:
                    print(f"   Option: val='{val}' text='{text}'")

                    # check for keywords
                    if (
                        "lampung" in val.lower()
                        or "banten" in val.lower()
                        or "serang" in val.lower()
                    ):
                        print(f"   >>> FOUND KEYWORD MATCH: {val}")
    except Exception as e:
        print(f"Dashboard scrape failed: {e}")


if __name__ == "__main__":
    check_satkers()

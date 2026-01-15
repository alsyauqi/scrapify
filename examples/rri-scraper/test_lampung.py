"""Quick test to find correct Lampung ID"""

import requests
from bs4 import BeautifulSoup
import time

BASE_URL = "https://dap.rri.go.id"
HEADERS = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}

# Test these variations
LAMPUNG_VARIATIONS = [
    "bandarlampung",
    "bandar_lampung",
    "lampung",
    "rri_lampung",
    "rri_bandar_lampung",
]


def login():
    session = requests.Session()
    session.headers.update(HEADERS)
    r = session.get(BASE_URL)
    soup = BeautifulSoup(r.text, "html.parser")
    token = soup.find("meta", {"name": "csrf-token"})["content"]
    session.post(
        BASE_URL,
        data={
            "_token": token,
            "email": "admin@rri.go.id",
            "password": "!@#$ADMIN4daprri!@#$",
        },
    )
    return session


session = login()

for lamp_id in LAMPUNG_VARIATIONS:
    params = {
        "date_range": "05/01/2026 - 12/01/2026",
        "time_span": "auto",
        "satker": lamp_id,
    }
    time.sleep(0.3)
    r = session.get(f"{BASE_URL}/api/weblytic/get_page_view_total", params=params)
    data = r.json()
    pv = data.get("total", 0) if isinstance(data, dict) else 0
    print(f"{lamp_id:25} -> Pageviews: {pv:,}")

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "X-Requested-With": "XMLHttpRequest",
}

session = requests.Session()
session.headers.update(HEADERS)

try:
    # Login
    r = session.get("https://dap.rri.go.id/")
    soup = BeautifulSoup(r.text, "html.parser")
    token = soup.find("meta", {"name": "csrf-token"})["content"]
    session.post(
        "https://dap.rri.go.id/",
        data={
            "_token": token,
            "email": "admin@rri.go.id",
            "password": "!@#$ADMIN4daprri!@#$",
        },
    )

    # Get Dashboard
    r = session.get("https://dap.rri.go.id/dashboard")
    soup = BeautifulSoup(r.text, "html.parser")

    print("DASHBOARD OPTIONS:")
    for opt in soup.find_all("option"):
        val = opt.get("value")
        if val:
            print(f"'{val}' : '{opt.text.strip()}'")
except Exception as e:
    print(e)

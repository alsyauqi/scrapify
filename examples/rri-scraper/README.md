# RRI Pusdatin Authenticated Scraper

Scraper for https://pusdatin.rri.go.id that handles user authentication.

## 🔐 What This Does

This scraper:
- ✅ Logs in using your username and password
- ✅ Maintains session cookies
- ✅ Scrapes authenticated/protected content
- ✅ Mimics real browser behavior
- ✅ Saves content to HTML file

## 📁 Files

### Go Version (Requires Go)
- **`auth_main.go`** - Scrapify-based authenticated scraper

### Python Version (Ready to Run Now!)
- **`auth_scraper.py`** - Python authenticated scraper (no Go required)

## 🚀 Quick Start (Python - Recommended)

### 1. Install Python Dependencies
```bash
pip install requests
```

### 2. Configure Your Credentials

Edit `auth_scraper.py` and update these lines:
```python
USERNAME = "your_actual_username"  # Your RRI username
PASSWORD = "your_actual_password"  # Your RRI password
```

### 3. Run the Scraper
```bash
cd a:\Web2\scrapify\examples\rri-scraper
python auth_scraper.py
```

## 🔧 Go Version (If You Have Go Installed)

### 1. Update Credentials

Edit `auth_main.go`:
```go
const (
    USERNAME = "your_actual_username"
    PASSWORD = "your_actual_password"
    ...
)
```

### 2. Run
```bash
go run auth_main.go
```

## 📊 What Gets Scraped

After successful login, the scraper:
1. Accesses the authenticated homepage
2. Downloads all protected content
3. Saves to `rri_authenticated_content.html`
4. Shows a preview in the console

## 🔍 Troubleshooting

### Login Fails?

1. **Check credentials** - Make sure username/password are correct
2. **Inspect the form** - The login form might use different field names:
   - Open https://pusdatin.rri.go.id/login in browser
   - Right-click → Inspect → Network tab
   - Try logging in manually
   - Look at the POST request to see actual field names

3. **CSRF Token Required?** - Some sites need CSRF tokens:
   - Check if there's a hidden field in the login form
   - You may need to extract it from the login page first

### Common Issues

| Issue | Solution |
|-------|----------|
| "Invalid credentials" | Verify username/password |
| "No cookies received" | Site might use different auth method |
| "Still on login page" | Form field names might be different |
| Connection timeout | Check internet connection |

## 🔐 Security Notes

⚠️ **Never commit your credentials to Git!**

Create a separate config file:

**`credentials.txt`** (add to .gitignore):
```
username=your_username
password=your_password
```

Then modify the script to read from this file.

## 📝 Example Output

```
============================================================
🔐 RRI Pusdatin Authenticated Scraper (Python)
============================================================
🔐 Logging in...
📄 Fetching login page: https://pusdatin.rri.go.id/login
   Status: 200
📤 Submitting login credentials...
   Status: 200
   Final URL: https://pusdatin.rri.go.id/
✅ Session established with 2 cookies

✅ Login successful!

📊 Fetching: https://pusdatin.rri.go.id/
   Status: 200
   Content-Type: text/html; charset=UTF-8
   Content-Length: 45231 bytes
💾 Saved to: rri_authenticated_content.html

============================================================
📝 Content Preview (first 1000 characters):
============================================================
<!DOCTYPE html>
<html>
...
```

## 🎯 Next Steps

After getting authenticated content, you can:

1. **Parse specific data** - Use BeautifulSoup (Python) or goquery (Go)
2. **Navigate to other pages** - Scrape multiple authenticated pages
3. **Extract structured data** - Parse tables, statistics, etc.
4. **Schedule scraping** - Run periodically with cron/Task Scheduler
5. **Export to database** - Store scraped data

## 💡 Advanced Usage

### Scrape Multiple Pages

```python
# After successful login
pages = [
    "https://pusdatin.rri.go.id/dashboard",
    "https://pusdatin.rri.go.id/statistics",
    "https://pusdatin.rri.go.id/reports",
]

for page_url in pages:
    content = scrape_authenticated_page(session, page_url)
    # Process content...
```

### Extract Specific Data

```python
from bs4 import BeautifulSoup

soup = BeautifulSoup(content, 'html.parser')
# Extract tables, divs, etc.
tables = soup.find_all('table')
```

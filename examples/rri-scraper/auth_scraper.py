"""
RRI Pusdatin Authenticated Scraper (Python Version)

This script logs in to https://pusdatin.rri.go.id using your credentials
and scrapes authenticated content.
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import json
import sys

# Configuration
USERNAME = "your_username_here"
PASSWORD = "your_password_here"

LOGIN_URL = "https://pusdatin.rri.go.id/login"
HOME_URL = "https://pusdatin.rri.go.id/"

# Browser-like headers to mimic real traffic
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}


def create_session():
    """Create a session with retry strategy"""
    session = requests.Session()
    
    # Add retry strategy
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    # Set default headers
    session.headers.update(HEADERS)
    
    return session


def login(session, username, password):
    """Login to RRI Pusdatin"""
    print("🔐 Logging in...")
    
    # First, get the login page to retrieve any CSRF tokens or cookies
    try:
        print(f"📄 Fetching login page: {LOGIN_URL}")
        response = session.get(LOGIN_URL)
        print(f"   Status: {response.status_code}")
        
        # Prepare login data
        # Note: Adjust these field names based on the actual form fields
        # You may need to inspect the login form to get the correct field names
        login_data = {
            'username': username,
            'password': password,
            # Add other fields if needed (e.g., CSRF token, remember_me, etc.)
        }
        
        print(f"📤 Submitting login credentials...")
        
        # Submit login form
        response = session.post(
            LOGIN_URL,
            data=login_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            allow_redirects=True
        )
        
        print(f"   Status: {response.status_code}")
        print(f"   Final URL: {response.url}")
        
        # Check if login was successful
        # Adjust this check based on your site's behavior
        if 'login' in response.url.lower() and response.status_code == 200:
            # Still on login page - likely failed
            if 'error' in response.text.lower() or 'invalid' in response.text.lower():
                print("❌ Login failed: Invalid credentials or form fields")
                return False
        
        # Check for session cookie
        if session.cookies:
            print(f"✅ Session established with {len(session.cookies)} cookies")
            return True
        else:
            print("⚠️  Warning: No cookies received after login")
            
        return True
        
    except Exception as e:
        print(f"❌ Login error: {e}")
        return False


def scrape_authenticated_page(session, url):
    """Scrape an authenticated page"""
    try:
        print(f"\n📊 Fetching: {url}")
        response = session.get(url)
        print(f"   Status: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('Content-Type', 'unknown')}")
        print(f"   Content-Length: {len(response.content)} bytes")
        
        return response.text
        
    except Exception as e:
        print(f"❌ Scraping error: {e}")
        return None


def save_to_file(filename, content):
    """Save content to file"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"💾 Saved to: {filename}")
        return True
    except Exception as e:
        print(f"❌ Save error: {e}")
        return False


def main():
    print("=" * 60)
    print("🔐 RRI Pusdatin Authenticated Scraper (Python)")
    print("=" * 60)
    
    # Check credentials
    if USERNAME == "your_username_here" or PASSWORD == "your_password_here":
        print("\n❌ ERROR: Please update USERNAME and PASSWORD in the script!")
        print("\nEdit this file and set:")
        print(f'   USERNAME = "your_actual_username"')
        print(f'   PASSWORD = "your_actual_password"')
        sys.exit(1)
    
    # Create session
    session = create_session()
    
    # Login
    if not login(session, USERNAME, PASSWORD):
        print("\n❌ Authentication failed!")
        print("\nTroubleshooting:")
        print("1. Check your username and password")
        print("2. Inspect the login form to verify field names")
        print("3. Check if CSRF tokens are required")
        sys.exit(1)
    
    print("\n✅ Login successful!")
    
    # Scrape authenticated content
    content = scrape_authenticated_page(session, HOME_URL)
    
    if content:
        # Save to file
        save_to_file('rri_authenticated_content.html', content)
        
        # Display preview
        print("\n" + "=" * 60)
        print("📝 Content Preview (first 1000 characters):")
        print("=" * 60)
        preview = content[:1000]
        print(preview)
        if len(content) > 1000:
            print("\n... (truncated)")
        
        print(f"\n✅ Successfully scraped {len(content)} characters")
    else:
        print("\n❌ Failed to scrape content")
        sys.exit(1)


if __name__ == "__main__":
    main()

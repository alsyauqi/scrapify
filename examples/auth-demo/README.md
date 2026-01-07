# Authentication Scraping Demo with Scrapify

This demo demonstrates how Scrapify can scrape websites with various authentication methods.

## Scrapify Authentication Capabilities ✅

**YES, Scrapify IS CAPABLE** of scraping authenticated websites! Here's what it supports:

### Supported Authentication Methods:

1. **Basic Authentication** ✓
   - HTTP Basic Auth with username/password
   - Example: `req.SetBasicAuth("user", "pass")`

2. **Bearer Token Authentication** ✓
   - JWT tokens, OAuth tokens
   - Example: Custom header `Authorization: Bearer token`

3. **Cookie-based Sessions** ✓
   - Session persistence across requests
   - Uses Go's `cookiejar` to maintain state

4. **Form-based Login** ✓
   - POST credentials to login endpoints
   - Maintains session via cookies

5. **API Key Authentication** ✓
   - Custom headers (X-API-Key, etc.)
   - Query parameters

## How It Works

Scrapify provides:
- **Custom TLS fingerprinting** - Mimics real browsers (Chrome, Firefox, Edge)
- **Realistic headers** - Includes all browser-like headers
- **Cookie support** - Works with Go's standard `cookiejar`
- **Custom header injection** - Add any authentication headers via `scrapify.M{}`

## Running the Demo

```bash
# Install dependencies
cd examples/auth-demo
go mod tidy

# Run all examples
go run main.go
```

## Example Output

Each example demonstrates a different authentication method:
- Basic Auth with credentials
- Bearer token in headers
- Session cookies
- Form POST login
- API key headers

## Key Takeaways

✅ **Scrapify is authentication-ready!** It doesn't have built-in auth helpers, but it fully supports all standard authentication patterns through:
- Standard Go HTTP client features
- Custom header injection via `scrapify.SetHeaders()`
- Cookie jar support
- TLS fingerprinting to bypass anti-bot measures

The library focuses on **browser emulation** to avoid detection, while auth is handled through standard Go HTTP patterns.

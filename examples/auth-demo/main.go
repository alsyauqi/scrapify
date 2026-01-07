package main

import (
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"strings"

	"github.com/iarsham/scrapify"
)

// Example 1: Basic Authentication
func exampleBasicAuth() {
	fmt.Println("\n=== Example 1: Basic Authentication ===")
	
	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
	}

	req, err := http.NewRequest(http.MethodGet, "https://httpbin.org/basic-auth/user/pass", nil)
	if err != nil {
		log.Fatal(err)
	}

	// Set basic auth credentials
	req.SetBasicAuth("user", "pass")
	
	scrapify.SetHeaders(req, nil)

	resp, err := client.Do(req)
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	fmt.Printf("Status: %d\n", resp.StatusCode)
	fmt.Printf("Response: %s\n", string(body))
}

// Example 2: Bearer Token Authentication
func exampleBearerToken() {
	fmt.Println("\n=== Example 2: Bearer Token Authentication ===")
	
	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
	}

	req, err := http.NewRequest(http.MethodGet, "https://httpbin.org/bearer", nil)
	if err != nil {
		log.Fatal(err)
	}

	// Custom headers with Bearer token
	customHeaders := scrapify.M{
		"Authorization": "Bearer your-secret-token-here",
	}
	
	scrapify.SetHeaders(req, customHeaders)

	resp, err := client.Do(req)
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	fmt.Printf("Status: %d\n", resp.StatusCode)
	fmt.Printf("Response: %s\n", string(body))
}

// Example 3: Cookie-based Authentication (Session)
func exampleCookieAuth() {
	fmt.Println("\n=== Example 3: Cookie-based Session Authentication ===")
	
	// Create a cookie jar to persist cookies across requests
	jar, err := cookiejar.New(nil)
	if err != nil {
		log.Fatal(err)
	}

	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
		Jar:       jar,
	}

	// Step 1: Login and get session cookie
	loginURL := "https://httpbin.org/cookies/set?session_id=abc123"
	req, err := http.NewRequest(http.MethodGet, loginURL, nil)
	if err != nil {
		log.Fatal(err)
	}
	scrapify.SetHeaders(req, nil)

	resp, err := client.Do(req)
	if err != nil {
		log.Fatal(err)
	}
	resp.Body.Close()

	fmt.Printf("Login Status: %d\n", resp.StatusCode)

	// Step 2: Use the session cookie to access protected resource
	protectedURL := "https://httpbin.org/cookies"
	req2, err := http.NewRequest(http.MethodGet, protectedURL, nil)
	if err != nil {
		log.Fatal(err)
	}
	scrapify.SetHeaders(req2, nil)

	resp2, err := client.Do(req2)
	if err != nil {
		log.Fatal(err)
	}
	defer resp2.Body.Close()

	body, _ := io.ReadAll(resp2.Body)
	fmt.Printf("Protected Resource Status: %d\n", resp2.StatusCode)
	fmt.Printf("Cookies: %s\n", string(body))
}

// Example 4: Form-based Login
func exampleFormLogin() {
	fmt.Println("\n=== Example 4: Form-based Login ===")
	
	jar, err := cookiejar.New(nil)
	if err != nil {
		log.Fatal(err)
	}

	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
		Jar:       jar,
	}

	// Prepare form data
	formData := url.Values{}
	formData.Set("username", "testuser")
	formData.Set("password", "testpass")

	// POST login request
	req, err := http.NewRequest(
		http.MethodPost,
		"https://httpbin.org/post",
		strings.NewReader(formData.Encode()),
	)
	if err != nil {
		log.Fatal(err)
	}

	// Custom headers for form submission
	customHeaders := scrapify.M{
		"Content-Type": "application/x-www-form-urlencoded",
	}
	scrapify.SetHeaders(req, customHeaders)

	resp, err := client.Do(req)
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	fmt.Printf("Login Status: %d\n", resp.StatusCode)
	fmt.Printf("Response (truncated): %s...\n", string(body)[:200])
}

// Example 5: API Key Authentication
func exampleAPIKey() {
	fmt.Println("\n=== Example 5: API Key Authentication ===")
	
	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
	}

	req, err := http.NewRequest(http.MethodGet, "https://httpbin.org/headers", nil)
	if err != nil {
		log.Fatal(err)
	}

	// Custom headers with API key
	customHeaders := scrapify.M{
		"X-API-Key": "your-api-key-here",
		"X-Custom-Header": "custom-value",
	}
	
	scrapify.SetHeaders(req, customHeaders)

	resp, err := client.Do(req)
	if err != nil {
		log.Fatal(err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	fmt.Printf("Status: %d\n", resp.StatusCode)
	fmt.Printf("Response: %s\n", string(body))
}

func main() {
	fmt.Println("Scrapify Authentication Examples")
	fmt.Println("=================================")
	
	// Run all examples
	exampleBasicAuth()
	exampleBearerToken()
	exampleCookieAuth()
	exampleFormLogin()
	exampleAPIKey()

	fmt.Println("\n=== Summary ===")
	fmt.Println("✓ Scrapify supports ALL common authentication methods")
	fmt.Println("✓ Basic Auth: Use req.SetBasicAuth()")
	fmt.Println("✓ Bearer Token: Add 'Authorization' header")
	fmt.Println("✓ Cookies/Sessions: Use cookiejar with the client")
	fmt.Println("✓ Form Login: POST with form data")
	fmt.Println("✓ API Keys: Add custom headers via scrapify.M{}")
}

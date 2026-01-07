package main

import (
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"os"
	"strings"

	"github.com/iarsham/scrapify"
)

// Configuration - Update these with your credentials
const (
	USERNAME = "your_username_here"
	PASSWORD = "your_password_here"
	
	LOGIN_URL = "https://pusdatin.rri.go.id/login"
	HOME_URL  = "https://pusdatin.rri.go.id/"
)

func main() {
	fmt.Println("🔐 RRI Pusdatin Authenticated Scraper")
	fmt.Println(strings.Repeat("=", 60))

	// Create cookie jar to maintain session
	jar, err := cookiejar.New(nil)
	if err != nil {
		log.Fatalf("❌ Failed to create cookie jar: %v", err)
	}

	// Create HTTP client with Scrapify transport and cookie jar
	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
		Jar:       jar,
	}

	// Step 1: Login
	fmt.Println("\n📝 Logging in...")
	if err := login(client); err != nil {
		log.Fatalf("❌ Login failed: %v", err)
	}
	fmt.Println("✅ Login successful!")

	// Step 2: Scrape authenticated content
	fmt.Println("\n📊 Fetching authenticated content...")
	content, err := scrapeAuthenticatedPage(client, HOME_URL)
	if err != nil {
		log.Fatalf("❌ Failed to scrape: %v", err)
	}

	// Step 3: Save and display results
	fmt.Printf("\n✅ Scraped %d bytes of content\n", len(content))
	
	filename := "rri_authenticated_content.html"
	if err := saveToFile(filename, []byte(content)); err != nil {
		log.Printf("⚠️  Warning: Failed to save file: %v", err)
	} else {
		fmt.Printf("💾 Saved to: %s\n", filename)
	}

	// Display preview
	fmt.Println("\n" + strings.Repeat("=", 60))
	fmt.Println("📝 Content Preview (first 1000 characters):")
	fmt.Println(strings.Repeat("=", 60))
	if len(content) > 1000 {
		fmt.Println(content[:1000] + "\n... (truncated)")
	} else {
		fmt.Println(content)
	}
}

func login(client *http.Client) error {
	// Check credentials
	if USERNAME == "your_username_here" || PASSWORD == "your_password_here" {
		return fmt.Errorf("please update USERNAME and PASSWORD in the code")
	}

	// Prepare login form data
	formData := url.Values{}
	formData.Set("username", USERNAME)
	formData.Set("password", PASSWORD)
	// Add other form fields if needed (inspect the actual login form)
	// formData.Set("csrf_token", "...") // if CSRF token is required

	// Create POST request
	req, err := http.NewRequest(
		http.MethodPost,
		LOGIN_URL,
		strings.NewReader(formData.Encode()),
	)
	if err != nil {
		return fmt.Errorf("failed to create login request: %w", err)
	}

	// Set headers for form submission
	customHeaders := scrapify.M{
		"Content-Type": "application/x-www-form-urlencoded",
	}
	scrapify.SetHeaders(req, customHeaders)

	// Execute login
	resp, err := client.Do(req)
	if err != nil {
		return fmt.Errorf("login request failed: %w", err)
	}
	defer resp.Body.Close()

	// Check if login was successful
	// This depends on how the site responds - adjust as needed
	if resp.StatusCode != http.StatusOK && resp.StatusCode != http.StatusFound {
		body, _ := io.ReadAll(resp.Body)
		return fmt.Errorf("login failed with status %d: %s", resp.StatusCode, string(body))
	}

	return nil
}

func scrapeAuthenticatedPage(client *http.Client, pageURL string) (string, error) {
	req, err := http.NewRequest(http.MethodGet, pageURL, nil)
	if err != nil {
		return "", fmt.Errorf("failed to create request: %w", err)
	}

	scrapify.SetHeaders(req, nil)

	resp, err := client.Do(req)
	if err != nil {
		return "", fmt.Errorf("request failed: %w", err)
	}
	defer resp.Body.Close()

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return "", fmt.Errorf("failed to read response: %w", err)
	}

	return string(body), nil
}

func saveToFile(filename string, content []byte) error {
	file, err := os.Create(filename)
	if err != nil {
		return err
	}
	defer file.Close()
	
	_, err = file.Write(content)
	return err
}

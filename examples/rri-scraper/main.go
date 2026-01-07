package main

import (
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"strings"

	"github.com/iarsham/scrapify"
)

func main() {
	targetURL := "https://pusdatin.rri.go.id"
	
	fmt.Printf("🚀 Scraping: %s\n", targetURL)
	fmt.Println(strings.Repeat("=", 60))

	// Create HTTP client with Scrapify transport
	client := &http.Client{
		Transport: scrapify.NewTransport(scrapify.Chrome),
	}

	// Create GET request
	req, err := http.NewRequest(http.MethodGet, targetURL, nil)
	if err != nil {
		log.Fatalf("❌ Failed to create request: %v", err)
	}

	// Set headers to mimic a real browser
	scrapify.SetHeaders(req, nil)

	// Execute request
	fmt.Println("📡 Sending request...")
	resp, err := client.Do(req)
	if err != nil {
		log.Fatalf("❌ Failed to fetch page: %v", err)
	}
	defer resp.Body.Close()

	// Read response
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		log.Fatalf("❌ Failed to read response: %v", err)
	}

	// Display results
	fmt.Printf("\n✅ Status Code: %d %s\n", resp.StatusCode, resp.Status)
	fmt.Printf("📦 Content Length: %d bytes\n", len(body))
	fmt.Printf("📄 Content Type: %s\n", resp.Header.Get("Content-Type"))
	
	fmt.Println("\n" + strings.Repeat("=", 60))
	fmt.Println("📋 Response Headers:")
	fmt.Println(strings.Repeat("=", 60))
	for key, values := range resp.Header {
		fmt.Printf("%s: %s\n", key, strings.Join(values, ", "))
	}

	fmt.Println("\n" + strings.Repeat("=", 60))
	fmt.Println("📝 Page Content (first 2000 characters):")
	fmt.Println(strings.Repeat("=", 60))
	
	contentPreview := string(body)
	if len(contentPreview) > 2000 {
		contentPreview = contentPreview[:2000] + "\n... (truncated)"
	}
	fmt.Println(contentPreview)

	// Save full content to file
	filename := "rri_scraped_content.html"
	fmt.Printf("\n💾 Saving full content to: %s\n", filename)
	
	err = saveToFile(filename, body)
	if err != nil {
		log.Printf("⚠️  Warning: Failed to save file: %v", err)
	} else {
		fmt.Printf("✅ Saved %d bytes to %s\n", len(body), filename)
	}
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

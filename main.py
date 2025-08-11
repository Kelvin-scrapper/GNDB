import undetected_chromedriver as uc
import time
import os
from datetime import datetime
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class BundesnetzagenturDownloader:
    def __init__(self, download_dir="./downloads"):
        self.download_dir = os.path.abspath(download_dir)
        os.makedirs(self.download_dir, exist_ok=True)
        
        # Data sources from runbook (CSV IDs will be extracted dynamically)
        self.data_sources = [
            {
                "id": 1,
                "name": "Gas Imports",
                "page_url": "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung_/_svg/Gasimporte/Gasimporte.html",
                "frequency": "daily"
            },
            {
                "id": 2, 
                "name": "Gas Exports",
                "page_url": "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung_/_svg/Gasexporte/Gasexporte.html",
                "frequency": "daily"
            },
            {
                "id": 3,
                "name": "Gas Production",
                "page_url": "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/Versorgungssicherheit/aktuelle_gasversorgung_/_svg/Gasfoerderung/Gasfoerderung.html?nn=1059464",
                "frequency": "daily"
            },
            {
                "id": 4,
                "name": "Gas Consumption RLM Weekly",
                "page_url": "https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchRLM_woechentlich/Gasverbrauch_RLM_W_2023_2.html?nn=375550",
                "frequency": "weekly"
            },
            {
                "id": 5,
                "name": "Gas Consumption SLP Weekly",
                "page_url": "https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/GasverbrauchSLP_woechentlich/Gasverbrauch_SLP_W_2023.html?nn=375550",
                "frequency": "weekly"
            }
        ]
    
    def create_driver(self):
        """Create undetected Chrome driver with proper settings"""
        options = uc.ChromeOptions()
        
        # Download preferences
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        options.add_experimental_option("prefs", prefs)
        
        # Additional stealth options
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Create driver
        driver = uc.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    
    def get_filename(self, source):
        """Generate proper filename for CSV based on source"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        # Create descriptive filename based on source
        if source['id'] == 1:  # Gas Imports
            filename = f"GNGD_GasImports_Daily_{date_str}_{timestamp}.csv"
        elif source['id'] == 2:  # Gas Exports  
            filename = f"GNGD_GasExports_Daily_{date_str}_{timestamp}.csv"
        elif source['id'] == 3:  # Gas Production
            filename = f"GNGD_GasProduction_Daily_{date_str}_{timestamp}.csv"
        elif source['id'] == 4:  # Gas Consumption RLM Weekly
            filename = f"GNGD_GasConsumptionRLM_Weekly_{date_str}_{timestamp}.csv"
        elif source['id'] == 5:  # Gas Consumption SLP Weekly
            filename = f"GNGD_GasConsumptionSLP_Weekly_{date_str}_{timestamp}.csv"
        else:
            # Fallback naming
            clean_name = source['name'].lower().replace(' ', '_').replace('-', '_')
            freq = source.get('frequency', 'unknown')
            filename = f"GNGD_{clean_name}_{freq}_{date_str}_{timestamp}.csv"
        
        return filename

    def download_csv_direct(self, source):
        """Download CSV directly by first extracting the CSV ID from the page"""
        try:
            print(f"Extracting CSV download link for {source['name']}...")
            
            # First get the page to extract the actual CSV ID
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9,de;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            page_response = requests.get(source['page_url'], headers=headers, timeout=30)
            page_response.raise_for_status()
            
            # Extract CSV download link from page content
            import re
            csv_pattern = r'href="([^"]*csv_export\.html\?view=renderCSV&(?:amp;)?id=(\d+))"'
            matches = re.findall(csv_pattern, page_response.text)
            
            if not matches:
                print(f"No CSV download link found for {source['name']}")
                return None
            
            # Get the first CSV link found
            csv_relative_url, csv_id = matches[0]
            # Clean up the URL (remove &amp; entities)
            csv_relative_url = csv_relative_url.replace('&amp;', '&')
            
            # Construct full CSV URL
            if csv_relative_url.startswith('_tools/'):
                csv_url = f"https://www.bundesnetzagentur.de/{csv_relative_url}"
            else:
                csv_url = f"https://www.bundesnetzagentur.de/_tools/SVG/js2/_functions/csv_export.html?view=renderCSV&id={csv_id}"
            
            print(f"Found CSV ID: {csv_id}")
            print(f"CSV URL: {csv_url}")
            
            # Now download the CSV
            csv_headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/csv,application/csv,*/*',
                'Accept-Language': 'en-US,en;q=0.9,de;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Referer': source['page_url']
            }
            
            csv_response = requests.get(csv_url, headers=csv_headers, timeout=30)
            csv_response.raise_for_status()
            
            # Generate proper filename
            filename = self.get_filename(source)
            filepath = os.path.join(self.download_dir, filename)
            
            # Save CSV file with proper encoding
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(csv_response.text)
            
            print(f"SUCCESS: Successfully downloaded: {filename}")
            print(f"  File size: {len(csv_response.text)} characters")
            print(f"  Dynamic CSV ID used: {csv_id}")
            return filepath
            
        except Exception as e:
            print(f"ERROR: Error downloading {source['name']}: {str(e)}")
            return None
    
    def download_csv_with_browser(self, source):
        """Download CSV using browser automation by finding and clicking the download link"""
        driver = None
        try:
            print(f"Opening browser for {source['name']}...")
            driver = self.create_driver()
            
            # Navigate to the page
            print(f"Navigating to: {source['page_url']}")
            driver.get(source['page_url'])
            
            # Wait for page to load
            time.sleep(3)
            
            # Look for CSV download link dynamically (without hardcoded ID)
            csv_link_selectors = [
                "a[href*='csv_export.html'][href*='view=renderCSV']",
                "a[href*='CSV-Datei']",
                "a:contains('CSV')",
                ".downloadLink a",
                "a[href*='csv_export']"
            ]
            
            csv_link = None
            for selector in csv_link_selectors:
                try:
                    csv_link = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    print(f"Found CSV download link using selector: {selector}")
                    break
                except:
                    continue
            
            if not csv_link:
                # Try by text content
                try:
                    csv_link = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, "CSV"))
                    )
                    print("Found CSV download link by text content")
                except:
                    print(f"Could not find CSV download link for {source['name']}")
                    return False
            
            # Get the href to see what ID is being used
            csv_href = csv_link.get_attribute('href')
            print(f"CSV download URL: {csv_href}")
            
            # Extract ID from the URL for logging
            import re
            id_match = re.search(r'id=(\d+)', csv_href)
            if id_match:
                current_id = id_match.group(1)
                print(f"Current CSV ID: {current_id}")
            
            # Click the download link
            csv_link.click()
            print(f"Clicked CSV download link for {source['name']}")
            
            # Wait for download to complete
            time.sleep(5)
            
            # Check if file was downloaded (keep original names)
            downloaded_files = [f for f in os.listdir(self.download_dir) 
                              if f.endswith('.csv')]
            
            if downloaded_files:
                # Find the most recent download
                latest_download = max([os.path.join(self.download_dir, f) for f in downloaded_files], 
                                    key=os.path.getctime)
                original_filename = os.path.basename(latest_download)
                print(f"SUCCESS: Downloaded with original name: {original_filename}")
            
            return True
            
        except Exception as e:
            print(f"Error with browser automation for {source['name']}: {str(e)}")
            return False
        finally:
            if driver:
                driver.quit()
                print(f"Browser closed for {source['name']}")
                time.sleep(2)  # Extra delay after browser close
    
    def download_all_sources(self):
        """Download CSV files from all configured sources"""
        print("Starting CSV download process...")
        print(f"Download directory: {self.download_dir}")
        print("=" * 50)
        
        results = []
        
        for source in self.data_sources:
            print(f"\nProcessing: {source['name']} ({source['frequency']})")
            print("-" * 30)
            
            # Try direct download first (uses custom naming)
            filepath = self.download_csv_direct(source)
            
            if filepath:
                results.append({
                    'source': source['name'],
                    'frequency': source['frequency'],
                    'status': 'success',
                    'method': 'direct',
                    'filepath': filepath,
                    'filename': os.path.basename(filepath)
                })
            else:
                # Fallback to browser automation (keeps original names)
                print(f"Direct download failed, trying browser automation...")
                success = self.download_csv_with_browser(source)
                
                # Find the most recent CSV file (browser download keeps original name)
                if success:
                    csv_files = [f for f in os.listdir(self.download_dir) if f.endswith('.csv')]
                    if csv_files:
                        latest_csv = max([os.path.join(self.download_dir, f) for f in csv_files], 
                                       key=os.path.getctime)
                        actual_filepath = latest_csv
                    else:
                        actual_filepath = None
                else:
                    actual_filepath = None
                
                results.append({
                    'source': source['name'],
                    'frequency': source['frequency'],
                    'status': 'success' if success else 'failed',
                    'method': 'browser' if success else 'failed',
                    'filepath': actual_filepath,
                    'filename': os.path.basename(actual_filepath) if actual_filepath else None
                })
            
            # Small delay between downloads
            time.sleep(3)
        
        return results
    
    def print_results(self, results):
        """Print download results summary"""
        print("\n" + "=" * 50)
        print("DOWNLOAD RESULTS SUMMARY")
        print("=" * 50)
        
        daily_count = 0
        weekly_count = 0
        
        for result in results:
            status_icon = "SUCCESS" if result['status'] == 'success' else "FAILED"
            freq_tag = f"[{result['frequency'].upper()}]"
            print(f"{status_icon} {result['source']} {freq_tag}: {result['status']} ({result['method']})")
            if result['filename']:
                print(f"   File: {result['filename']}")
            if result['filepath']:
                file_size = os.path.getsize(result['filepath']) if os.path.exists(result['filepath']) else 0
                print(f"   Path: {result['filepath']}")
                print(f"   Size: {file_size:,} bytes")
            
            # Count by frequency
            if result['status'] == 'success':
                if result['frequency'] == 'daily':
                    daily_count += 1
                elif result['frequency'] == 'weekly':
                    weekly_count += 1
        
        success_count = sum(1 for r in results if r['status'] == 'success')
        print(f"\nTotal: {success_count}/{len(results)} downloads successful")
        print(f"Daily data sources: {daily_count}")
        print(f"Weekly data sources: {weekly_count}")
        
        # List all CSV files in download directory
        csv_files = [f for f in os.listdir(self.download_dir) if f.endswith('.csv')]
        if csv_files:
            print(f"\nAll CSV files in {self.download_dir}:")
            for csv_file in sorted(csv_files):
                filepath = os.path.join(self.download_dir, csv_file)
                file_size = os.path.getsize(filepath)
                mod_time = datetime.fromtimestamp(os.path.getmtime(filepath)).strftime("%Y-%m-%d %H:%M:%S")
                freq_indicator = "DAILY" if "Daily" in csv_file else "WEEKLY" if "Weekly" in csv_file else "UNKNOWN"
                print(f"  - [{freq_indicator}] {csv_file} ({file_size:,} bytes, modified: {mod_time})")

def main():
    """Main execution function"""
    # Initialize downloader
    downloader = BundesnetzagenturDownloader()
    
    # Download all CSV files
    results = downloader.download_all_sources()
    
    # Print results
    downloader.print_results(results)

if __name__ == "__main__":
    # Required packages (install with pip):
    # pip install undetected-chromedriver selenium requests
    
    main()
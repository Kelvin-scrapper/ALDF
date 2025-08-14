#!/usr/bin/env python3
"""
ALDF (Australian Labour Data Feed) Automation Script
Automates the collection of ABS Labour Force "Not in Labour Force" data
Based on ALDF_Runbook.xlsx requirements
"""

import requests
import pandas as pd
import time
from datetime import datetime, timedelta
import schedule
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.options import Options
import logging
import os
import zipfile
from pathlib import Path

class ALDFCollector:
    """Australian Labour Data Feed Collector"""
    
    def __init__(self, download_dir="./aldf_data"):
        self.base_url = "https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia-detailed/latest-release"
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        
        # Target data categories from runbook
        self.target_categories = [
            "Passively looked for work",
            "Did not look for work", 
            "Permanently unable to work",
            "Institutionalised",
            "At boarding school",
            "Actively looked for work, unavailable to start, but available in next four weeks",
            "Actively looked for work but unavailable to start in next four weeks",
            "Permanently not intending to work (aged 65 and over)"
        ]
        
        self.setup_logging()
        self.setup_driver()
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('aldf_collector.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def setup_driver(self):
        """Setup Chrome WebDriver with download preferences"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        # Configure download directory
        prefs = {
            "download.default_directory": str(self.download_dir.absolute()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 30)
        
    def find_next_release_date(self):
        """
        Skip release date checking as requested - always proceed with data collection
        Returns current datetime to indicate data collection should proceed
        """
        self.logger.info("Skipping release date check - proceeding with data collection")
        return datetime.now()
            
    def parse_release_date(self, date_text):
        """Parse release date from text - Not used in current implementation"""
        # This method is kept for potential future use
        pass
        
    def navigate_to_nilf_section(self):
        """Navigate to the 'Not in the labour force' section and scroll to it"""
        try:
            self.driver.get(self.base_url)
            self.logger.info("Navigating to NILF section...")
            
            # Wait for page to load
            self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            
            # Look for the specific "Not in the labour force" section with exact HTML structure
            nilf_selectors = [
                "//h2[@id='not-in-the-labour-force' and contains(@class, 'abs-section-title')]",
                "//h2[contains(@id, 'not-in-the-labour-force')]",
                "//h2[contains(text(), 'Not in the labour force')]"
            ]
            
            nilf_section = None
            for selector in nilf_selectors:
                try:
                    nilf_section = self.wait.until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                    self.logger.info(f"Found 'Not in the labour force' section with selector: {selector}")
                    break
                except TimeoutException:
                    continue
                    
            if not nilf_section:
                raise Exception("Could not find 'Not in the labour force' section")
                
            # Scroll to the section
            self.driver.execute_script("arguments[0].scrollIntoView(true);", nilf_section)
            time.sleep(2)
            
            self.logger.info("Successfully navigated to and scrolled to NILF section")
            return True
            
        except Exception as e:
            self.logger.error(f"Error navigating to NILF section: {e}")
            return False
            
    def find_and_click_nm1_download(self):
        """Find and click the Download button for NM1 (not direct URL - handles daily changes)"""
        try:
            self.logger.info("🔍 Looking for NM1 Download button...")
            
            # Target the Download button near NM1 description (not the direct URL)
            # This handles daily file changes automatically
            nm1_download_selectors = [
                # Look for Download button associated with NM1 description
                "//h4[contains(text(), 'NM1 - Persons not in the labour force')]/../..//span[@class='label' and contains(text(), 'Download')]",
                "//div[contains(@class, 'file-description-link-formatter')]//h4[contains(text(), 'NM1')]/../following-sibling::div//span[@class='label']",
                # Look for any Download button in NM1 context
                "//div[contains(text(), 'NM1')]//following::span[@class='label'][1]",
                # Look for Download button after NILF header (first one should be NM1)
                "//h2[@id='not-in-the-labour-force']//following::span[@class='label' and contains(text(), 'Download')][1]",
                # Fallback: any download link after NILF header
                "//h2[@id='not-in-the-labour-force']//following::a[.//span[@class='label']][1]"
            ]
            
            download_element = None
            for selector in nm1_download_selectors:
                try:
                    download_element = self.wait.until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    self.logger.info(f"✅ Found NM1 Download button with selector: {selector}")
                    break
                except TimeoutException:
                    continue
                    
            if not download_element:
                raise Exception("Could not find NM1 Download button")
                
            # Log what we're about to click (without relying on specific URLs)
            try:
                parent_element = download_element.find_element(By.XPATH, "./ancestor::a[1]")
                href = parent_element.get_attribute('href')
                if href:
                    self.logger.info(f"🎯 Download URL (current): {href}")
            except:
                pass
                
            # Click the download button (let browser handle current daily URL)
            self.driver.execute_script("arguments[0].click();", download_element)
            self.logger.info("✅ Successfully clicked NM1 Download button")
            
            # Wait for download to start
            time.sleep(5)
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Error clicking NM1 download: {e}")
            return False
            
    def find_nm1_file(self):
        """Find and select the NM1 file from download options"""
        try:
            self.logger.info("Looking for NM1 file option...")
            
            # Look for NM1 file specifically
            nm1_selectors = [
                "//a[contains(text(), 'NM1') and contains(text(), 'Persons not in the labour force')]",
                "//a[contains(text(), 'NM1')]",
                "//*[contains(text(), 'NILF') and contains(text(), 'Age') and contains(text(), 'Reason')]",
                "//a[contains(@href, 'NM1')]"
            ]
            
            nm1_element = None
            for selector in nm1_selectors:
                try:
                    nm1_element = self.wait.until(
                        EC.element_to_be_clickable((By.XPATH, selector))
                    )
                    self.logger.info(f"Found NM1 file with selector: {selector}")
                    break
                except TimeoutException:
                    continue
                    
            if nm1_element:
                nm1_element.click()
                self.logger.info("Clicked NM1 file download")
                return True
            else:
                self.logger.warning("Could not find specific NM1 file, attempting general download")
                return False
                
        except Exception as e:
            self.logger.error(f"Error finding NM1 file: {e}")
            return False
            
    def wait_for_download(self, timeout=60):
        """Wait for Excel download to complete - handles daily filename changes"""
        start_time = time.time()
        initial_files = set(self.download_dir.glob("*.xlsx"))
        
        self.logger.info("⏳ Waiting for Excel file download (filename may vary daily)...")
        
        while time.time() - start_time < timeout:
            # Check for new Excel files
            current_files = set(self.download_dir.glob("*.xlsx"))
            new_files = current_files - initial_files
            
            if new_files:
                for file_path in new_files:
                    file_size = file_path.stat().st_size
                    self.logger.info(f"✅ New Excel file downloaded: {file_path.name}")
                    self.logger.info(f"📊 File size: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)")
                    return file_path
                    
            # Also check for recently modified files (in case of overwrites)
            recent_files = [f for f in self.download_dir.glob("*.xlsx") 
                          if f.stat().st_mtime > start_time - 10]
            if recent_files:
                file_path = recent_files[0]
                self.logger.info(f"✅ Recent Excel file found: {file_path.name}")
                return file_path
                
            time.sleep(1)  # Check more frequently
            
        self.logger.warning("⏱️  Download timeout - checking for any Excel files...")
        
        # Final check for any Excel files (may have different names daily)
        all_excel_files = list(self.download_dir.glob("*.xlsx"))
        if all_excel_files:
            latest_file = max(all_excel_files, key=lambda x: x.stat().st_mtime)
            if latest_file.stat().st_mtime > start_time - 30:
                self.logger.info(f"✅ Found recent Excel file: {latest_file.name}")
                return latest_file
            
        self.logger.error("❌ No Excel file download detected")
        return None
        
    def extract_nilf_data(self, file_path):
        """Extract NILF data from downloaded file"""
        try:
            self.logger.info(f"Extracting data from: {file_path}")
            
            # Handle zip files
            if file_path.suffix.lower() == '.zip':
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    extracted_dir = self.download_dir / "extracted"
                    extracted_dir.mkdir(exist_ok=True)
                    zip_ref.extractall(extracted_dir)
                    
                    # Find Excel files in extracted content
                    excel_files = list(extracted_dir.glob("**/*.xlsx")) + list(extracted_dir.glob("**/*.xls"))
                    if excel_files:
                        file_path = excel_files[0]  # Use first Excel file found
                        
            # Read Excel file
            if file_path.suffix.lower() in ['.xlsx', '.xls']:
                # Try different sheet names for NM1 data
                possible_sheets = ['NM1', 'Table NM1', 'NILF by Age and Reason', 'Data']
                
                for sheet_name in possible_sheets:
                    try:
                        df = pd.read_excel(file_path, sheet_name=sheet_name)
                        self.logger.info(f"Successfully read sheet: {sheet_name}")
                        return self.process_nilf_dataframe(df)
                    except:
                        continue
                        
                # If no specific sheet found, try default
                df = pd.read_excel(file_path)
                return self.process_nilf_dataframe(df)
                
        except Exception as e:
            self.logger.error(f"Error extracting data: {e}")
            return None
            
    def process_nilf_dataframe(self, df):
        """Process the NILF dataframe to extract required categories"""
        try:
            self.logger.info("Processing NILF dataframe...")
            
            # This will need customization based on actual file structure
            # The following is a template approach
            
            processed_data = {}
            
            # Look for columns containing our target categories
            for category in self.target_categories:
                # Find columns that match the category (fuzzy matching)
                matching_cols = [col for col in df.columns if 
                               any(keyword in str(col).lower() for keyword in category.lower().split())]
                
                if matching_cols:
                    processed_data[category] = df[matching_cols[0]]
                    self.logger.info(f"Found data for: {category}")
                    
            return processed_data
            
        except Exception as e:
            self.logger.error(f"Error processing dataframe: {e}")
            return None
            
    def save_processed_data(self, data, file_type="historical"):
        """Save processed data according to runbook requirements"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if file_type == "historical":
                filename = f"aldf_historical_{timestamp}.xlsx"
            else:
                filename = f"aldf_last12months_{timestamp}.xlsx"
                
            output_path = self.download_dir / filename
            
            # Create DataFrame from processed data
            output_df = pd.DataFrame(data)
            output_df.to_excel(output_path, index=False)
            
            self.logger.info(f"Saved {file_type} data to: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"Error saving data: {e}")
            return None
            
    def collect_data(self):
        """Main data collection method - DOWNLOAD ONLY"""
        try:
            self.logger.info("Starting ALDF download (NO PROCESSING)...")
            
            # Navigate to NILF section
            if not self.navigate_to_nilf_section():
                return False
                
            # Find and click NM1 download directly
            if not self.find_and_click_nm1_download():
                return False
            
            # Wait a moment and STOP - no processing
            self.logger.info("Download initiated - STOPPING HERE")
            time.sleep(10)
            
            self.logger.info("ALDF download completed - NO PROCESSING DONE")
            return True
            
        except Exception as e:
            self.logger.error(f"Error in download: {e}")
            return False
        finally:
            self.cleanup()
            
    def cleanup(self):
        """Cleanup resources"""
        try:
            if hasattr(self, 'driver'):
                self.driver.quit()
        except:
            pass
            
    def schedule_daily_checks(self):
        """Schedule daily checks starting at 8:00 UTC"""
        # Schedule daily check at 8:00 UTC
        schedule.every().day.at("08:00").do(self.collect_data)
        
        self.logger.info("Scheduled daily checks at 8:00 UTC")
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

def main():
    """Main execution function - DOWNLOAD ONLY"""
    collector = ALDFCollector()
    
    # Skip release date check and run download only
    print("Starting ALDF download only (NO PROCESSING)...")
    success = collector.collect_data()
    
    if success:
        print("SUCCESS: ALDF download completed!")
        print("NO DATA PROCESSING WAS DONE")
        print(f"Raw files in: {collector.download_dir}")
    else:
        print("FAILED: ALDF download failed. Check logs for details.")
    
    # For continuous monitoring, uncomment:
    # collector.schedule_daily_checks()

if __name__ == "__main__":
    main()
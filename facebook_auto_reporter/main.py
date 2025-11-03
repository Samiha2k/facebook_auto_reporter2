import logging
import sys
import os
import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from config import Config
from utils.scraper import ContentScraper
from utils.detector import ViolationDetector
from utils.reporter import ReportingEngine
from utils.analytics import AnalyticsEngine

class FacebookAutoReporter:
    def __init__(self):
        self.config = Config()
        self.setup_logging()
        self.driver = None
        self.wait = None
        self.scraper = ContentScraper()
        self.detector = ViolationDetector()
        self.reporter = ReportingEngine()
        self.analytics = AnalyticsEngine()
        self.reporting_results = []
    
    def setup_logging(self):
        """Logging setup করুন"""
        os.makedirs('./logs', exist_ok=True)
        logging.basicConfig(
            level=getattr(logging, self.config.LOG_LEVEL),
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config.LOG_FILE),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_driver(self):
        """WebDriver setup করুন"""
        chrome_options = Options()
        
        if self.config.HEADLESS_MODE:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        
        try:
            self.driver = webdriver.Chrome(
                executable_path=self.config.CHROME_DRIVER_PATH,
                options=chrome_options
            )
            self.wait = WebDriverWait(self.driver, 10)
            self.logger.info("WebDriver initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"WebDriver initialization failed: {e}")
            return False
    
    def login_to_facebook(self):
        """Facebook-এ login করুন"""
        try:
            self.driver.get("https://www.facebook.com/login")
            time.sleep(3)
            
            # Email input
            email_input = self.wait.until(
                EC.presence_of_element_located((By.ID, "email"))
            )
            email_input.send_keys(self.config.FACEBOOK_USERNAME)
            
            # Password input
            password_input = self.driver.find_element(By.ID, "pass")
            password_input.send_keys(self.config.FACEBOOK_PASSWORD)
            
            # Login button
            login_button = self.driver.find_element(By.ID, "loginbutton")
            login_button.click()
            
            # Wait for login to complete
            self.wait.until(
                EC.url_contains("https://www.facebook.com/")
            )
            
            self.logger.info("Successfully logged into Facebook")
            return True
            
        except Exception as e:
            self.logger.error(f"Facebook login failed: {e}")
            return False
    
    def load_targets(self):
        """Target URLs load করুন"""
        try:
            with open('data/targets.json', 'r') as f:
                targets = json.load(f)
            self.logger.info(f"Loaded {len(targets)} targets")
            return targets
        except Exception as e:
            self.logger.error(f"Failed to load targets: {e}")
            return []
    
    def process_target(self, target_url):
        """Single target process করুন"""
        try:
            self.logger.info(f"Processing target: {target_url}")
            
            # Scrape content
            scraped_data = self.scraper.scrape_profile(self.driver, target_url)
            if not scraped_data:
                self.logger.warning(f"Failed to scrape content for {target_url}")
                return False
            
            # Detect violations
            violation_result = self.detector.analyze_content(scraped_data)
            if not violation_result:
                self.logger.info(f"No violations detected for {target_url}")
                return True
            
            # Generate report
            report_data = {
                'target_url': target_url,
                'scraped_data': scraped_data,
                'violation': violation_result,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Submit report
            report_success = self.reporter.submit_report(self.driver, report_data)
            
            # Store results
            result = {
                'target_url': target_url,
                'violation': violation_result,
                'report_success': report_success,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            self.reporting_results.append(result)
            
            self.logger.info(f"Report processing completed for {target_url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error processing target {target_url}: {e}")
            return False
    
    def run_batch_reporting(self):
        """Batch reporting run করুন"""
        try:
            # Initialize driver
            if not self.setup_driver():
                self.logger.error("Failed to initialize WebDriver")
                return
            
            # Login to Facebook
            if not self.login_to_facebook():
                self.logger.error("Failed to login to Facebook")
                return
            
            # Load targets
            targets = self.load_targets()
            if not targets:
                self.logger.error("No targets to process")
                return
            
            # Process targets
            processed_count = 0
            for target in targets:
                if processed_count >= self.config.MAX_REPORTS_PER_SESSION:
                    self.logger.info("Maximum reports per session reached")
                    break
                
                success = self.process_target(target)
                processed_count += 1
                
                # Delay between reports
                time.sleep(self.config.DELAY_BETWEEN_REPORTS)
            
            # Generate analytics report
            self.analytics.generate_comprehensive_report(self.reporting_results)
            
            self.logger.info(f"Batch reporting completed. Processed {processed_count} targets.")
            
        except Exception as e:
            self.logger.error(f"Batch reporting failed: {e}")
        finally:
            # Cleanup
            if self.driver:
                self.driver.quit()
    
    def run(self):
        """Main execution method"""
        self.run_batch_reporting()

if __name__ == "__main__":
    reporter = FacebookAutoReporter()
    reporter.run()
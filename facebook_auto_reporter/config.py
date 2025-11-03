import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Facebook Credentials
    FACEBOOK_USERNAME = os.getenv('FACEBOOK_USERNAME')
    FACEBOOK_PASSWORD = os.getenv('FACEBOOK_PASSWORD')
    
    # API Keys
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    
    # Chrome Driver Path
    CHROME_DRIVER_PATH = "./drivers/chromedriver.exe"  # Windows
    # CHROME_DRIVER_PATH = "./drivers/chromedriver"   # Linux/Mac
    
    # Application Settings
    HEADLESS_MODE = False
    MAX_REPORTS_PER_SESSION = 20
    DELAY_BETWEEN_REPORTS = 10
    LOG_LEVEL = "INFO"
    LOG_FILE = "./logs/app.log"
    
    # AI Settings
    CONFIDENCE_THRESHOLD = 80.0
    
    # Report Categories
    REPORT_CATEGORIES = [
        "Impersonation",
        "Fake Profile", 
        "Harassment",
        "Hate Speech",
        "Nudity or Sexual Content",
        "Violence",
        "Self-Injury",
        "Spam",
        "Fraud or Scam",
        "Underage"
    ]
import os
from datetime import time
from dotenv import load_dotenv

load_dotenv()

# Database & security settings
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./store_kpi.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me")

# Pipeline runs at 04:00 AM IST for completed business days
PIPELINE_TIME = time(4, 0)
TIMEZONE = "Asia/Kolkata"

# Target attainment percentage thresholds
ON_TRACK_PCT = 98.0
WATCH_PCT = 90.0

# Minimum stores needed in a format for fair comparison
MIN_FORMAT_STORES = 3
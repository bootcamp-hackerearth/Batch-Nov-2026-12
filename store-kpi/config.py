from datetime import time

# Pipeline runs at 04:00 AM IST for completed business days
PIPELINE_TIME = time(4, 0)
TIMEZONE = "Asia/Kolkata"

# Target attainment percentage thresholds
ON_TRACK_PCT = 98.0
WATCH_PCT = 90.0

# Minimum stores needed in a format for fair comparison
MIN_FORMAT_STORES = 3
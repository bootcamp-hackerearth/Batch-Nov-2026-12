
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Pipeline time
    PIPELINE_TIME = os.getenv("PIPELINE_TIME", "04:00")

    # KPI thresholds
    ON_TRACK_PCT = int(os.getenv("ON_TRACK_PCT", "98"))
    WATCH_PCT = int(os.getenv("WATCH_PCT", "90"))

    # Store comparison threshold
    MIN_FORMAT_STORES = int(os.getenv("MIN_FORMAT_STORES", "3"))

    # Business timezone
    TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    # Database configuration
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


configurations = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig
}

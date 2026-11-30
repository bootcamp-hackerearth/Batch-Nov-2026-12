import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Resolve repository root and load .env if present
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Config:
    """
    Central configuration for Store Performance Analytics & KPI Reporting (RET-CP-06).
    Defaults match TDD Section 19; environment variables in .env override when present.
    """

    # --- TDD Section 19 Operational Settings ---
    PIPELINE_TIME: str = os.getenv("PIPELINE_TIME", "04:00")          # F-02 start time, IST
    ON_TRACK_PCT: float = float(os.getenv("ON_TRACK_PCT", "98"))      # R-02 threshold
    WATCH_PCT: float = float(os.getenv("WATCH_PCT", "90"))            # R-02 threshold
    MIN_FORMAT_STORES: int = int(os.getenv("MIN_FORMAT_STORES", "3")) # R-06 minimum peer count
    TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Kolkata")             # Business dates



# Singleton settings instance for clean imports across modules
settings = Config()
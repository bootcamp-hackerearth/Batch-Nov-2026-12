
import logging

from pipeline.load import load_daily_inputs
from pipeline.validate import get_previous_business_date
from pipeline.decorators import timed

logger = logging.getLogger(__name__)


@timed
def run_daily_pipeline():
    """Execute the daily pipeline for the previous business day."""

    business_date = get_previous_business_date()

    logger.info(
        "Starting daily pipeline for %s",
        business_date
    )

    daily_inputs = load_daily_inputs(business_date)

    logger.info(
        "Daily pipeline completed. Records loaded: %d",
        len(daily_inputs)
    )

    return daily_inputs


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    results = run_daily_pipeline()

    for item in results:
        print("\nStore:", item.store_id)
        print("Business Date:", item.business_date)
        print("Net Sales:", item.net_sales)
        print("Completeness:", item.completeness_flags)

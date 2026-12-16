
import logging

from config import Config


logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s %(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


def calculate_kpi_status(
    value: float,
    target_value: float,
    higher_is_better: bool,
) -> str:

    if target_value <= 0:
        raise ValueError("Target value must be greater than zero")

    logger.info(
        "Calculating KPI status: value=%s, target=%s, higher_is_better=%s",
        value,
        target_value,
        higher_is_better
    )

    if higher_is_better:
        attainment = value / target_value

    elif value == 0:
        attainment = float("inf")

    else:
        attainment = target_value / value

    logger.info("Calculated attainment: %.2f", attainment)

    if attainment >= Config.ON_TRACK_PCT / 100:
        status = "on_track"

    elif attainment >= Config.WATCH_PCT / 100:
        status = "watch"

    else:
        status = "off_track"

    logger.info("KPI status determined: %s", status)

    return status


if __name__ == "__main__":
    result = calculate_kpi_status(
        value=45,
        target_value=40,
        higher_is_better=True
    )

    print(f"KPI Status: {result}")

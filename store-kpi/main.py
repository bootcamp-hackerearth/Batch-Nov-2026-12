
from datetime import date, datetime, timedelta
from models.custom_exception import IncompleteBusinessDayError
from models.store import StoreMaster
from models.store_input import StoreDailyInput
from models.target import TargetPerDateFormat
from catalogue.catalogue import KPI_CATALOGUE
from metrics.compute import compute_kpi
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler("dashboard.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# ==================================================
# 1. MOCK STORE
# ==================================================

store = StoreMaster(
    store_id="S001",
    format="Medium",
    selling_area_sqft=2500,
    region="Kerala",
    opened_on=date(2023, 9, 15)
)


# ==================================================
# 2. MOCK TARGETS
# ==================================================

KPI_TARGETS = {
    "sales_per_sqft": 22.0,
    "conversion_rate": 40.0,
    "avg_transaction_value": 260.0,
    "shrink_pct": 1.5,
    "labour_pct": 12.5,
    "in_stock_rate": 98.0
}
SELECTED_KPIS = [
    "conversion_rate",
    "sales_per_sqft",
    "labour_pct",
    "in_stock_rate",
    "shrink_pct",
    "avg_transaction_value",

]


def create_targets():

    targets = []

    month = date.today().replace(day=1)

    for kpi_id, target_value in KPI_TARGETS.items():

        targets.append(
            TargetPerDateFormat(
                format=store.format,
                month=month,
                kpi_id=kpi_id,
                target_value=target_value
            )
        )

    return targets


# ==================================================
# 3. MOCK DAILY INPUT DATA
# ==================================================

MOCK_DATA = [
    (52000, 210, 550, 6200, 500, 1000, 985),
    (48000, 190, 590, 6500, 650, 1000, 980),
    (55000, 220, 610, 6800, 400, 1000, 990),
    (51000, 205, 620, 6600, 700, 1000, 975),
    (47000, 180, 600, 7000, 850, 1000, 970),
    (58000, 235, 650, 7200, 900, 1000, 960),
    (54000, 200, 625, 7500, 1000, 1000, 950)
]


def create_daily_inputs():

    daily_inputs = []

    yesterday = date.today() - timedelta(days=1)

    for index, values in enumerate(MOCK_DATA):

        business_date = yesterday - timedelta(days=6-index)

        raw_input = StoreDailyInput(
            store_id=store.store_id,
            business_date=business_date,
            net_sales=values[0],
            transactions=values[1],
            footfall=values[2],
            labour_cost=values[3],
            shrink_value=values[4],
            active_skus=values[5],
            in_stock_skus=values[6]
        )

        daily_inputs.append(raw_input)

    return daily_inputs


# ==================================================
# 4. COMPUTE ALL KPIs USING F-03
# ==================================================

def generate_computed_values(daily_inputs, targets, selected_kpis):

    computed_values = []

    for raw_input in daily_inputs:

        for kpi_id in selected_kpis:

            try:
             kpi = next(
                 item for item in KPI_CATALOGUE
                 if item.kpi_id == kpi_id
                )

            except StopIteration:
             logger.exception("Failed to calculate KPI %s", kpi_id)
             continue
            
            try:
               result = compute_kpi(
                raw_input=raw_input,
                store=store,
                kpi=kpi,
                targets=targets
              )
            
               computed_values.append(result)
            except IncompleteBusinessDayError as error:
                    logger.error("Cannot compute KPI: %s", error)
            except ValueError as e:
                logger.error("Invalid KPI computation: %s", e)
    
    return computed_values
# ==================================================
# 5. TABLE DISPLAY FUNCTION
# ==================================================

def print_table(headers, rows):

    rows = [
        [str(value) for value in row]
        for row in rows
    ]

    widths = [
        max(
            len(str(header)),
            max((len(row[i]) for row in rows), default=0)
        )
        for i, header in enumerate(headers)
    ]

    separator = "+-" + "-+-".join(
        "-" * width for width in widths
    ) + "-+"

    print(separator)

    print(
        "| " + " | ".join(
            str(header).ljust(widths[i])
            for i, header in enumerate(headers)
        ) + " |"
    )

    print(separator)

    for row in rows:

        print(
            "| " + " | ".join(
                value.ljust(widths[i])
                for i, value in enumerate(row)
            ) + " |"
        )

    print(separator)


# ==================================================
# 6. FORMAT KPI VALUES
# ==================================================

def format_value(kpi_id, value):

    if value is None:
        return "N/A"

    try:
     kpi = next(
        item for item in KPI_CATALOGUE
        if item.kpi_id == kpi_id
     )
    except StopIteration:
        return "UnKnown KPI"

    try:
     if kpi.unit == "percentage":
        return f"{value:.2f}%"

     if kpi.unit == "currency/sqft":
        return f"Rs.{value:.2f}"

     return f"Rs.{value:.2f}"
    except (ValueError,TypeError):
       return "invalid Value"


# ==================================================
# 7. YESTERDAY'S KPI DASHBOARD
# ==================================================

def show_yesterday_dashboard(computed_values, yesterday):
    

    print("\n" + "=" * 90)
    print("                 STORE MANAGER DASHBOARD")
    print("=" * 90)
    logger.info("Generating yesterday's KPI dashboard")
    print(f"Store ID: {store.store_id}")
    print(f"Store Format: {store.format}")
    print(f"Business Date: {yesterday}")

    rows = []

    for result in computed_values:

        if result.business_date != yesterday:
            continue

        kpi = next(
            item for item in KPI_CATALOGUE
            if item.kpi_id == result.kpi_id
        )

        target = KPI_TARGETS[result.kpi_id]

        rows.append([
            result.kpi_id,
            kpi.name,
            format_value(result.kpi_id, result.value),
            format_value(result.kpi_id, target),
            result.status.upper()
        ])

    print("\nYESTERDAY'S KPI PERFORMANCE")

    print_table(
        ["KPI ID", "KPI NAME", "ACTUAL", "TARGET", "STATUS"],
        rows
    )


# ==================================================
# 8. SEVEN-DAY KPI TREND
# ==================================================

def show_seven_day_trend(computed_values, daily_inputs,selected_kpis):
    logger.info("Generating seven day trend")
    print("\nSEVEN-DAY KPI TREND")

    dates = [
        item.business_date for item in daily_inputs
    ]

    headers = ["KPI"]

    headers.extend(
        business_date.strftime("%d-%b")
        for business_date in dates
    )

    rows = []

    for kpi_id in selected_kpis:

     kpi = next(
        item for item in KPI_CATALOGUE
        if item.kpi_id == kpi_id
    )

     row = [kpi.name]

     for business_date in dates:

        result = next(
            (
                item for item in computed_values
                if item.kpi_id == kpi.kpi_id
                and item.business_date == business_date
            ),
            None
        )

        if result is None:
            row.append("N/A")
        else:
            row.append(
                format_value(result.kpi_id, result.value)
            )

     rows.append(row)
    print_table(headers, rows)

# ==================================================
# 9. THREE WORST PERFORMING KPIs
# ==================================================

def show_three_worst_kpis(computed_values, yesterday):
    logger.info("Generating three worst kpis")
    print("\nTHREE WORST PERFORMING KPIs")

    yesterday_results = [
        result for result in computed_values
        if result.business_date == yesterday
        and result.value is not None
        and result.status != "missing"
    ]

    performance = []

    for result in yesterday_results:

        kpi = next(
            item for item in KPI_CATALOGUE
            if item.kpi_id == result.kpi_id
        )

        target = KPI_TARGETS[result.kpi_id]

        if kpi.higher_is_better:
            attainment = result.value / target
        else:
            attainment = (
                target / result.value
                if result.value != 0
                else float("inf")
            )

        performance.append(
            (result, kpi, attainment)
        )

    performance.sort(key=lambda item: item[2])

    rows = []

    for rank, (result, kpi, attainment) in enumerate(
        performance[:3], start=1
    ):

        rows.append([
            rank,
            kpi.name,
            format_value(result.kpi_id, result.value),
            f"{attainment * 100:.2f}%",
            result.status.upper()
        ])

    print_table(
        ["RANK", "KPI", "ACTUAL", "ATTAINMENT", "STATUS"],
        rows
    )


# ==================================================
# 10. MAIN FUNCTION
# ==================================================

def main():

    yesterday =date.today() - timedelta(days=1)

    # Generate mock inputs
    daily_inputs = create_daily_inputs()

    # Generate mock targets
    targets = create_targets()

    # Calculate all KPIs using compute.py
    computed_values = generate_computed_values(
        daily_inputs,
        targets,SELECTED_KPIS
    )
    
    # Display dashboard
    show_yesterday_dashboard(
        computed_values,
        yesterday
    )

    show_seven_day_trend(
        computed_values,
        daily_inputs,SELECTED_KPIS
    )

    show_three_worst_kpis(
        computed_values,
        yesterday
    )

    print("\nDashboard generated successfully.")


if __name__ == "__main__":
    main()

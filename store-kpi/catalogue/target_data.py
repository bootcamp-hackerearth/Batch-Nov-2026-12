from catalogue.target import Target
from datetime import date

TARGETS = [
    # Supermarket - December 2026
    Target("Supermarket", date(2026, 12, 1), "KPI001", 0.25),
    Target("Supermarket", date(2026, 12, 1), "KPI002", 120.0),
    Target("Supermarket", date(2026, 12, 1), "KPI003", 15.0),
    Target("Supermarket", date(2026, 12, 1), "KPI004", 1.5),
    Target("Supermarket", date(2026, 12, 1), "KPI005", 0.95),
    Target("Supermarket", date(2026, 12, 1), "KPI006", 12.0),

    # Convenience - December 2026
    Target("Convenience", date(2026, 12, 1), "KPI001", 0.20),
    Target("Convenience", date(2026, 12, 1), "KPI002", 100.0),
    Target("Convenience", date(2026, 12, 1), "KPI003", 18.0),
    Target("Convenience", date(2026, 12, 1), "KPI004", 2.0),
    Target("Convenience", date(2026, 12, 1), "KPI005", 0.92),
    Target("Convenience", date(2026, 12, 1), "KPI006", 11.0),

    # Hypermarket - December 2026
    Target("Hypermarket", date(2026, 12, 1), "KPI001", 0.28),
    Target("Hypermarket", date(2026, 12, 1), "KPI002", 150.0),
    Target("Hypermarket", date(2026, 12, 1), "KPI003", 12.0),
    Target("Hypermarket", date(2026, 12, 1), "KPI004", 1.2),
    Target("Hypermarket", date(2026, 12, 1), "KPI005", 0.97),
    Target("Hypermarket", date(2026, 12, 1), "KPI006", 15.0),

    # Supermarket - January 2027
    Target("Supermarket", date(2027, 1, 1), "KPI001", 0.26),
    Target("Supermarket", date(2027, 1, 1), "KPI002", 125.0),
    Target("Supermarket", date(2027, 1, 1), "KPI003", 14.0),
    Target("Supermarket", date(2027, 1, 1), "KPI004", 1.4),
    Target("Supermarket", date(2027, 1, 1), "KPI005", 0.96),
    Target("Supermarket", date(2027, 1, 1), "KPI006", 13.0),
]


def get_target(store_format, business_date, kpi_id):
    if store_format == "Express":
        store_format = "Convenience"

    target_month = date(business_date.year, business_date.month, 1)

    for target in TARGETS:
        if (
            target.format == store_format
            and target.month == target_month
            and target.kpi_id == kpi_id
        ):
            return target.target_value

    return None

if __name__ == "__main__":
    # Example usage
    store_format = "Supermarket"
    business_date = date(2026, 12, 1)
    kpi_id = "KPI005"

    target_value = get_target(store_format, business_date, kpi_id)
    if target_value is not None:
        print(f"Target for {store_format}, {business_date}, {kpi_id}: {target_value}")
    else:
        print(f"No target found for {store_format}, {business_date}, {kpi_id}")
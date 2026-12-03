from catalogue.target import Target

TARGETS = [
    # Supermarket - December 2026
    Target("Supermarket", "2026-12", "KPI001", 25.0),
    Target("Supermarket", "2026-12", "KPI002", 12.0),
    Target("Supermarket", "2026-12", "KPI003", 8.0),
    Target("Supermarket", "2026-12", "KPI004", 1.5),
    Target("Supermarket", "2026-12", "KPI005", 95.0),
    Target("Supermarket", "2026-12", "KPI006", 450.0),

    # Convenience - December 2026
    Target("Convenience", "2026-12", "KPI001", 20.0),
    Target("Convenience", "2026-12", "KPI002", 10.0),
    Target("Convenience", "2026-12", "KPI003", 10.0),
    Target("Convenience", "2026-12", "KPI004", 2.0),
    Target("Convenience", "2026-12", "KPI005", 92.0),
    Target("Convenience", "2026-12", "KPI006", 350.0),

    # Hypermarket - December 2026
    Target("Hypermarket", "2026-12", "KPI001", 28.0),
    Target("Hypermarket", "2026-12", "KPI002", 15.0),
    Target("Hypermarket", "2026-12", "KPI003", 9.0),
    Target("Hypermarket", "2026-12", "KPI004", 1.2),
    Target("Hypermarket", "2026-12", "KPI005", 97.0),
    Target("Hypermarket", "2026-12", "KPI006", 500.0),

    # Supermarket - January 2027
    Target("Supermarket", "2027-01", "KPI001", 26.0),
    Target("Supermarket", "2027-01", "KPI002", 12.5),
    Target("Supermarket", "2027-01", "KPI003", 8.5),
    Target("Supermarket", "2027-01", "KPI004", 1.4),
    Target("Supermarket", "2027-01", "KPI005", 96.0),
    Target("Supermarket", "2027-01", "KPI006", 460.0),
]

def get_target(store_format, month, kpi_id):
    for target in TARGETS:
        if (
            target.format == store_format
            and target.month == month
            and target.kpi_id == kpi_id
        ):
            return target.target_value

    return None

if __name__ == "__main__":
    # Example usage
    store_format = "Supermarket"
    month = "2026-12"
    kpi_id = "KPI005"

    target_value = get_target(store_format, month, kpi_id)
    if target_value is not None:
        print(f"Target for {store_format}, {month}, {kpi_id}: {target_value}")
    else:
        print(f"No target found for {store_format}, {month}, {kpi_id}")
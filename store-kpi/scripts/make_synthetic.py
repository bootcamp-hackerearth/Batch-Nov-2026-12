import csv
from datetime import date, timedelta
from pathlib import Path
import random


def create_sample_data(output_folder: Path, num_stores: int = 30, num_days: int = 400, seed: int = 42):
    rng = random.Random(seed)
    output_folder.mkdir(parents=True, exist_ok=True)

    formats = ["express", "standard", "hypermarket"]
    regions = ["North", "South", "West"]
    sqft_limits = {
        "express": (800, 1500),
        "standard": (1600, 3500),
        "hypermarket": (4000, 10000),
    }

    stores = []
    for i in range(1, num_stores + 1):
        fmt = formats[(i - 1) % len(formats)]
        reg = regions[(i - 1) % len(regions)]
        low_sqft, high_sqft = sqft_limits[fmt]
        stores.append({
            "store_id": f"STR_{i:03d}",
            "format": fmt,
            "selling_area_sqft": rng.randint(low_sqft, high_sqft),
            "region": reg,
            "opened_on": "2023-01-15",
        })

    with (output_folder / "stores.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["store_id", "format", "selling_area_sqft", "region", "opened_on"])
        writer.writeheader()
        writer.writerows(stores)

    start_day = date(2025, 1, 1)
    daily_records = []
    for day_offset in range(num_days):
        current_day = start_day + timedelta(days=day_offset)
        for store in stores:
            pos_missing = rng.random() < 0.03
            footfall_missing = rng.random() < 0.02

            footfall = None if footfall_missing else rng.randint(250, 2200)
            if pos_missing:
                net_sales = None
                transactions = None
                units_sold = None
                labour_cost = round(rng.uniform(4000, 25000), 2)
                shrink_value = round(rng.uniform(50, 800), 2)
            else:
                transactions = max(1, int((footfall or 800) * rng.uniform(0.18, 0.55)))
                units_sold = transactions * rng.randint(1, 4)
                avg_price = rng.uniform(250.0, 1400.0)
                net_sales = round(transactions * avg_price, 2)
                labour_cost = round(net_sales * rng.uniform(0.08, 0.18), 2)
                shrink_value = round(net_sales * rng.uniform(0.002, 0.025), 2)

            active_skus = rng.randint(500, 3000)
            in_stock_skus = int(active_skus * rng.uniform(0.85, 0.99))

            daily_records.append({
                "store_id": store["store_id"],
                "business_date": current_day.isoformat(),
                "net_sales": net_sales,
                "transactions": transactions,
                "units_sold": units_sold,
                "footfall": footfall,
                "labour_cost": labour_cost,
                "shrink_value": shrink_value,
                "active_skus": active_skus,
                "in_stock_skus": in_stock_skus,
                "pos_missing": pos_missing,
                "footfall_missing": footfall_missing,
            })

    with (output_folder / "store_daily_input.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "store_id",
                "business_date",
                "net_sales",
                "transactions",
                "units_sold",
                "footfall",
                "labour_cost",
                "shrink_value",
                "active_skus",
                "in_stock_skus",
                "pos_missing",
                "footfall_missing",
            ],
        )
        writer.writeheader()
        writer.writerows(daily_records)


if __name__ == "__main__":
    create_sample_data(Path("data/synthetic"))
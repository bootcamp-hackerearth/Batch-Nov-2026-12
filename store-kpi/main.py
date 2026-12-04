import csv
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import date, timedelta
from pathlib import Path

from catalogue import (
    apply_formula_change_and_restate,
    create_standard_catalogue,
)
from comparison import build_fair_comparison_response
from metrics import Target, TargetBook, apply_targets, run_kpi_computation
from pipeline import Store, execute_pipeline
from web import render_store_manager_payload


def print_banner(title: str) -> None:
    print("\n" + "=" * 72)
    print(f" {title}")
    print("=" * 72)


def save_data_outputs(all_scored_values, express_comp: dict, restate_outcome) -> None:
    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)

    with (out_dir / "daily_kpi_results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["store_id", "business_date", "kpi_id", "version", "value", "status"])
        for kv in all_scored_values:
            writer.writerow([kv.store_id, kv.business_date.isoformat(), kv.kpi_id, kv.kpi_version, kv.value, kv.status])

    (out_dir / "fair_comparison.json").write_text(json.dumps(express_comp, indent=2), encoding="utf-8")

    audit_rows = [
        {
            "store_id": log.store_id,
            "business_date": log.business_date.isoformat(),
            "kpi_id": log.kpi_id,
            "previous_version": log.previous_version,
            "previous_value": log.previous_value,
            "restated_version": log.restated_version,
            "restated_value": log.restated_value,
        }
        for log in restate_outcome.audit_trail
    ]
    (out_dir / "restatement_audit.json").write_text(json.dumps(audit_rows, indent=2), encoding="utf-8")


def run_cli_demo() -> None:
    target_day = date(2026, 12, 1)

    stores = [
        Store("S01", "Express", 1800.0, "South", date(2024, 1, 1)),
        Store("S02", "Express", 2000.0, "South", date(2024, 1, 1)),
        Store("S03", "Express", 2200.0, "North", date(2024, 1, 1)),
        Store("S04", "Flagship", 12000.0, "West", date(2024, 1, 1)),
        Store("S05", "Flagship", 14000.0, "West", date(2024, 6, 1)),
    ]

    print_banner("F-01: GOVERNED KPI CATALOGUE (ACTIVE DEFINITIONS)")
    catalogue = create_standard_catalogue(start_date=date(2026, 1, 1))
    for kpi in catalogue.active_definitions(target_day):
        print(f"  {kpi.kpi_id:<18} | v{kpi.version} | {kpi.name:<26} | Formula: {kpi.formula}")

    target_book = TargetBook(
        [
            Target("Express", "2026-12", "NET_SALES", 100000.0),
            Target("Express", "2026-12", "CONVERSION_RATE", 30.0),
            Target("Express", "2026-12", "LABOUR_COST_PCT", 15.0),
            Target("Express", "2026-12", "ATV", 500.0),
            Target("Express", "2026-12", "SHRINKAGE_PCT", 1.5),
            Target("Express", "2026-12", "AVAILABILITY_PCT", 96.0),
            Target("Express", "2026-12", "SALES_PER_SQFT", 50.0),
            Target("Flagship", "2026-12", "NET_SALES", 600000.0),
            Target("Flagship", "2026-12", "SALES_PER_SQFT", 50.0),
        ]
    )

    print_banner(f"F-02 & R-03: DAILY PIPELINE & COMPLETENESS AUDIT ({target_day})")
    all_scored_values = []
    latest_inputs = []

    for offset in range(6, -1, -1):
        day = target_day - timedelta(days=offset)
        day_str = day.isoformat()

        pos_feed = [
            {"store_id": "S01", "business_date": day_str, "net_sales": 72000, "transactions": 144},
            {"store_id": "S02", "business_date": day_str, "net_sales": 100000, "transactions": 200},
            {"store_id": "S03", "business_date": day_str, "net_sales": 143000, "transactions": 260},
            {"store_id": "S04", "business_date": day_str, "net_sales": 540000, "transactions": 600},
            {"store_id": "S05", "business_date": day_str, "net_sales": 700000, "transactions": 700},
        ]
        footfall_feed = [
            {"store_id": "S01", "business_date": day_str, "footfall": 600},
            {"store_id": "S03", "business_date": day_str, "footfall": 800},
            {"store_id": "S04", "business_date": day_str, "footfall": 2000},
            {"store_id": "S05", "business_date": day_str, "footfall": 2200},
        ]
        if day != target_day:
            footfall_feed.append({"store_id": "S02", "business_date": day_str, "footfall": 650})

        labour_feed = [
            {"store_id": "S01", "business_date": day_str, "labour_cost": 11520},
            {"store_id": "S02", "business_date": day_str, "labour_cost": 14500},
            {"store_id": "S03", "business_date": day_str, "labour_cost": 19000},
            {"store_id": "S04", "business_date": day_str, "labour_cost": 75000},
            {"store_id": "S05", "business_date": day_str, "labour_cost": 92000},
        ]
        stock_feed = [
            {"store_id": s.store_id, "business_date": day_str, "shrink_value": 800, "active_skus": 500, "in_stock_skus": 488}
            for s in stores
        ]

        outcome = execute_pipeline(stores, pos_feed, footfall_feed, labour_feed, stock_feed, day)
        raw_kpis = run_kpi_computation(day, stores, outcome.records, catalogue)
        scored_kpis = apply_targets(raw_kpis, stores, target_book, catalogue)
        all_scored_values.extend(scored_kpis)

        if day == target_day:
            latest_inputs = outcome.records
            print(f"  Expected Stores : {outcome.audit.expected_count}")
            print(f"  Complete Stores : {outcome.audit.complete_stores}")
            print(f"  Incomplete (R-03): {outcome.audit.incomplete_stores} (S02 missing footfall -> CONVERSION_RATE marked INCOMPLETE)")

    print_banner("F-06: STORE MANAGER VIEW (STORE S01 - EXPRESS)")
    dashboard = render_store_manager_payload(
        store=stores[0],
        business_date=target_day,
        kpi_values=all_scored_values,
        catalogue=catalogue,
        target_book=target_book,
    )
    print(f"  Store: {dashboard.store_id} ({dashboard.format}, {dashboard.region}) | Date: {dashboard.business_date}")
    print("\n  Yesterday's KPIs vs Target (R-02 Statuses):")
    for item in dashboard.daily_kpis:
        val_str = f"{item.value:.2f}" if item.value is not None else "INCOMPLETE"
        tgt_str = f"{item.target_value:.2f}" if item.target_value is not None else "-"
        att_str = f"{item.attainment_pct:.1f}%" if item.attainment_pct is not None else "-"
        print(f"    {item.kpi_id:<18} | Actual: {val_str:<10} | Target: {tgt_str:<10} | Att: {att_str:<7} | Status: {item.status}")

    print("\n  Top 3 Worst KPIs Requiring Action Before Opening:")
    for rank, worst in enumerate(dashboard.bottom_three_kpis, start=1):
        print(f"    #{rank} {worst.name} ({worst.kpi_id}) -> {worst.status} ({worst.attainment_pct}% attainment)")

    print_banner("F-05 & R-06: FAIR COMPARISON (SALES PER SQFT FORMAT INDEX)")
    express_comp = build_fair_comparison_response(all_scored_values, stores, "Express", target_day)
    print(f"  Express Format (3 stores -> Eligible: {express_comp['eligible']}):")
    for row in express_comp["results"]:
        print(
            f"    {row['store_id']} ({row['selling_area_sqft']:.0f} sqft) | "
            f"Sales/SqFt: {row['raw_value']:.2f} | Median: {row['format_median']:.2f} | "
            f"Fair Index: {row['fair_index']}"
        )

    flagship_comp = build_fair_comparison_response(all_scored_values, stores, "Flagship", target_day)
    print(f"\n  Flagship Format (2 stores -> Eligible: {flagship_comp['eligible']}):")
    print(f"    Blocked by Rule -> {flagship_comp['reason']}")

    print_banner("F-07 & R-05: KPI FORMULA RESTATEMENT & APPEND-ONLY AUDIT")
    restate_outcome = apply_formula_change_and_restate(
        catalogue=catalogue,
        kpi_id="ATV",
        new_formula="net_sales / footfall (v2 restated)",
        numerator_source="net_sales",
        denominator_source="footfall",
        effective_from=target_day,
        owner="Head Office",
        stores=[stores[0]],
        daily_inputs=latest_inputs,
        prior_values=[kv for kv in all_scored_values if kv.store_id == "S01" and kv.business_date == target_day],
        target_book=target_book,
    )
    print(f"  ATV v1 closed on: {restate_outcome.prior_definition.effective_to}")
    print(f"  ATV v2 active from: {restate_outcome.new_definition.effective_from}")
    for log in restate_outcome.audit_trail:
        print(
            f"  Audit Log -> Store {log.store_id} on {log.business_date}: "
            f"v{log.previous_version} ({log.previous_value}) -> v{log.restated_version} ({log.restated_value}) | "
            f"Total preserved rows (R-05): {len(restate_outcome.all_version_rows)}"
        )
    print("=" * 72 + "\n")

    save_data_outputs(all_scored_values, express_comp, restate_outcome)


if __name__ == "__main__":
    buffer = io.StringIO()
    original_stdout = sys.stdout

    class TeeStream:
        def write(self, text: str) -> int:
            original_stdout.write(text)
            return buffer.write(text)

        def flush(self) -> None:
            original_stdout.flush()

    with redirect_stdout(TeeStream()):
        run_cli_demo()

    Path("output").mkdir(exist_ok=True)
    Path("output/cli_demo_report.txt").write_text(buffer.getvalue(), encoding="utf-8")
    print("Saved reports to store-kpi/output/ (cli_demo_report.txt, daily_kpi_results.csv, fair_comparison.json, restatement_audit.json)")
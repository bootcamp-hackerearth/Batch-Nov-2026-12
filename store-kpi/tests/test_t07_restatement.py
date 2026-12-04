from datetime import date, datetime
from catalogue import KPICatalogue, apply_formula_change_and_restate
from metrics import TargetBook, apply_targets, run_kpi_computation
from pipeline import Store, StoreDailyInput

#1
def test_f07_and_r05_formula_change_preserves_old_rows_and_appends_new_version(
    sample_stores: list[Store],
    catalogue: KPICatalogue,
    target_book: TargetBook,
    fixed_clock: datetime,
) -> None:
    s01 = sample_stores[0]
    day_before = date(2026, 11, 20)
    day_effective = date(2026, 12, 1)

    inputs = [
        StoreDailyInput("S01", day_before, net_sales=100000.0, transactions=200),
        StoreDailyInput("S01", day_effective, net_sales=100000.0, transactions=200),
    ]

    initial_vals = []
    for d in (day_before, day_effective):
        raw = run_kpi_computation(d, [s01], inputs, catalogue, reference_clock=fixed_clock)
        initial_vals.extend(apply_targets(raw, [s01], target_book, catalogue))

    # Change ATV formula effective 2026-12-01 (use footfall as denominator for test verification)
    outcome = apply_formula_change_and_restate(
        catalogue=catalogue,
        kpi_id="ATV",
        new_formula="net_sales / transactions (v2)",
        numerator_source="net_sales",
        denominator_source="transactions",
        effective_from=day_effective,
        owner="Head Office",
        stores=[s01],
        daily_inputs=inputs,
        prior_values=initial_vals,
        target_book=target_book,
        reference_clock=fixed_clock,
    )

    assert outcome.prior_definition.version == 1
    assert outcome.prior_definition.effective_to == date(2026, 11, 30)
    assert outcome.new_definition.version == 2

    # R-05: Old v1 rows remain intact; new v2 row is appended for day_effective
    atv_rows = [kv for kv in outcome.all_version_rows if kv.kpi_id == "ATV"]
    assert len(atv_rows) == 3
    assert [(r.business_date, r.kpi_version) for r in atv_rows] == [
        (day_before, 1),
        (day_effective, 1),
        (day_effective, 2),
    ]
    assert len(outcome.audit_trail) == 1
    assert outcome.audit_trail[0].previous_version == 1
    assert outcome.audit_trail[0].restated_version == 2
"""Build and validate an independent 2022–25 DuckDB market feature panel."""
import argparse
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT / "sql"
FORECAST_COLUMNS = ["forecast_hour_beginning_utc", "evaluated_at_utc", "forecast_area", "forecast_load_mw"]
ACTUAL_COLUMNS = ["datetime_beginning_utc", "load_area", "prelim_load_avg_hourly"]
YEARS = range(2022, 2026)


def read_feed(folder, prefix, columns, *, optional=False):
    paths = [folder / f"{prefix}_{year}_h{half}.json" for year in YEARS for half in (1, 2)]
    if optional and not any(path.exists() for path in paths):
        return pd.DataFrame({column: pd.Series(dtype="string") for column in columns})
    rows = []
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"Missing historical cache: {path}")
        payload = json.loads(path.read_text())
        items = payload["items"]
        if len(items) != payload["totalRows"]:
            raise ValueError(f"Partial PJM response: {path}")
        rows.extend(items)
    if not rows:
        raise ValueError(f"No records in {prefix}")
    return pd.DataFrame(rows).loc[:, columns]


def build_panel(prices, forecasts, actual, *, decision_hour_ept, availability_buffer_minutes):
    """Run SQL with typed UTC joins and fail-closed input/cardinality checks."""
    if not 0 <= decision_hour_ept < 24 or availability_buffer_minutes < 0:
        raise ValueError("Invalid decision timing")
    with duckdb.connect() as con:
        con.execute("SET TimeZone = 'UTC'")
        con.register("price_rows", prices)
        con.register("forecast_rows", forecasts)
        con.register("actual_rows", actual)
        con.execute(
            "CREATE TEMP TABLE settings AS SELECT ?::INTEGER AS decision_hour_ept, "
            "?::INTEGER AS availability_buffer_minutes",
            [decision_hour_ept, availability_buffer_minutes],
        )
        audit = con.execute((SQL_DIR / "validate_input_keys.sql").read_text()).df().iloc[0].to_dict()
        if not audit["price_rows"] or any(value for key, value in audit.items() if key != "price_rows"):
            raise ValueError(f"Invalid market input keys: {audit}")
        panel = con.execute((SQL_DIR / "build_market_panel.sql").read_text()).df()
    if len(panel) != len(prices) or not panel.utc.is_unique:
        raise ValueError("Hourly join changed price row cardinality")
    covered = panel.available
    if not (panel.loc[covered, "assumed_available"] <= panel.loc[covered, "decision"]).all():
        raise ValueError("Forecast availability cutoff violated")
    if not (panel.loc[covered, "issue"] < panel.loc[covered, "utc"]).all():
        raise ValueError("Forecast issue must precede its delivery hour")
    return panel


def verify_against_reference(panel, reference, feature_columns):
    """Check the SQL panel against the existing pandas feature implementation."""
    columns = ["utc", "issue", "decision", "assumed_available", "forecast_load_mw",
               "available", "actual_gw", "error_gw", "spread"] + list(feature_columns)
    for column in dict.fromkeys(columns):
        left = panel[column].reset_index(drop=True)
        right = reference[column].reset_index(drop=True)
        if column in {"utc", "issue", "decision", "assumed_available"}:
            left = pd.to_datetime(left, utc=True).astype("datetime64[ns, UTC]")
            right = pd.to_datetime(right, utc=True).astype("datetime64[ns, UTC]")
        pd.testing.assert_series_equal(
            left, right, check_dtype=False, check_exact=False, rtol=1e-9, atol=1e-9
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backtest", action="store_true",
                        help="Run the existing historical Python backtest on the audited SQL panel")
    args = parser.parse_args()
    # Keep historical and frozen sources intact. Never call signal_v2.py.
    import research as R
    import signals as S

    prices = R.attach_costs(R.load_data())
    folder = ROOT / "data" / "forecast"
    forecasts = read_feed(folder, "load_forecast", FORECAST_COLUMNS)
    actual = read_feed(folder, "actual_load", ACTUAL_COLUMNS, optional=True)
    panel = build_panel(
        prices, forecasts, actual,
        decision_hour_ept=S.CFG["decision_hour_ept"],
        availability_buffer_minutes=S.CFG["creation_to_availability_buffer_minutes"],
    )
    reference, _ = S.build_features(prices)
    verify_against_reference(panel, reference, S.CAL + S.LOAD)
    derived = ROOT / "data" / "derived"
    derived.mkdir(parents=True, exist_ok=True)
    # Use DuckDB for the Parquet export; no pyarrow dependency.
    with duckdb.connect() as con:
        con.register("panel", panel)
        con.execute("COPY panel TO ? (FORMAT PARQUET)", [str(derived / "sql_market_hours.parquet")])
    qa = {
        "period": "historical 2022–2025",
        "price_hours": len(panel),
        "forecast_covered_hours": int(panel.available.sum()),
        "actual_load_hours": int(panel.actual_gw.notna().sum()),
        "reference_feature_parity": True,
    }
    if args.backtest:
        predictions, _ = S.backtest(panel)
        evaluation = predictions[(predictions.year >= 2023) & predictions.available].reset_index(drop=True)
        if evaluation.empty:
            raise ValueError("No historical evaluation hours")
        strategy_metrics = {}
        import numpy as np
        strategies = {"No trade": np.zeros(len(evaluation)), "Always INC": np.ones(len(evaluation)),
                      "Always DEC": -np.ones(len(evaluation))}
        for name, column in [("Calendar HGB", "pred_calendar"), ("Load Ridge", "pred_ridge"),
                             ("Load HGB", "pred_load")]:
            strategies[name] = S.choose(evaluation, evaluation[column].to_numpy())
        if evaluation.pred_error_spread.notna().all():
            strategies["Expected error -> spread"] = S.choose(evaluation, evaluation.pred_error_spread.to_numpy())
        for name, positions in strategies.items():
            net, gross, cost = R.pnl(evaluation, positions)
            strategy_metrics[name] = R.metrics(evaluation, positions, net, gross, cost)
        qa["historical_backtest"] = strategy_metrics
    (derived / "sql_pipeline_audit.json").write_text(json.dumps(qa, indent=2, allow_nan=False))
    print(json.dumps(qa, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

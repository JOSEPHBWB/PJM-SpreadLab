-- This is an alternate historical input pipeline, not the frozen 2026 policy.
-- UTC keys preserve both occurrences of an autumn DST hour.
WITH forecast_times AS (
    SELECT
        CAST(forecast_hour_beginning_utc AS TIMESTAMPTZ) AS utc,
        CAST(evaluated_at_utc AS TIMESTAMPTZ) AS issue,
        CAST(forecast_load_mw AS DOUBLE) AS forecast_load_mw
    FROM forecast_rows
), forecast_cutoffs AS (
    SELECT f.*,
        issue + availability_buffer_minutes * INTERVAL '1 minute' AS assumed_available,
        timezone('America/New_York',
            date_trunc('day', timezone('America/New_York', utc))
            - INTERVAL '1 day' + decision_hour_ept * INTERVAL '1 hour') AS decision
    FROM forecast_times f CROSS JOIN settings
), eligible AS (
    SELECT *,
        LAG(forecast_load_mw) OVER (PARTITION BY utc ORDER BY issue) AS prior_value,
        ROW_NUMBER() OVER (PARTITION BY utc ORDER BY issue DESC) AS snapshot_rank
    FROM forecast_cutoffs
    WHERE assumed_available <= decision AND issue < utc
), selected AS (
    SELECT utc, issue, decision, assumed_available, forecast_load_mw,
        COALESCE(forecast_load_mw - prior_value, 0.0) / 1000.0 AS revision_gw,
        CAST(prior_value IS NOT NULL AS DOUBLE) AS has_revision
    FROM eligible WHERE snapshot_rank = 1
), actual_load AS (
    SELECT CAST(datetime_beginning_utc AS TIMESTAMPTZ) AS utc,
        SUM(CAST(prelim_load_avg_hourly AS DOUBLE)) / 1000.0 AS actual_gw
    FROM actual_rows
    WHERE isfinite(TRY_CAST(prelim_load_avg_hourly AS DOUBLE))
    GROUP BY utc
    HAVING COUNT(DISTINCT load_area) = 10
), market_panel AS (
    SELECT p.*, f.issue, f.decision, f.assumed_available, f.forecast_load_mw,
        f.revision_gw, f.has_revision,
        f.forecast_load_mw IS NOT NULL AS available,
        f.forecast_load_mw / 1000.0 AS forecast_gw,
        a.actual_gw
    FROM price_rows p
    LEFT JOIN selected f ON p.utc = f.utc
    LEFT JOIN actual_load a ON p.utc = a.utc
), daily_features AS (
    SELECT *,
        AVG(forecast_gw) OVER (PARTITION BY "date") AS day_mean,
        MAX(forecast_gw) OVER (PARTITION BY "date") AS day_max,
        MIN(forecast_gw) OVER (PARTITION BY "date") AS day_min,
        COALESCE(forecast_gw - LAG(forecast_gw) OVER (
            PARTITION BY "date" ORDER BY utc), 0.0) AS ramp
    FROM market_panel
)
SELECT *,
    day_max - day_min AS day_range,
    forecast_gw - day_mean AS relative_load,
    epoch(decision - issue) / 3600.0 AS forecast_age,
    SIN(2 * PI() * hour / 24) AS hour_sin,
    COS(2 * PI() * hour / 24) AS hour_cos,
    SIN(4 * PI() * hour / 24) AS hour_sin2,
    COS(4 * PI() * hour / 24) AS hour_cos2,
    SIN(2 * PI() * (isodow("local") - 1) / 7) AS dow_sin,
    COS(2 * PI() * (isodow("local") - 1) / 7) AS dow_cos,
    SIN(2 * PI() * (month("local") - 1) / 12) AS month_sin,
    COS(2 * PI() * (month("local") - 1) / 12) AS month_cos,
    actual_gw - forecast_gw AS error_gw
FROM daily_features
ORDER BY utc;

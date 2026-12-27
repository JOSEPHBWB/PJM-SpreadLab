-- Fail on ambiguous joins rather than silently discard duplicate PJM records.
WITH forecasts AS (
    SELECT
        TRY_CAST(forecast_hour_beginning_utc AS TIMESTAMPTZ) AS utc,
        TRY_CAST(evaluated_at_utc AS TIMESTAMPTZ) AS issue,
        forecast_area,
        TRY_CAST(forecast_load_mw AS DOUBLE) AS load_mw
    FROM forecast_rows
), actual AS (
    SELECT TRY_CAST(datetime_beginning_utc AS TIMESTAMPTZ) AS utc, load_area
    FROM actual_rows
)
SELECT
    (SELECT COUNT(*) FROM price_rows) AS price_rows,
    (SELECT COUNT(*) FROM (
        SELECT utc FROM price_rows GROUP BY utc HAVING COUNT(*) > 1
    )) AS duplicate_price_hours,
    (SELECT COUNT(*) FROM price_rows WHERE utc IS NULL) AS null_price_hours,
    (SELECT COUNT(*) FROM forecasts WHERE utc IS NULL OR issue IS NULL
        OR forecast_area IS DISTINCT FROM 'RTO'
        OR load_mw IS NULL OR NOT isfinite(load_mw)) AS invalid_forecast_rows,
    (SELECT COUNT(*) FROM (
        SELECT utc, issue FROM forecasts GROUP BY utc, issue HAVING COUNT(*) > 1
    )) AS duplicate_forecast_keys,
    (SELECT COUNT(*) FROM actual WHERE utc IS NULL OR load_area IS NULL
        OR load_area NOT IN ('AEP','AP','ATSI','DAY','DEOK','DOM','DUQ','EKPC','MIDATL','NI'))
        AS invalid_actual_keys,
    (SELECT COUNT(*) FROM (
        SELECT utc, load_area FROM actual GROUP BY utc, load_area HAVING COUNT(*) > 1
    )) AS duplicate_actual_keys;

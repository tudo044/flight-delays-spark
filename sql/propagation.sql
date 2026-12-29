WITH legs AS (
    SELECT
        origin,
        is_late,
        arr_delay,
        LAG(dest) OVER aircraft_day AS previous_dest,
        LAG(arr_delay) OVER aircraft_day AS previous_delay
    FROM flights
    WHERE tail_number IS NOT NULL
    WINDOW aircraft_day AS (PARTITION BY tail_number, flight_date ORDER BY sched_dep)
)
SELECT
    CASE
        WHEN previous_delay < 15 THEN 'under 15 min'
        WHEN previous_delay < 30 THEN '15-29 min'
        WHEN previous_delay < 60 THEN '30-59 min'
        WHEN previous_delay < 120 THEN '1-2 hours'
        ELSE 'over 2 hours'
    END AS previous_flight,
    COUNT(*) AS flights,
    AVG(is_late) AS late_share
FROM legs
WHERE previous_dest = origin
    AND previous_delay IS NOT NULL
    AND arr_delay IS NOT NULL
GROUP BY previous_flight
ORDER BY MIN(previous_delay)

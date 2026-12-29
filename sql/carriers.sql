SELECT
    f.carrier,
    c.name,
    COUNT(*) AS flights,
    AVG(f.is_late) AS late_share,
    PERCENTILE_APPROX(f.arr_delay, 0.5) AS median_delay
FROM flights f
JOIN carriers c ON f.carrier = c.code
WHERE f.arr_delay IS NOT NULL
GROUP BY f.carrier, c.name
ORDER BY late_share DESC

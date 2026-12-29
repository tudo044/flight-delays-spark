SELECT
    origin,
    COUNT(*) AS flights,
    AVG(is_late) AS late_share
FROM flights
WHERE arr_delay IS NOT NULL
GROUP BY origin
HAVING COUNT(*) >= 50000
ORDER BY late_share DESC

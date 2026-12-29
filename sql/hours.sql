SELECT
    dep_hour,
    COUNT(*) AS flights,
    AVG(is_late) AS late_share
FROM flights
WHERE arr_delay IS NOT NULL
GROUP BY dep_hour
HAVING COUNT(*) >= 5000
ORDER BY dep_hour

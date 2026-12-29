SELECT
    month,
    COUNT(*) AS flights,
    AVG(cancelled) AS cancelled_share,
    AVG(is_late) AS late_share
FROM flights
GROUP BY month
ORDER BY month

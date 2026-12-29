SELECT
    SUM(late_aircraft_delay) AS late_aircraft,
    SUM(carrier_delay) AS carrier,
    SUM(nas_delay) AS air_system,
    SUM(weather_delay) AS weather,
    SUM(security_delay) AS security
FROM flights
WHERE is_late = 1

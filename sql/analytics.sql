SELECT weather_date, temp_avg_c,
       round(avg(temp_avg_c) OVER (ORDER BY weather_date
         RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW), 2) AS trailing_week_c
FROM daily_weather ORDER BY weather_date;

SELECT weather_date, temp_max_c FROM daily_weather ORDER BY temp_max_c DESC LIMIT 5;

SELECT date_trunc('month', weather_date::timestamp) AS month,
       sum(rainfall_mm) AS total_mm, count(*) AS days_available
FROM daily_weather GROUP BY 1 ORDER BY 1;

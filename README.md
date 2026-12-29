# US flight delays with Spark

Which flights arrive late, why, and how much of it can be predicted from the schedule alone? The project goes through all 7 million domestic flights reported by US airlines in 2025, using PySpark and Spark SQL for the data work and scikit-learn for the model.

## Data

[Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ), published monthly by the US Bureau of Transportation Statistics. 7,001,619 flights, 14 airlines, January to December 2025.

A flight is late when it arrives 15 or more minutes after schedule, the definition used by the US Department of Transportation. Cancelled and diverted flights (1.7%) have no arrival delay, so they only count towards the cancellation rate.

## What I found

22% of flights arrived late. The median flight was 6 minutes early.

![Late share by month](reports/figures/01_months.png)

June, July and December are the worst months, September is the best.

![Late share by hour](reports/figures/02_hours.png)

9% of flights leaving between 5 and 6 AM arrive late, against 33% of those leaving between 7 and 8 PM.

![Delay propagation](reports/figures/03_propagation.png)

Part of the reason is that aircraft fly several legs a day. I matched every flight with the previous one of the same aircraft. When that one landed on time or less than 15 minutes late, 14% of the next flights were late. When it was 30 to 59 minutes late, 72% were. The causes reported by the airlines point the same way: late incoming aircraft make up 39% of the delay minutes, weather only 6%.

![Airlines](reports/figures/04_carriers.png)

Between the airlines, Frontier has the highest share of late arrivals (27.9%) and Hawaiian the lowest (17.3%). They fly different routes, so this is not a pure ranking of quality.

## Predicting late flights

The model uses only what is known well before the flight: airline, origin, destination, departure hour, weekday, distance and the number of departures from the same airport in the same hour.

The split follows time: training on a sample from January to September, October for choosing the decision threshold, November and December for the test.

| | Logistic regression | Gradient boosting |
|---|---|---|
| ROC AUC | 0.625 | 0.637 |
| Average precision (24% of test flights are late) | 0.324 | 0.340 |
| Precision | 0.307 | 0.312 |
| Recall | 0.616 | 0.621 |
| Late share in the riskiest 10% | 37.5% | 39.9% |

![Risk deciles](reports/figures/06_risk_deciles.png)

The schedule is good enough to rank flights by risk: the riskiest tenth is late four times as often as the safest tenth. It is not good enough to say whether one particular flight will be late, and roughly two out of three alerts would be false. Departure hour matters far more than anything else.

![Feature importance](reports/figures/05_importance.png)

## Running it

Needs Python 3.11+ and Java 17 or 21 (for Spark).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

The first run downloads about 350 MB from the BTS site and keeps the needed columns as Parquet (66 MB). After that everything takes a little over a minute on a laptop. The notebook `notebooks/flight_delays.ipynb` walks through the same steps.

## Structure

```
main.py             runs everything
notebooks/          the analysis, step by step
sql/                Spark SQL queries
src/download.py     downloads the monthly files, saves them as Parquet
src/flights.py      Spark session, derived columns, SQL views
src/model.py        features, training, evaluation
src/charts.py       charts
reports/            figures and model metrics
```

## Limitations

- No weather data. Joining hourly weather per airport would be the first thing to add.
- One year only, so seasonal patterns can't be separated from what was particular to 2025.
- November and December are not typical months, and the model never saw them in training.
- The model does not know about the incoming aircraft. A version that runs an hour before departure could, and would likely do much better.
- The previous flight is matched by scheduled local time within the same day, so overnight rotations are left out.

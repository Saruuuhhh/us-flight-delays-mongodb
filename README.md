# US Flight Delays: ETL + MongoDB Analytics

A small data engineering pipeline: raw US airport delay statistics are **extracted, cleaned, validated and loaded into MongoDB**, then analysed with **aggregation pipelines**. The same pipelines are provided for Python (pymongo) and for `mongosh`, and are covered by tests.

![Yearly trend](figures/yearly_trend.png)

## Dataset
Bureau of Transportation Statistics on-time data (via the CORGIS *Airlines* dataset): **4,408 airport-month records** for **29 major US airports**, Jun 2003 – Jan 2016, about 50 million flights in total. It includes delay counts and minutes by cause (carrier, late aircraft, National Aviation System, security, weather), plus cancellations and diversions.

## Pipeline

```
data/raw/airlines_2003_2016.json
        │  extract
        ▼
  transform ─ one clean document per airport-month
        │      • nested-only schema (the raw export duplicated every field nested + flattened)
        │      • carriers: comma-separated string → array
        │      • "YYYY/MM" label → real date, year, month
        │      • derived KPIs: on-time rate, cancellation rate, avg delay minutes
        ▼
  clean ─ data-quality fixes logged to aviation.data_quality_log
        ▼
  validate ─ unique keys · flight totals add up · no negative counts
        ▼
  load ─ aviation.flights + indexes (airport+date unique, year, carriers)
```

**Data-quality findings:** two source records report a *negative* number of security delays (Tampa Sep 2003 and Miami Sep 2008). These are clamped to 0 and logged. The source also misspells "February" as "Febuary", so month names are regenerated from the month number.

## Example document
```json
{
  "_id": "ATL-2003-06",
  "airport": {"code": "ATL", "name": "Atlanta, GA: Hartsfield-Jackson Atlanta International", "state": "GA"},
  "period": {"date": "2003-06-01", "year": 2003, "month": 6, "month_name": "June"},
  "carriers": ["American Airlines Inc.", "JetBlue Airways", "..."],
  "flights": {"total": 30060, "on_time": 23974, "delayed": 5843, "cancelled": 216, "diverted": 27},
  "delays_by_cause": {"carrier": 1009, "late_aircraft": 1275, "national_aviation_system": 3217, "security": 17, "weather": 328},
  "kpi": {"on_time_rate": 0.7975, "cancel_rate": 0.0072, "avg_delay_min": 46.0}
}
```

## Questions answered ([`src/pipelines.py`](src/pipelines.py) · [`queries/aggregations.mongodb.js`](queries/aggregations.mongodb.js))

| # | Question | Finding |
|---|---|---|
| Q1 | How many airports does each airline serve? | 7 airlines (American, Delta, United, Continental, Northwest, ExpressJet, Atlantic Southeast) operate at all 29 |
| Q2 | Total delayed flights in a month (Jun 2003) | 55,200 delayed out of 332,340 flights (16.6%) |
| Q3 | Delays by cause (Jun 2003) | The National Aviation System is the largest cause (25,822), ahead of late aircraft (14,503) |
| Q4 | Average cancellations per airport in June, by year | Peaked in **2007** at 383 per airport |
| Q5 | Worst weather-delay airport-months | **Atlanta, July 2007** (812 weather delays) |
| Q6 | On-time ranking for 2015 | **Salt Lake City** (86.9%), then Atlanta (84.4%) |
| Q7 | Network-wide yearly trend | On-time rate bottomed at **72.6% in 2007** and recovered to about 80% by 2015 |

Full output: [`results/run_log.txt`](results/run_log.txt) and [`results/query_results.json`](results/query_results.json).

### Fixes compared with the original coursework queries
- The collection name was inconsistent (`Flights` in one query, `flights` in the others). MongoDB is case-sensitive, so one query read an empty collection.
- `$regex` was applied to `Time`, which is an object, so the month filters matched nothing. They now match `period.year` and `period.month`.
- `$unwind` was applied to `Carriers`, an object holding a comma-separated string, so airlines were never split. Carriers are now an array.
- The worst-weather query grouped all Junes from every year together; it now reports a specific airport, month and year.

## Run it

```bash
pip install -r requirements.txt
pytest -q                                   # 6 tests, in-memory MongoDB (mongomock)

cd src
python run_queries.py --mock                # no MongoDB server needed
python run_queries.py --uri mongodb://localhost:27017   # real server
python charts.py
```

With Docker you can start a real server first: `docker run -d -p 27017:27017 mongo:7`. Then run the mongosh script:
`mongosh aviation queries/aggregations.mongodb.js`

## Stack
Python · MongoDB · pymongo · aggregation framework · pandas · pytest · mongomock · matplotlib

---
*Built from my NoSQL module group assignment in the Advanced Diploma in Data Science; redesigned as an ETL pipeline with tests for this portfolio.*

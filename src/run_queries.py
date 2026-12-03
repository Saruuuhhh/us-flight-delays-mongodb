"""Load the data and run every analytical pipeline, printing results and saving them to results/."""
import argparse
import json
from pathlib import Path

import pandas as pd

import etl
import pipelines as q

OUT = Path(__file__).resolve().parents[1] / "results"

QUERIES = {
    "q1_airports_per_airline": q.airports_per_airline(),
    "q2_total_delays_2003_06": q.total_delays_in_month(2003, 6),
    "q3_delay_causes_2003_06": q.delay_causes_in_month(2003, 6),
    "q4_avg_cancelled_june_by_year": q.avg_cancelled_per_airport(6),
    "q5_most_weather_affected": q.most_weather_affected(5),
    "q6_on_time_ranking_2015": q.airport_on_time_ranking(2015),
    "q7_yearly_trend": q.yearly_trend(),
}


def main(db):
    print(f"loaded {etl.run(db)} documents\n")
    OUT.mkdir(exist_ok=True)
    out = {}
    for name, pipe in QUERIES.items():
        rows = list(db.flights.aggregate(pipe))
        out[name] = rows
        print(f"== {name}")
        print(pd.DataFrame(rows).head(10).to_string(index=False), "\n")
    (OUT / "query_results.json").write_text(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    if a.mock:
        import mongomock
        client = mongomock.MongoClient()
    else:
        from pymongo import MongoClient
        client = MongoClient(a.uri)
    main(client["aviation"])

"""Extract -> transform -> load US airport delay statistics (BTS via CORGIS, 2003-2016) into MongoDB.

The source export had every field twice (nested + flattened copies left over from json_normalize),
carriers as one comma-separated string and the period as a "YYYY/MM" label. This step produces one clean
document per airport-month with typed fields, a real date, a carrier array and derived KPIs.
"""
from __future__ import annotations

import argparse
import calendar
import json
from datetime import datetime
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "airlines_2003_2016.json"
DELAY_CAUSES = ["Carrier", "Late Aircraft", "National Aviation System", "Security", "Weather"]
CAUSE_KEYS = {c: c.lower().replace(" ", "_") for c in DELAY_CAUSES}


def extract(path: Path = RAW) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.values()) if isinstance(data, dict) else data


def transform(rec: dict) -> dict:
    t, fl, nd, md = rec["Time"], rec["Flights"], rec["# of Delays"], rec["Minutes Delayed"]
    carriers = [c.strip() for c in rec["Carriers"]["Names"].split(",") if c.strip()]
    total_flights = int(fl["Total"])
    return {
        "_id": f'{rec["Airport"]["Code"]}-{t["Year"]}-{int(t["Month"]):02d}',
        "airport": {"code": rec["Airport"]["Code"], "name": rec["Airport"]["Name"],
                    "state": rec["Airport"]["Name"].split(":")[0].split(",")[-1].strip()},
        "period": {"date": datetime(int(t["Year"]), int(t["Month"]), 1),
                   "year": int(t["Year"]), "month": int(t["Month"]), "month_name": calendar.month_name[int(t["Month"])]},
        "carriers": carriers,
        "carrier_count": len(carriers),
        "flights": {"total": total_flights, "on_time": int(fl["On Time"]), "delayed": int(fl["Delayed"]),
                    "cancelled": int(fl["Cancelled"]), "diverted": int(fl["Diverted"])},
        "delays_by_cause": {CAUSE_KEYS[c]: int(nd[c]) for c in DELAY_CAUSES},
        "minutes_delayed": {**{CAUSE_KEYS[c]: int(md[c]) for c in DELAY_CAUSES}, "total": int(md["Total"])},
        "kpi": {
            "on_time_rate": round(fl["On Time"] / total_flights, 4) if total_flights else None,
            "cancel_rate": round(fl["Cancelled"] / total_flights, 4) if total_flights else None,
            "avg_delay_min": round(md["Total"] / fl["Delayed"], 2) if fl["Delayed"] else 0.0,
        },
    }


def clean(docs: list[dict]) -> list[dict]:
    """Clamp impossible negative counts to 0 and return a data-quality log of every fix."""
    issues = []
    for d in docs:
        for section in ("delays_by_cause", "minutes_delayed"):
            for k, v in d[section].items():
                if v < 0:
                    issues.append({"_id": d["_id"], "field": f"{section}.{k}", "original": v, "fixed": 0})
                    d[section][k] = 0
    return issues


def validate(docs: list[dict]) -> None:
    ids = [d["_id"] for d in docs]
    assert len(ids) == len(set(ids)), "duplicate airport-month records"
    for d in docs:
        f = d["flights"]
        assert f["on_time"] + f["delayed"] + f["cancelled"] + f["diverted"] == f["total"], d["_id"]
        assert all(v >= 0 for s in ("delays_by_cause", "minutes_delayed") for v in d[s].values()), d["_id"]


def load(docs: list[dict], db) -> int:
    col = db["flights"]
    col.drop()
    col.insert_many(docs)
    col.create_index([("airport.code", 1), ("period.date", 1)], unique=True)
    col.create_index("period.year")
    col.create_index("carriers")
    return col.count_documents({})


def run(db) -> int:
    docs = [transform(r) for r in extract()]
    issues = clean(docs)
    validate(docs)
    if issues:
        db["data_quality_log"].drop()
        db["data_quality_log"].insert_many([dict(i) for i in issues])
        print(f"data quality: fixed {len(issues)} negative values -> see aviation.data_quality_log")
    return load(docs, db)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uri", default="mongodb://localhost:27017")
    ap.add_argument("--db", default="aviation")
    ap.add_argument("--mock", action="store_true", help="use in-memory mongomock instead of a server")
    a = ap.parse_args()
    if a.mock:
        import mongomock
        client = mongomock.MongoClient()
    else:
        from pymongo import MongoClient
        client = MongoClient(a.uri)
    print(f"loaded {run(client[a.db])} documents into {a.db}.flights")

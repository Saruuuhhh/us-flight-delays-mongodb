import sys
from pathlib import Path

import mongomock
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etl  # noqa: E402
import pipelines as q  # noqa: E402


@pytest.fixture(scope="module")
def db():
    d = mongomock.MongoClient()["aviation"]
    etl.run(d)
    return d


def test_transform_shapes():
    doc = etl.transform(etl.extract()[0])
    assert doc["_id"] == "ATL-2003-06"
    assert isinstance(doc["carriers"], list) and len(doc["carriers"]) == doc["carrier_count"] == 11
    assert set(doc["delays_by_cause"]) == set(q.CAUSES)


def test_load_count(db):
    assert db.flights.count_documents({}) == len(etl.extract())


def test_q2_matches_python(db):
    raw = [r for r in etl.extract() if r["Time"]["Label"] == "2003/06"]
    got = list(db.flights.aggregate(q.total_delays_in_month(2003, 6)))[0]
    assert got["delayed_flights"] == sum(r["Flights"]["Delayed"] for r in raw)


def test_q3_causes_match_python(db):
    raw = [r for r in etl.extract() if r["Time"]["Label"] == "2003/06"]
    got = list(db.flights.aggregate(q.delay_causes_in_month(2003, 6)))[0]
    assert got["weather"] == sum(r["# of Delays"]["Weather"] for r in raw)


def test_q1_counts_airports_not_strings(db):
    rows = list(db.flights.aggregate(q.airports_per_airline()))
    assert len(rows) > 10 and all(1 <= r["airport_count"] <= 29 for r in rows)


def test_negative_source_values_are_logged(db):
    log = list(db.data_quality_log.find({}, {"_id": 1, "field": 1}))
    assert {(r["_id"], r["field"]) for r in log} == {
        ("TPA-2003-09", "delays_by_cause.security"), ("MIA-2008-09", "delays_by_cause.security")}

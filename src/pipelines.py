"""Analytical aggregation pipelines (same logic as queries/aggregations.mongodb.js)."""

CAUSES = ["carrier", "late_aircraft", "national_aviation_system", "security", "weather"]


def airports_per_airline():
    """Q1. Each airline and the number of distinct airports it operates at."""
    return [
        {"$unwind": "$carriers"},
        {"$group": {"_id": "$carriers", "airports": {"$addToSet": "$airport.code"}}},
        {"$project": {"_id": 0, "airline": "$_id", "airport_count": {"$size": "$airports"}}},
        {"$sort": {"airport_count": -1, "airline": 1}},
    ]


def total_delays_in_month(year: int, month: int):
    """Q2. Total delayed flights across all airports in one month."""
    return [
        {"$match": {"period.year": year, "period.month": month}},
        {"$group": {"_id": None, "delayed_flights": {"$sum": "$flights.delayed"},
                    "total_flights": {"$sum": "$flights.total"}}},
        {"$project": {"_id": 0, "delayed_flights": 1, "total_flights": 1}},
    ]


def delay_causes_in_month(year: int, month: int):
    """Q3. Delays broken down by cause in one month."""
    return [
        {"$match": {"period.year": year, "period.month": month}},
        {"$group": {"_id": None, **{c: {"$sum": f"$delays_by_cause.{c}"} for c in CAUSES}}},
        {"$project": {"_id": 0}},
    ]


def avg_cancelled_per_airport(month: int):
    """Q4. Average cancelled flights per airport in a calendar month, by year."""
    return [
        {"$match": {"period.month": month}},
        {"$group": {"_id": "$period.year", "avg_cancelled": {"$avg": "$flights.cancelled"}}},
        {"$project": {"_id": 0, "year": "$_id", "avg_cancelled": "$avg_cancelled"}},
        {"$sort": {"year": 1}},
    ]


def most_weather_affected(limit: int = 5):
    """Q5. Airport-months with the most weather delays."""
    return [
        {"$project": {"_id": 0, "airport": "$airport.code", "year": "$period.year",
                      "month": "$period.month_name", "weather_delays": "$delays_by_cause.weather"}},
        {"$sort": {"weather_delays": -1}},
        {"$limit": limit},
    ]


def airport_on_time_ranking(year: int):
    """Q6. Airports ranked by on-time rate for a year (flight-weighted)."""
    return [
        {"$match": {"period.year": year}},
        {"$group": {"_id": "$airport.code", "on_time": {"$sum": "$flights.on_time"},
                    "total": {"$sum": "$flights.total"}}},
        {"$project": {"_id": 0, "airport": "$_id", "flights": "$total",
                      "on_time_rate": {"$divide": ["$on_time", "$total"]}}},
        {"$sort": {"on_time_rate": -1}},
    ]


def yearly_trend():
    """Q7. Network-wide yearly on-time and cancellation rates."""
    return [
        {"$group": {"_id": "$period.year", "total": {"$sum": "$flights.total"},
                    "on_time": {"$sum": "$flights.on_time"}, "cancelled": {"$sum": "$flights.cancelled"},
                    "minutes": {"$sum": "$minutes_delayed.total"}, "delayed": {"$sum": "$flights.delayed"}}},
        {"$project": {"_id": 0, "year": "$_id", "flights": "$total",
                      "on_time_rate": {"$divide": ["$on_time", "$total"]},
                      "cancel_rate": {"$divide": ["$cancelled", "$total"]},
                      "avg_delay_min": {"$divide": ["$minutes", "$delayed"]}}},
        {"$sort": {"year": 1}},
    ]

// Run in mongosh after loading:  mongosh aviation queries/aggregations.mongodb.js
// Collection: aviation.flights  (one document per airport per month, built by src/etl.py)

// Q1. Each airline and the number of distinct airports it operates at
printjson(db.flights.aggregate([
  { $unwind: "$carriers" },
  { $group: { _id: "$carriers", airports: { $addToSet: "$airport.code" } } },
  { $project: { _id: 0, airline: "$_id", airport_count: { $size: "$airports" } } },
  { $sort: { airport_count: -1, airline: 1 } }
]).toArray());

// Q2. Total delayed flights in a given month
const year = 2003, month = 6;
printjson(db.flights.aggregate([
  { $match: { "period.year": year, "period.month": month } },
  { $group: { _id: null, delayed_flights: { $sum: "$flights.delayed" }, total_flights: { $sum: "$flights.total" } } },
  { $project: { _id: 0 } }
]).toArray());

// Q3. Delays by cause in a given month
printjson(db.flights.aggregate([
  { $match: { "period.year": year, "period.month": month } },
  { $group: {
      _id: null,
      carrier: { $sum: "$delays_by_cause.carrier" },
      late_aircraft: { $sum: "$delays_by_cause.late_aircraft" },
      national_aviation_system: { $sum: "$delays_by_cause.national_aviation_system" },
      security: { $sum: "$delays_by_cause.security" },
      weather: { $sum: "$delays_by_cause.weather" } } },
  { $project: { _id: 0 } }
]).toArray());

// Q4. Average cancelled flights per airport in June, by year
printjson(db.flights.aggregate([
  { $match: { "period.month": 6 } },
  { $group: { _id: "$period.year", avg_cancelled: { $avg: "$flights.cancelled" } } },
  { $project: { _id: 0, year: "$_id", avg_cancelled: "$avg_cancelled" } },
  { $sort: { year: 1 } }
]).toArray());

// Q5. Airport-months with the most weather delays
printjson(db.flights.aggregate([
  { $project: { _id: 0, airport: "$airport.code", year: "$period.year", month: "$period.month_name",
                weather_delays: "$delays_by_cause.weather" } },
  { $sort: { weather_delays: -1 } },
  { $limit: 5 }
]).toArray());

// Q6. Airports ranked by on-time rate in 2015
printjson(db.flights.aggregate([
  { $match: { "period.year": 2015 } },
  { $group: { _id: "$airport.code", on_time: { $sum: "$flights.on_time" }, total: { $sum: "$flights.total" } } },
  { $project: { _id: 0, airport: "$_id", flights: "$total",
                on_time_rate: { $divide: ["$on_time", "$total"] } } },
  { $sort: { on_time_rate: -1 } }
]).toArray());

// Q7. Network-wide yearly trend
printjson(db.flights.aggregate([
  { $group: { _id: "$period.year", total: { $sum: "$flights.total" }, on_time: { $sum: "$flights.on_time" },
              cancelled: { $sum: "$flights.cancelled" }, minutes: { $sum: "$minutes_delayed.total" },
              delayed: { $sum: "$flights.delayed" } } },
  { $project: { _id: 0, year: "$_id", flights: "$total",
                on_time_rate: { $divide: ["$on_time", "$total"] },
                cancel_rate: { $divide: ["$cancelled", "$total"] },
                avg_delay_min: { $divide: ["$minutes", "$delayed"] } } },
  { $sort: { year: 1 } }
]).toArray());

"""
TripReal — Real Travel Cost Comparison Web App
Flask application with all routes and API endpoints.
"""

import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash

app = Flask(__name__)
app.secret_key = "tripreal-capstone-2025"

DB_PATH = "travel.db"

REGIONS_ORDER = ["Asia", "Europe", "Americas", "Middle East & Africa", "Oceania"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_all_cities():
    db = get_db()
    cities = db.execute(
        "SELECT c.*, e.rate_per_usd FROM cities c "
        "JOIN exchange_rates e ON c.currency = e.currency "
        "ORDER BY c.region, c.city"
    ).fetchall()
    db.close()
    return [dict(c) for c in cities]


def get_cities_by_region():
    cities = get_all_cities()
    regions = {}
    for c in cities:
        r = c["region"]
        if r not in regions:
            regions[r] = []
        regions[r].append(c)
    # Return in defined order
    return [(r, regions.get(r, [])) for r in REGIONS_ORDER if r in regions]


def get_city(city_name):
    db = get_db()
    city = db.execute(
        "SELECT c.*, e.rate_per_usd FROM cities c "
        "JOIN exchange_rates e ON c.currency = e.currency "
        "WHERE c.city = ?",
        (city_name,),
    ).fetchone()
    db.close()
    return dict(city) if city else None



def get_transport_details(city_name):
    db = get_db()
    details = db.execute(
        "SELECT * FROM transport_details WHERE city = ? ORDER BY price_usd",
        (city_name,),
    ).fetchall()
    db.close()
    return [dict(d) for d in details]


def get_flight_price(origin, destination):
    db = get_db()
    route = db.execute(
        "SELECT avg_price_usd FROM flight_routes WHERE origin = ? AND destination = ?",
        (origin, destination),
    ).fetchone()
    db.close()
    return route["avg_price_usd"] if route else None


def get_city_indices(city_name):
    db = get_db()
    indices = db.execute("SELECT * FROM city_indices WHERE city = ?", (city_name,)).fetchone()
    db.close()
    return dict(indices) if indices else None


def get_taxi_fares(city_name):
    db = get_db()
    fares = db.execute("SELECT * FROM taxi_fares WHERE city = ?", (city_name,)).fetchone()
    db.close()
    return dict(fares) if fares else None


def get_origin_cities():
    db = get_db()
    origins = db.execute(
        "SELECT DISTINCT origin FROM flight_routes ORDER BY origin"
    ).fetchall()
    db.close()
    return [r["origin"] for r in origins]


def calc_total(city, days=7, flight_override=None):
    flight = flight_override if flight_override is not None else city["avg_flight_usd"]
    return (
        flight
        + city["avg_hotel_per_night_usd"] * days
        + city["avg_transport_per_day_usd"] * days
        + city["avg_food_per_day_usd"] * days
    )


# ── Routes ────────────────────────────────────────────────────────────────────


@app.route("/")
def index():
    regions = get_cities_by_region()
    all_cities = get_all_cities()
    # Load all indices for badge display
    db = get_db()
    all_indices = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_indices").fetchall()}
    db.close()
    for c in all_cities:
        c["total_7"] = calc_total(c, 7)
        c["safety_index"] = all_indices.get(c["city"], {}).get("safety_index", 0)
    for region_name, region_cities in regions:
        for c in region_cities:
            c["total_7"] = calc_total(c, 7)
            c["safety_index"] = all_indices.get(c["city"], {}).get("safety_index", 0)
    return render_template("index.html", regions=regions, cities=all_cities)


@app.route("/compare")
def compare():
    cities = get_all_cities()
    regions = get_cities_by_region()
    days = request.args.get("days", 7, type=int)
    days = max(1, min(30, days))
    selected = request.args.getlist("cities")
    origin = request.args.get("origin", "")
    origin_cities = get_origin_cities()

    # Load safety indices for all cities
    db = get_db()
    all_indices = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_indices").fetchall()}
    db.close()

    for c in cities:
        # If user selected an origin, get route-specific flight price
        flight_price = None
        if origin and origin != c["city"]:
            flight_price = get_flight_price(origin, c["city"])
        c["flight_price"] = flight_price if flight_price is not None else c["avg_flight_usd"]
        c["total"] = calc_total(c, days, flight_override=c["flight_price"])
        c["hotel_total"] = c["avg_hotel_per_night_usd"] * days
        c["food_total"] = c["avg_food_per_day_usd"] * days
        c["transport_total"] = c["avg_transport_per_day_usd"] * days
        c["safety_index"] = all_indices.get(c["city"], {}).get("safety_index", 0)

    if selected:
        display = [c for c in cities if c["city"] in selected]
    else:
        display = [c for c in cities]

    # Remove origin city from display
    if origin:
        display = [c for c in display if c["city"] != origin]

    display.sort(key=lambda x: x["total"])

    cheapest = display[0] if display else None
    most_expensive = display[-1] if display else None
    savings = (most_expensive["total"] - cheapest["total"]) if cheapest and most_expensive and len(display) > 1 else 0

    return render_template(
        "compare.html",
        cities=cities,
        regions=regions,
        display=display,
        days=days,
        selected=selected,
        origin=origin,
        origin_cities=origin_cities,
        cheapest=cheapest,
        most_expensive=most_expensive,
        savings=savings,
    )


@app.route("/api/compare")
def api_compare():
    cities = get_all_cities()
    days = request.args.get("days", 7, type=int)
    days = max(1, min(30, days))
    selected = request.args.getlist("cities")
    origin = request.args.get("origin", "")

    results = []
    for c in cities:
        if selected and c["city"] not in selected:
            continue
        if origin and c["city"] == origin:
            continue
        flight_price = None
        if origin:
            flight_price = get_flight_price(origin, c["city"])
        flight = flight_price if flight_price is not None else c["avg_flight_usd"]
        results.append({
            "city": c["city"],
            "country": c["country"],
            "region": c["region"],
            "flight": flight,
            "hotel_total": c["avg_hotel_per_night_usd"] * days,
            "food_total": c["avg_food_per_day_usd"] * days,
            "transport_total": c["avg_transport_per_day_usd"] * days,
            "hotel_per_night": c["avg_hotel_per_night_usd"],
            "food_per_day": c["avg_food_per_day_usd"],
            "transport_per_day": c["avg_transport_per_day_usd"],
            "total": flight + c["avg_hotel_per_night_usd"] * days + c["avg_food_per_day_usd"] * days + c["avg_transport_per_day_usd"] * days,
        })

    results.sort(key=lambda x: x["total"])

    cheapest = results[0] if results else None
    most_expensive = results[-1] if results else None

    return jsonify({
        "cities": results,
        "days": days,
        "origin": origin,
        "cheapest": cheapest["city"] if cheapest else None,
        "most_expensive": most_expensive["city"] if most_expensive else None,
        "savings": (most_expensive["total"] - cheapest["total"]) if cheapest and most_expensive and len(results) > 1 else 0,
    })


@app.route("/city/<city_name>")
def city_detail(city_name):
    city = get_city(city_name)
    if not city:
        return "City not found", 404

    origin = request.args.get("origin", "")
    flight_price = None
    if origin:
        flight_price = get_flight_price(origin, city_name)

    city["flight_price"] = flight_price if flight_price is not None else city["avg_flight_usd"]
    city["flight_origin"] = origin if flight_price else None
    city["total_7"] = calc_total(city, 7, flight_override=city["flight_price"])
    city["hotel_total_7"] = city["avg_hotel_per_night_usd"] * 7
    city["food_total_7"] = city["avg_food_per_day_usd"] * 7
    city["transport_total_7"] = city["avg_transport_per_day_usd"] * 7

    transport_details = get_transport_details(city_name)
    origin_cities = get_origin_cities()
    indices = get_city_indices(city_name)
    taxi_fares = get_taxi_fares(city_name)

    return render_template(
        "city.html",
        city=city,
        transport_details=transport_details,
        origin_cities=origin_cities,
        origin=origin,
        indices=indices,
        taxi_fares=taxi_fares,
    )


@app.route("/submit", methods=["GET", "POST"])
def submit():
    cities = get_all_cities()

    if request.method == "POST":
        city = request.form.get("city", "").strip()
        if not city or city not in [c["city"] for c in cities]:
            flash("Please select a valid city.", "error")
            return render_template("submit.html", cities=cities)

        def parse_float(field):
            val = request.form.get(field, "").strip()
            if not val:
                return None
            return float(val)

        try:
            fields = {
                "hotel_per_night_usd": parse_float("hotel"),
                "hostel_per_night_usd": parse_float("hostel"),
                "airbnb_per_night_usd": parse_float("airbnb"),
                "cheap_meal_usd": parse_float("cheap_meal"),
                "restaurant_meal_two_usd": parse_float("restaurant_meal"),
                "street_food_usd": parse_float("street_food"),
                "coffee_usd": parse_float("coffee"),
                "beer_usd": parse_float("beer"),
                "water_bottle_usd": parse_float("water"),
                "bus_ticket_usd": parse_float("bus_ticket"),
                "taxi_start_usd": parse_float("taxi_start"),
                "taxi_per_km_usd": parse_float("taxi_km"),
                "grab_ride_usd": parse_float("grab_ride"),
                "transport_per_day_usd": parse_float("transport_daily"),
                "sim_card_week_usd": parse_float("sim_card"),
                "laundry_usd": parse_float("laundry"),
                "attraction_entry_usd": parse_float("attraction"),
            }
        except (ValueError, TypeError):
            flash("Please enter valid numbers.", "error")
            return render_template("submit.html", cities=cities)

        # At least one field must be filled
        filled = {k: v for k, v in fields.items() if v is not None}
        if not filled:
            flash("Please fill in at least one cost field.", "error")
            return render_template("submit.html", cities=cities)

        cols = ["city"] + list(fields.keys())
        vals = [city] + list(fields.values())
        placeholders = ",".join(["?"] * len(cols))
        col_names = ",".join(cols)

        db = get_db()
        db.execute(f"INSERT INTO user_submissions ({col_names}) VALUES ({placeholders})", vals)
        db.commit()
        db.close()

        flash(f"Thanks! Your costs for {city} have been added ({len(filled)} fields).", "success")
        return redirect(url_for("submit"))

    # Get recent submissions
    db = get_db()
    recent = db.execute(
        "SELECT * FROM user_submissions ORDER BY id DESC LIMIT 5"
    ).fetchall()
    db.close()

    return render_template("submit.html", cities=cities, recent=[dict(r) for r in recent])


@app.route("/about")
def about():
    db = get_db()
    total_submissions = db.execute("SELECT COUNT(*) FROM user_submissions").fetchone()[0]
    total_cities = db.execute("SELECT COUNT(*) FROM cities").fetchone()[0]
    total_routes = db.execute("SELECT COUNT(*) FROM flight_routes").fetchone()[0]
    total_transport = db.execute("SELECT COUNT(*) FROM transport_details").fetchone()[0]
    db.close()
    return render_template(
        "about.html",
        total_submissions=total_submissions,
        total_cities=total_cities,
        total_routes=total_routes,
        total_transport=total_transport,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)

"""
TripReal — Real Travel Cost Comparison Web App
Flask application with all routes and API endpoints.
"""

import sqlite3
import os
import time
import math
import re
import json
import requests
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash

app = Flask(__name__)
app.secret_key = "tripreal-capstone-2025"

DB_PATH = "travel.db"

REGIONS_ORDER = ["Asia", "Europe", "Americas", "Middle East & Africa", "Oceania"]

# ── Amadeus API helpers ────────────────────────────────────────────────────────

_amadeus_token = {"value": None, "expires_at": 0}
_flight_cache = {}  # key: (origin, dest, date) → (timestamp, data)
FLIGHT_CACHE_TTL = 1800  # 30 minutes


def get_amadeus_token():
    client_id = os.environ.get("AMADEUS_CLIENT_ID")
    client_secret = os.environ.get("AMADEUS_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    if _amadeus_token["value"] and time.time() < _amadeus_token["expires_at"]:
        return _amadeus_token["value"]
    try:
        resp = requests.post(
            "https://test.api.amadeus.com/v1/security/oauth2/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        _amadeus_token["value"] = data["access_token"]
        _amadeus_token["expires_at"] = time.time() + data.get("expires_in", 1799) - 60
        return _amadeus_token["value"]
    except Exception:
        return None


def search_amadeus_flights(origin_iata, dest_iata, date_str):
    cache_key = (origin_iata, dest_iata, date_str)
    if cache_key in _flight_cache:
        ts, cached = _flight_cache[cache_key]
        if time.time() - ts < FLIGHT_CACHE_TTL:
            return cached

    token = get_amadeus_token()
    if not token:
        return None

    try:
        resp = requests.get(
            "https://test.api.amadeus.com/v2/shopping/flight-offers",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "originLocationCode": origin_iata,
                "destinationLocationCode": dest_iata,
                "departureDate": date_str,
                "adults": 1,
                "max": 5,
                "currencyCode": "USD",
            },
            timeout=15,
        )
        resp.raise_for_status()
        raw = resp.json().get("data", [])
        results = []
        for offer in raw:
            price = float(offer["price"]["grandTotal"])
            itins = offer.get("itineraries", [])
            if not itins:
                continue
            segments = itins[0].get("segments", [])
            stops = len(segments) - 1
            duration = itins[0].get("duration", "")
            dep = segments[0]["departure"]["at"]
            arr = segments[-1]["arrival"]["at"]
            airline_code = segments[0]["carrierCode"]
            results.append({
                "airline": airline_code,
                "price_usd": round(price, 2),
                "stops": stops,
                "duration": duration.replace("PT", "").replace("H", "h ").replace("M", "m").strip(),
                "departure": dep,
                "arrival": arr,
            })
        _flight_cache[cache_key] = (time.time(), results)
        return results
    except Exception:
        _flight_cache[cache_key] = (time.time(), None)
        return None


# ── Trip.com flight scraper ────────────────────────────────────────────────────

_TRIP_SESSION = None
_TRIP_SESSION_TIME = 0
TRIP_SESSION_TTL = 3600  # refresh session every hour


def _get_trip_session():
    global _TRIP_SESSION, _TRIP_SESSION_TIME
    if _TRIP_SESSION and time.time() - _TRIP_SESSION_TIME < TRIP_SESSION_TTL:
        return _TRIP_SESSION
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    })
    try:
        s.get("https://us.trip.com/flights/", timeout=10)
    except Exception:
        pass
    _TRIP_SESSION = s
    _TRIP_SESSION_TIME = time.time()
    return s


def scrape_trip_com(origin_iata, dest_iata, date_str):
    """Scrape one-way flight prices from Trip.com. Returns list of results or None."""
    cache_key = ("trip", origin_iata, dest_iata, date_str)
    if cache_key in _flight_cache:
        ts, data = _flight_cache[cache_key]
        if time.time() - ts < FLIGHT_CACHE_TTL:
            return data

    session = _get_trip_session()
    url = "https://us.trip.com/flights/show"
    params = {
        "tripType": "ow",
        "dcity": origin_iata,
        "acity": dest_iata,
        "ddate": date_str,
        "adult": 1,
        "child": 0,
        "infant": 0,
        "cabin": "economy",
        "curr": "USD",
    }
    try:
        resp = session.get(url, params=params, timeout=20, allow_redirects=True)
        html = resp.text

        # Strategy 1: window.__INIT_DATA__ embedded JSON
        m = re.search(r'window\.__INIT_DATA__\s*=\s*(\{.+?\});\s*(?:window|</script>)', html, re.DOTALL)
        if m:
            try:
                init = json.loads(m.group(1))
                flights = _parse_trip_init(init, origin_iata, dest_iata)
                if flights:
                    _flight_cache[cache_key] = (time.time(), flights)
                    return flights
            except Exception:
                pass

        # Strategy 2: cheapestPrice in embedded JSON blobs
        m2 = re.search(r'"cheapestPrice"\s*:\s*(\d+(?:\.\d+)?)', html)
        if m2:
            price = float(m2.group(1))
            if 30 <= price <= 15000:
                result = [{
                    "airline": "Trip.com",
                    "price_usd": round(price),
                    "stops": -1,   # -1 = unknown
                    "duration": "",
                    "source": "trip.com",
                }]
                _flight_cache[cache_key] = (time.time(), result)
                return result

        # Strategy 3: look for any USD price in the page JSON blobs
        prices_found = re.findall(r'"(?:price|totalFare|lowestPrice)"\s*:\s*(\d+(?:\.\d+)?)', html)
        candidates = [float(p) for p in prices_found if 30 <= float(p) <= 15000]
        if candidates:
            price = min(candidates)
            result = [{
                "airline": "Trip.com",
                "price_usd": round(price),
                "stops": -1,
                "duration": "",
                "source": "trip.com",
            }]
            _flight_cache[cache_key] = (time.time(), result)
            return result

    except Exception:
        pass

    _flight_cache[cache_key] = (time.time(), None)
    return None


def _parse_trip_init(data, origin_iata, dest_iata):
    """Walk trip.com's __INIT_DATA__ structure to extract flight list."""
    results = []
    try:
        flight_list = (
            data.get("flightData", {}).get("flightList")
            or data.get("data", {}).get("flightList")
            or data.get("flightList")
            or []
        )
        for f in flight_list[:5]:
            price = f.get("price") or f.get("totalFare") or f.get("cheapestPrice")
            if not price:
                continue
            stops = f.get("stopCount", f.get("stops", 0))
            duration = f.get("duration", f.get("flightDuration", ""))
            airline = f.get("airlineName", f.get("airline", f.get("carrierCode", "Trip.com")))
            if isinstance(duration, int):
                h, m = divmod(duration, 60)
                duration = f"{h}h {m}m" if m else f"{h}h"
            results.append({
                "airline": airline,
                "price_usd": round(float(price)),
                "stops": stops,
                "duration": str(duration),
                "source": "trip.com",
            })
    except Exception:
        pass
    return results or None


# ── Groq LLM integration ───────────────────────────────────────────────────────

def ask_groq(question, city_rows):
    """Call Groq API with travel context. Returns answer string or None."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None

    ctx_lines = []
    for row in city_rows:
        if not row:
            continue
        city = row.get("city", "")
        ctx_lines.append(
            f"- {city}: hotel ${row.get('avg_hotel_per_night_usd','?')}/night, "
            f"food ${row.get('avg_food_per_day_usd','?')}/day, "
            f"transport ${row.get('avg_transport_per_day_usd','?')}/day, "
            f"avg flight ${row.get('avg_flight_usd','?')}, "
            f"currency {row.get('currency','?')} ({row.get('rate_per_usd','?')}/USD)"
        )
    context = "\n".join(ctx_lines) if ctx_lines else "No specific city data loaded."

    system_prompt = (
        "You are TripReal, a friendly travel cost assistant. "
        "Answer travel questions concisely using the data below when relevant. "
        "Use markdown bold for numbers. Keep replies under 200 words. "
        "If asked about flights, mention that prices vary and to check Trip.com for live fares.\n\n"
        f"City cost data:\n{context}"
    )

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
                "max_tokens": 400,
                "temperature": 0.4,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return None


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


def get_city_prices(city_name):
    db = get_db()
    prices = db.execute("SELECT * FROM city_prices WHERE city = ?", (city_name,)).fetchone()
    db.close()
    return dict(prices) if prices else None


def get_city_visa(city_name):
    db = get_db()
    visa = db.execute("SELECT * FROM city_visa WHERE city = ?", (city_name,)).fetchone()
    db.close()
    return dict(visa) if visa else None


def get_all_city_prices():
    db = get_db()
    rows = db.execute("SELECT * FROM city_prices").fetchall()
    db.close()
    return {r["city"]: dict(r) for r in rows}


def get_all_visa():
    db = get_db()
    rows = db.execute("SELECT * FROM city_visa").fetchall()
    db.close()
    return {r["city"]: dict(r) for r in rows}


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


def get_iata_code(city_name):
    db = get_db()
    row = db.execute("SELECT iata_code FROM iata_codes WHERE city = ?", (city_name,)).fetchone()
    db.close()
    return row["iata_code"] if row else None


def get_activities(city_name):
    db = get_db()
    rows = db.execute(
        "SELECT * FROM city_activities WHERE city = ? ORDER BY category, cost_usd",
        (city_name,),
    ).fetchall()
    db.close()
    return [dict(r) for r in rows]


def calc_total(city, days=7, flight_override=None):
    flight = flight_override if flight_override is not None else city["avg_flight_usd"]
    return (
        flight
        + city["avg_hotel_per_night_usd"] * days
        + city["avg_transport_per_day_usd"] * days
        + city["avg_food_per_day_usd"] * days
    )


# ── Supabase integration ───────────────────────────────────────────────────────

def send_to_supabase(record: dict):
    """Insert a submission row into Supabase. Returns (ok, message)."""
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_KEY", "")
    if not url or not key:
        return False, "SUPABASE_URL or SUPABASE_KEY not set"
    try:
        resp = requests.post(
            f"{url}/rest/v1/user_submissions",
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            json=record,
            timeout=8,
        )
        if resp.status_code in (200, 201):
            return True, "ok"
        return False, f"HTTP {resp.status_code}: {resp.text}"
    except Exception as e:
        return False, str(e)


# ── Q&A Engine ────────────────────────────────────────────────────────────────

CITY_COORDS = {
    "Amsterdam": (52.37, 4.90), "Auckland": (-36.85, 174.76), "Bali": (-8.34, 115.09),
    "Bangkok": (13.75, 100.52), "Barcelona": (41.39, 2.15), "Berlin": (52.52, 13.41),
    "Bogota": (4.71, -74.07), "Buenos Aires": (-34.60, -58.38), "Cairo": (30.04, 31.24),
    "Cancun": (21.17, -86.85), "Cape Town": (-33.93, 18.42), "Dubai": (25.20, 55.27),
    "Ho Chi Minh City": (10.82, 106.63), "Istanbul": (41.01, 28.95),
    "Kuala Lumpur": (3.14, 101.69), "Lima": (-12.05, -77.04), "London": (51.51, -0.13),
    "Los Angeles": (34.05, -118.24), "Marrakech": (31.63, -8.01),
    "Mexico City": (19.43, -99.13), "Mumbai": (19.08, 72.88), "New York": (40.71, -74.01),
    "Paris": (48.86, 2.35), "Prague": (50.08, 14.44), "Rome": (41.90, 12.50),
    "Seoul": (37.57, 126.98), "Shanghai": (31.23, 121.47), "Singapore": (1.35, 103.82),
    "Sydney": (-33.87, 151.21), "Taipei": (25.04, 121.56), "Tokyo": (35.68, 139.69),
    "Toronto": (43.65, -79.38), "Ulaanbaatar": (47.92, 106.92),
    # New cities (27 additions to reach 60)
    "Beijing": (39.91, 116.39), "Hong Kong": (22.33, 114.17), "Osaka": (34.69, 135.50),
    "Hanoi": (21.03, 105.85), "Phuket": (7.88, 98.39), "Manila": (14.60, 120.98),
    "Jakarta": (-6.21, 106.85), "Male": (4.18, 73.51), "Vienna": (48.21, 16.37),
    "Lisbon": (38.72, -9.14), "Athens": (37.98, 23.73), "Budapest": (47.50, 19.04),
    "Stockholm": (59.33, 18.07), "Copenhagen": (55.68, 12.57), "Zurich": (47.38, 8.54),
    "Madrid": (40.42, -3.70), "Dublin": (53.33, -6.25), "Miami": (25.77, -80.19),
    "Chicago": (41.88, -87.63), "Vancouver": (49.25, -123.12),
    "Rio de Janeiro": (-22.91, -43.17), "Sao Paulo": (-23.55, -46.63),
    "Santiago": (-33.46, -70.65), "Doha": (25.29, 51.53), "Nairobi": (-1.29, 36.82),
    "Johannesburg": (-26.20, 28.04), "Melbourne": (-37.81, 144.96),
}

BEST_TIME = {
    "Bangkok": "Nov–Feb (cool & dry season). Avoid Apr–May (hottest) and Jun–Oct (monsoon).",
    "Tokyo": "Mar–May (cherry blossoms) or Oct–Nov (autumn foliage). Avoid Jul–Aug (hot & humid).",
    "Bali": "Apr–Oct (dry season). Jul–Aug is peak but busy. Nov–Mar is wet season.",
    "Singapore": "Year-round — no real seasons. Feb–Apr slightly drier. Avoid Nov–Jan (wet).",
    "Seoul": "Apr–May (spring blossoms) or Sep–Nov (autumn). Winters are very cold.",
    "London": "May–Sep for best weather. Jun–Aug is peak season. Shoulder months are cheaper.",
    "Paris": "Apr–Jun or Sep–Oct — mild weather, fewer crowds than Jul–Aug peak.",
    "Rome": "Apr–May or Sep–Oct. Jul–Aug is very hot and packed with tourists.",
    "Barcelona": "May–Jun or Sep–Oct. Jul–Aug is hot and overcrowded.",
    "Amsterdam": "Apr–May (tulip season) or Jun–Aug (warmest). Winters are grey and wet.",
    "Berlin": "May–Sep for outdoor events. Dec is magical for Christmas markets.",
    "Prague": "Apr–May or Sep–Oct. Dec is great for Christmas markets. Avoid Jul–Aug crowds.",
    "Dubai": "Nov–Mar (cool desert climate, 20–28°C). Jun–Sep is brutally hot (40°C+).",
    "Istanbul": "Apr–May or Sep–Oct. Jul–Aug is hot and very touristy.",
    "Cairo": "Oct–Apr (cooler). May–Sep is extreme heat (40°C+). Jan–Feb are ideal.",
    "Cape Town": "Nov–Feb (Southern Hemisphere summer). Jun–Aug is cool and wet.",
    "Sydney": "Sep–Nov or Mar–May (spring/autumn). Dec–Feb is peak summer — busy.",
    "Auckland": "Dec–Mar (summer). Jun–Aug is mild but wet.",
    "Mumbai": "Nov–Feb (dry, pleasant). Jun–Sep is monsoon. Mar–May is very hot.",
    "Tokyo": "Mar–May or Oct–Nov are the best times.",
    "Kuala Lumpur": "May–Jul or Dec–Jan (drier periods). It's warm year-round.",
    "Ho Chi Minh City": "Nov–Apr (dry season). May–Oct is monsoon season.",
    "Shanghai": "Apr–May or Sep–Oct. Jul–Aug is hot and humid.",
    "Taipei": "Sep–Nov or Mar–Apr. Jun–Sep has typhoon risk.",
    "Seoul": "Apr–May or Sep–Nov are most pleasant.",
    "New York": "Apr–Jun or Sep–Oct for mild weather. Dec is festive but cold.",
    "Los Angeles": "Mar–May or Sep–Nov — perfect weather year-round honestly.",
    "Toronto": "Jun–Aug (warm summer). Dec–Feb is freezing cold.",
    "Cancun": "Dec–Apr (dry season, calm seas). Jun–Oct is hurricane season.",
    "Lima": "Dec–Mar (summer, warmer). Jun–Oct is overcast but cooler.",
    "Bogota": "Dec–Mar or Jun–Aug (drier months). It's spring-like year-round at altitude.",
    "Buenos Aires": "Oct–Nov or Mar–Apr (spring/autumn). Jan–Feb is hot summer.",
    "Mexico City": "Nov–May (dry season). Jun–Oct has afternoon rains.",
    "Marrakech": "Mar–May or Sep–Nov. Jun–Aug is very hot (38°C+). Dec–Feb is cool.",
    "Ulaanbaatar": "Jun–Aug (summer, Naadam Festival in Jul). Winter is extreme (-30°C).",
    "Beijing": "Apr–May (mild spring, Great Wall is beautiful). Oct is stunning. Avoid Jul–Aug (hot & humid) and Jan–Feb (bitter cold).",
    "Hong Kong": "Oct–Dec (cool, dry, clear skies). Jan–Mar is coolest. Avoid May–Sep (typhoon season, high humidity).",
    "Osaka": "Mar–Apr (cherry blossoms) or Oct–Nov (autumn foliage). Jul–Aug is extremely hot and humid.",
    "Hanoi": "Oct–Apr (dry, cool). Tet (Jan/Feb) is culturally rich but busy. May–Sep is monsoon season.",
    "Phuket": "Nov–Apr (dry season, calm seas). May–Oct is monsoon — beaches can be rough and choppy.",
    "Manila": "Dec–Feb (coolest, driest). Mar–May is very hot. Jun–Nov is typhoon season.",
    "Jakarta": "May–Sep (dry season). Oct–Apr is wet season with daily afternoon downpours.",
    "Male": "Jan–Apr (dry season, best visibility for diving). May–Nov has more rain but fewer tourists.",
    "Vienna": "Apr–Oct for outdoor life. Dec is magical for Christmas markets. Jan–Feb is cold but atmospheric.",
    "Lisbon": "May–Jun or Sep–Oct — warm, not too crowded. Jul–Aug is peak and very hot inland.",
    "Athens": "Apr–Jun or Sep–Oct — perfect weather, manageable crowds. Jul–Aug is peak season (35°C+).",
    "Budapest": "Apr–May or Sep–Oct. Dec is beautiful with Christmas markets. Jan–Feb can be very cold.",
    "Stockholm": "Jun–Aug (long summer days, midnight sun). Dec for winter atmosphere and Christmas markets.",
    "Copenhagen": "May–Aug (best weather, Tivoli open). Jun–Jul has 17+ hours of daylight. Winter is grey.",
    "Zurich": "Jun–Aug (hiking, lake swimming). Dec–Feb for skiing in nearby Alps. Spring is beautiful.",
    "Madrid": "Apr–Jun or Sep–Oct. Jul–Aug can be extremely hot (40°C). Dec for festive atmosphere.",
    "Dublin": "May–Aug (warmest, longest days). Jun–Jul averages 18°C. Nov–Mar is cold and very wet.",
    "Miami": "Dec–Apr (dry, warm 24°C). Jun–Sep is hot, humid, and hurricane season.",
    "Chicago": "Jun–Sep (warm summer festivals). Mar–May is unpredictable. Dec–Feb is brutally cold.",
    "Vancouver": "Jun–Sep (warmest, driest). Feb–Apr for skiing in Whistler. Nov–Jan is mild but very rainy.",
    "Rio de Janeiro": "Apr–Oct (dry season, cooler 22–28°C). Carnival is Feb/Mar — amazing but very expensive.",
    "Sao Paulo": "Apr–Sep (dry season). Jun–Aug is mild at 18–22°C. Nov–Mar has heavy afternoon rains.",
    "Santiago": "Oct–Mar (Southern Hemisphere spring/summer). Jun–Aug is winter — Andes skiing nearby.",
    "Doha": "Nov–Mar (cool 15–25°C, perfect for outdoor life). Jun–Sep is brutally hot (45°C+).",
    "Nairobi": "Jun–Sep or Jan–Feb (dry seasons, best safari conditions). Apr–May and Oct–Nov are rainy.",
    "Johannesburg": "May–Sep (dry season, warm days, cold nights). Oct–Apr is rainy season with afternoon storms.",
    "Melbourne": "Mar–May or Sep–Nov (autumn/spring). Dec–Feb can have extreme heat. Winters are mild.",
}


def _haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi, dlam = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _flight_hours(origin, destination):
    c1, c2 = CITY_COORDS.get(origin), CITY_COORDS.get(destination)
    if not c1 or not c2:
        return None
    dist = _haversine_km(*c1, *c2)
    overhead = 1.0 if dist < 2500 else 1.5
    raw = dist / 850 + overhead
    # round to nearest 0.5h
    return round(raw * 2) / 2


def _extract_cities(q, all_cities):
    q_lower = q.lower()
    found = []
    positions = {}
    # sort by length desc so "Ho Chi Minh City" matches before "City"
    for city in sorted(all_cities, key=len, reverse=True):
        city_lower = city.lower()
        idx = q_lower.find(city_lower)
        if idx == -1 or city in found:
            continue
        # skip if this span overlaps a city already found (longer match wins)
        overlap = any(positions[c] <= idx < positions[c] + len(c) for c in found)
        if not overlap:
            found.append(city)
            positions[city] = idx
    # return in order of appearance in the text
    found.sort(key=lambda c: positions[c])
    return found


def _fmt_hours(h):
    if h is None:
        return "unknown"
    hrs = int(h)
    mins = int((h - hrs) * 60)
    return f"{hrs}h {mins}m" if mins else f"{hrs}h"


def answer_travel_question(question, origin_hint="", destination_hint=""):
    q = question.lower().strip()
    db = get_db()
    all_cities = [r["city"] for r in db.execute("SELECT city FROM cities ORDER BY city").fetchall()]
    mentioned = _extract_cities(q, all_cities)

    # Resolve origin / destination from hints + question
    origin = origin_hint if origin_hint in all_cities else (mentioned[0] if len(mentioned) >= 2 else "")
    if origin in all_cities:
        # pick the first mentioned city that isn't the origin
        dest = destination_hint if destination_hint in all_cities else next(
            (c for c in mentioned if c != origin), ""
        )
    else:
        dest = destination_hint if destination_hint in all_cities else (mentioned[-1] if mentioned else "")

    # ── helpers ──────────────────────────────────────────────────────────────
    def city_row(city):
        r = db.execute(
            "SELECT c.*, e.rate_per_usd FROM cities c JOIN exchange_rates e ON c.currency=e.currency WHERE c.city=?",
            (city,),
        ).fetchone()
        return dict(r) if r else None

    def visa_row(city):
        r = db.execute("SELECT * FROM city_visa WHERE city=?", (city,)).fetchone()
        return dict(r) if r else None

    def indices_row(city):
        r = db.execute("SELECT * FROM city_indices WHERE city=?", (city,)).fetchone()
        return dict(r) if r else None

    def prices_row(city):
        r = db.execute("SELECT * FROM city_prices WHERE city=?", (city,)).fetchone()
        return dict(r) if r else None

    def taxi_row(city):
        r = db.execute("SELECT * FROM taxi_fares WHERE city=?", (city,)).fetchone()
        return dict(r) if r else None

    def transport_rows(city):
        rows = db.execute(
            "SELECT * FROM transport_details WHERE city=? ORDER BY price_usd", (city,)
        ).fetchall()
        return [dict(r) for r in rows]

    def activities_rows(city):
        rows = db.execute(
            "SELECT * FROM city_activities WHERE city=? ORDER BY category", (city,)
        ).fetchall()
        return [dict(r) for r in rows]

    def flight_price(orig, dst):
        r = db.execute(
            "SELECT avg_price_usd FROM flight_routes WHERE origin=? AND destination=?",
            (orig, dst),
        ).fetchone()
        return r["avg_price_usd"] if r else None

    # ── Intent detection ─────────────────────────────────────────────────────
    # Use word-level matching to avoid substring false positives (e.g. 'do' in 'london')
    qw = set(re.findall(r"\b\w+\b", q))  # individual words

    def _w(*words):   # any of these whole words in query?
        return any(w in qw for w in words)

    def _p(*phrases): # any of these phrases (multi-word) in query?
        return any(p in q for p in phrases)

    is_flight    = _w("flight", "fly", "airfare", "ticket", "plane", "airline", "flights")
    is_direct    = _w("direct", "nonstop", "stop", "stops") or _p("non-stop")
    is_duration  = _w("hour", "hours", "long", "duration", "time") or _p("how long", "takes to", "take to")
    is_cheapest  = _w("cheap", "cheapest", "affordable", "save", "bargain") or _p("least expensive", "best deal")
    is_visa      = _w("visa", "passport", "entry", "allowed", "require")
    is_safety    = _w("safe", "safety", "crime", "danger", "dangerous", "solo", "woman", "women", "secure")
    is_food      = _w("food", "eat", "meal", "meals", "restaurant", "lunch", "dinner", "breakfast", "cuisine") or _p("street food", "cheap meal")
    is_hotel     = _w("hotel", "hostel", "accommodation", "sleep", "airbnb", "room", "rooms", "stay")
    is_transport = _w("transport", "bus", "train", "metro", "subway", "taxi", "grab", "uber", "commute") or _p("get around", "move around", "getting around")
    is_cost      = _w("cost", "spend", "price", "budget", "much", "expensive", "total") or _p("how much")
    is_compare   = _w("cheaper", "expensive", "compare", "vs", "versus", "between") or _p("which is", "better value", "more expensive")
    is_activities= _w("see", "visit", "attraction", "activity", "activities", "sightsee", "tourist") or _p("things to do", "what to do", "what can i do")
    is_best_time = _w("season", "month", "climate") or _p("best time", "when to visit", "when should i", "when to go")
    is_currency  = _w("currency", "money", "exchange", "baht", "yen", "euro", "dollar", "convert", "peso", "yuan", "won", "dirham")
    is_budget_finder = (_p("where can i go", "where should i go", "which city", "suggest", "recommend") or
                        (_p("where") and is_cheapest)) and (is_cheapest or bool(re.search(r"\$\d+", q)))
    is_packing   = _w("pack", "bring", "wear", "clothes", "bag", "packing", "luggage")

    suggestions = []
    answer_parts = []

    # ── 0. Budget destination finder ─────────────────────────────────────────
    if is_budget_finder:
        budget_match = re.search(r'\$?(\d{3,5})', q)
        budget = int(budget_match.group(1)) if budget_match else 1500
        rows = db.execute(
            "SELECT c.city, c.country, c.avg_flight_usd, c.avg_hotel_per_night_usd, c.avg_food_per_day_usd, c.avg_transport_per_day_usd "
            "FROM cities c ORDER BY c.avg_flight_usd + c.avg_hotel_per_night_usd*7 + c.avg_food_per_day_usd*7 + c.avg_transport_per_day_usd*7"
        ).fetchall()
        matches = []
        for r in rows:
            total = r["avg_flight_usd"] + r["avg_hotel_per_night_usd"] * 7 + r["avg_food_per_day_usd"] * 7 + r["avg_transport_per_day_usd"] * 7
            if total <= budget:
                matches.append((r["city"], r["country"], int(total)))
        db.close()
        if matches:
            answer_parts.append(f"💡 With a ${budget:,} budget for a 7-night trip, here are your best options:\n")
            for city, country, total in matches[:6]:
                answer_parts.append(f"  📍 **{city}**, {country} — ~${total:,} total")
            answer_parts.append("\nThese include round-trip flights, hotel, food, and local transport.")
        else:
            answer_parts.append(f"Your ${budget:,} budget is quite tight for a 7-night international trip. Try increasing to $1,200+ for Southeast Asia options.")
        return {
            "answer": "\n".join(answer_parts),
            "suggestions": ["What's cheapest to eat in Bangkok?", "Is Thailand visa-free?", "How safe is Bangkok?"],
        }

    # ── 1. Flight duration ────────────────────────────────────────────────────
    if is_flight and is_duration and origin and dest:
        hours = _flight_hours(origin, dest)
        price = flight_price(origin, dest)
        iata_o = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", (origin,)).fetchone()
        iata_d = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", (dest,)).fetchone()
        code_o = iata_o["iata_code"] if iata_o else origin[:3].upper()
        code_d = iata_d["iata_code"] if iata_d else dest[:3].upper()
        db.close()
        if hours:
            direct_note = "🟢 Likely a **direct flight**" if hours <= 4 else ("🟡 Usually **1 stop**" if hours <= 10 else "🔴 Typically **1–2 stops**")
            answer_parts = [
                f"✈️ **{origin} ({code_o}) → {dest} ({code_d})**\n",
                f"  🕐 Estimated flight time: **{_fmt_hours(hours)}**",
                f"  {direct_note} (based on distance of ~{int(_haversine_km(*CITY_COORDS[origin], *CITY_COORDS[dest])):,} km)",
            ]
            if price:
                answer_parts.append(f"  💰 Average round-trip price: **${int(price):,}**")
            answer_parts.append(f"\n👉 Check live schedules on Rome2Rio for exact stops & times.")
            suggestions = [f"How much is a flight from {origin} to {dest}?", f"Do I need a visa for {dest}?", f"How much is a week in {dest}?"]
        else:
            answer_parts = ["Sorry, I don't have coordinate data for one of those cities."]
        return {"answer": "\n".join(answer_parts), "suggestions": suggestions,
                "rome2rio": f"https://www.rome2rio.com/s/{origin.replace(' ','-')}/{dest.replace(' ','-')}"}

    # ── 2. Direct flight? ─────────────────────────────────────────────────────
    if is_direct and origin and dest:
        hours = _flight_hours(origin, dest)
        price = flight_price(origin, dest)
        iata_o = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", (origin,)).fetchone()
        iata_d = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", (dest,)).fetchone()
        code_o = iata_o["iata_code"] if iata_o else ""
        code_d = iata_d["iata_code"] if iata_d else ""
        db.close()
        est_h = _fmt_hours(hours) if hours else "unknown"
        if hours and hours <= 4:
            verdict = f"✅ **Yes, direct flights exist** on this short-haul route (~{est_h})."
        elif hours and hours <= 8:
            verdict = f"🟡 **Direct flights are possible** but some routes require a stopover (~{est_h} direct)."
        else:
            verdict = f"🔴 **Likely requires 1 stop** — this is a long-haul route (~{est_h} with a connection)."
        answer_parts = [
            f"✈️ **{origin} → {dest}** {f'({code_o} → {code_d})' if code_o else ''}\n",
            verdict,
        ]
        if price:
            answer_parts.append(f"💰 Average round-trip: **${int(price):,}**")
        answer_parts.append("👉 For exact airline options and live prices, check Rome2Rio.")
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How long is the flight from {origin} to {dest}?", f"Cheapest way from {origin} to {dest}?"],
                "rome2rio": f"https://www.rome2rio.com/s/{origin.replace(' ','-')}/{dest.replace(' ','-')}"}

    # ── 3. Cheapest way to travel ─────────────────────────────────────────────
    if is_cheapest and (is_flight or "way" in q or "option" in q) and origin and dest:
        price = flight_price(origin, dest)
        hours = _flight_hours(origin, dest)
        db.close()
        answer_parts = [f"💡 **Cheapest ways from {origin} to {dest}:**\n"]
        if price:
            answer_parts.append(f"  ✈️ **Flight** — avg round-trip **${int(price):,}**{f' (~{_fmt_hours(hours)})' if hours else ''}")
        if hours and hours <= 3:
            answer_parts.append("  🚌 **Bus/Ferry** — for very close city pairs in SE Asia, overland can be $20–50 one-way")
            answer_parts.append("  🚂 **Train** — available for some Asian/European routes, often cheaper & scenic")
        answer_parts += [
            "\n💡 **Money-saving tips:**",
            "  • Book 6–8 weeks in advance for best airfare",
            "  • Travel Tue–Wed for cheaper flights",
            "  • Consider a budget airline (AirAsia, Ryanair, etc.)",
            "  • Check Rome2Rio for all transport modes & live prices",
        ]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How long is the flight?", f"Is it safe in {dest}?", f"How much is a week in {dest}?"],
                "rome2rio": f"https://www.rome2rio.com/s/{origin.replace(' ','-')}/{dest.replace(' ','-')}"}

    # ── 4. Flight price ───────────────────────────────────────────────────────
    if is_flight and is_cost and origin and dest:
        price = flight_price(origin, dest)
        hours = _flight_hours(origin, dest)
        db.close()
        if price:
            answer_parts = [
                f"✈️ **Flight: {origin} → {dest}**\n",
                f"  💰 Average round-trip: **${int(price):,}**",
                f"  🕐 Estimated flight time: **{_fmt_hours(hours)}**" if hours else "",
                "\n💡 Prices vary by season — book 6–8 weeks ahead for best deals.",
                "👉 Check Rome2Rio for live prices from multiple airlines.",
            ]
        else:
            city_data = city_row(dest)
            answer_parts = [
                f"I don't have a direct route price for {origin} → {dest}.",
                f"The global average flight to {dest} is ~**${int(city_data['avg_flight_usd']):,}**." if city_data else "",
            ]
        return {"answer": "\n".join(p for p in answer_parts if p),
                "suggestions": [f"How long is the flight to {dest}?", f"Is there a direct flight?", f"How much is a week in {dest}?"],
                "rome2rio": f"https://www.rome2rio.com/s/{origin.replace(' ','-')}/{dest.replace(' ','-')}" if origin else ""}

    # ── 5. Visa ───────────────────────────────────────────────────────────────
    if is_visa and dest:
        visa = visa_row(dest)
        db.close()
        if visa:
            status_map = {0: "✅ **Visa-Free**", 1: "📋 **eVisa / Pre-Authorization**", 2: "🔴 **Visa Required** (apply in advance)", 3: "🟡 **Visa on Arrival**"}
            status = status_map.get(visa["visa_required"], "❓ Check embassy")
            answer_parts = [
                f"📋 **Visa for {dest}:**\n",
                f"  Status: {status}",
            ]
            if visa["visa_cost_usd"] and visa["visa_cost_usd"] > 0:
                answer_parts.append(f"  💰 Cost: **${int(visa['visa_cost_usd'])}**")
            else:
                answer_parts.append("  💰 Cost: **Free**")
            if visa.get("visa_duration_days"):
                answer_parts.append(f"  📅 Maximum stay: **{visa['visa_duration_days']} days**")
            if visa.get("visa_notes"):
                answer_parts.append(f"  📝 Note: {visa['visa_notes']}")
            answer_parts.append("\n⚠️ Requirements vary by passport — always verify with the official embassy before travel.")
        else:
            answer_parts = [f"I don't have visa data for {dest}. Check the official embassy website."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {dest} safe?", f"How much is a week in {dest}?", f"Best time to visit {dest}?"]}

    # ── 6. Safety ─────────────────────────────────────────────────────────────
    if is_safety and dest:
        idx = indices_row(dest)
        db.close()
        if idx:
            s = idx["safety_index"]
            c = idx["crime_index"]
            rating = "🟢 **Very Safe**" if s >= 70 else ("🟡 **Moderately Safe**" if s >= 45 else "🔴 **Exercise Caution**")
            answer_parts = [
                f"🛡️ **Safety in {dest}:**\n",
                f"  Overall rating: {rating} (Safety Index: {int(s)}/100)",
                f"  Crime Index: {int(c)}/100 {'🟢 Low' if c <= 30 else ('🟡 Moderate' if c <= 55 else '🔴 High')}",
                f"  Healthcare: {int(idx['healthcare_index'])}/100",
            ]
            if "solo" in q or "woman" in q or "women" in q:
                solo_note = "Generally considered safe for solo travelers including women." if s >= 60 else "Exercise extra caution as a solo traveler — stay in well-lit areas, use app-based taxis."
                answer_parts.append(f"\n👤 **Solo travel:** {solo_note}")
            answer_parts += [
                "\n💡 **Universal tips:**",
                "  • Use Grab/Uber instead of hailing taxis",
                "  • Keep valuables in your hotel safe",
                "  • Register your trip with your country's embassy",
            ]
        else:
            answer_parts = [f"No safety index data for {dest}. Check travel advisories from your government."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Do I need a visa for {dest}?", f"Best time to visit {dest}?", f"How much is food in {dest}?"]}

    # ── 7. Best time to visit ─────────────────────────────────────────────────
    if is_best_time and dest:
        db.close()
        tip = BEST_TIME.get(dest, f"Check a travel blog for {dest}'s best seasons — climate varies widely.")
        answer_parts = [
            f"📅 **Best time to visit {dest}:**\n",
            f"  {tip}",
            "\n💡 Shoulder seasons (just before/after peak) give the best balance of weather & prices.",
        ]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {dest} safe?", f"Do I need a visa for {dest}?", f"What can I do in {dest}?"]}

    # ── 8. Food cost ──────────────────────────────────────────────────────────
    if is_food and dest:
        city = city_row(dest)
        prices = prices_row(dest)
        db.close()
        if city:
            answer_parts = [f"🍜 **Food costs in {dest}:**\n"]
            if prices:
                answer_parts += [
                    f"  🥢 Cheap restaurant meal: **${prices['meal_cheap']:.2f}**",
                    f"  🍽️ Street food / fast food: **${prices['meal_street']:.2f}**",
                    f"  🍸 Mid-range meal for 2: **${prices['meal_midrange']:.2f}**",
                    f"  ☕ Coffee: **${prices['coffee']:.2f}**",
                    f"  🍺 Local beer: **${prices['beer_local']:.2f}**",
                ]
            answer_parts.append(f"  📊 Average daily food spend: **${city['avg_food_per_day_usd']:.0f}/day**")
            if prices and prices.get("budget_day"):
                answer_parts.append(f"  💚 Budget traveler daily total (incl. transport): **${prices['budget_day']:.0f}/day**")
        else:
            answer_parts = [f"No food price data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How much is accommodation in {dest}?", f"What's the total budget for {dest}?", f"What can I do in {dest}?"]}

    # ── 9. Hotel / accommodation ──────────────────────────────────────────────
    if is_hotel and dest:
        city = city_row(dest)
        prices = prices_row(dest)
        db.close()
        if city:
            answer_parts = [f"🏨 **Accommodation in {dest}:**\n",
                            f"  Hotel (mid-range): **${int(city['avg_hotel_per_night_usd'])}/night**"]
            if prices:
                answer_parts += [
                    f"  🛏️ Hostel dorm: **${int(prices['hostel_dorm'])}/night**",
                    f"  🏠 Airbnb private room: **${int(prices['airbnb_private'])}/night**",
                ]
            answer_parts += [
                "\n💡 **Tips:**",
                "  • Book 3–4 weeks ahead on Booking.com or Hostelworld",
                "  • Stay near public transport hubs to save on daily transport",
                f"  • A hostel can save you ${int(city['avg_hotel_per_night_usd']) - (int(prices['hostel_dorm']) if prices else 0):,}/night vs a hotel",
            ]
        else:
            answer_parts = [f"No accommodation data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How much is food in {dest}?", f"How to get around {dest}?", f"What's the total budget for {dest}?"]}

    # ── 10. Local transport ───────────────────────────────────────────────────
    if is_transport and dest:
        transports = transport_rows(dest)
        taxi = taxi_row(dest)
        db.close()
        answer_parts = [f"🚌 **Getting around {dest}:**\n"]
        if transports:
            for t in transports[:6]:
                answer_parts.append(f"  • **{t['transport_type']}** — ${t['price_usd']:.2f} {t['price_unit']}: {t['description']}")
        if taxi:
            answer_parts.append(f"\n🚖 **Taxi fares:**")
            answer_parts.append(f"  Flag drop: ${taxi['start_fare_usd']:.2f} | Per km: ${taxi['per_km_usd']:.2f} | Airport→City: ${taxi['airport_to_center_usd']:.2f}")
        answer_parts.append("\n💡 Use Grab or local ride-hail apps for transparent pricing.")
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {dest} safe?", f"How much is food in {dest}?", f"What can I do in {dest}?"]}

    # ── 11. Currency (before generic cost so "how much is $50 in baht" doesn't hit budget) ──
    if is_currency and dest:
        city = city_row(dest)
        db.close()
        if city:
            rate = city["rate_per_usd"]
            amount_match = re.search(r'\$?(\d+)', q)
            usd = int(amount_match.group(1)) if amount_match else 100
            local = int(usd * rate)
            answer_parts = [
                f"💱 **Currency in {dest}:**\n",
                f"  Local currency: **{city['currency']}**",
                f"  Exchange rate: 1 USD = **{rate:,.1f} {city['currency']}**",
                f"  ${usd} USD = **{local:,} {city['currency']}**",
                "\n💡 Use a no-fee card (Wise, Revolut) or withdraw from ATMs on arrival for best rates.",
            ]
        else:
            answer_parts = [f"No currency data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How much is food in {dest}?", f"How much is a week in {dest}?"]}

    # ── 12. Total budget / cost ───────────────────────────────────────────────
    if is_cost and dest:
        city = city_row(dest)
        prices = prices_row(dest)
        days_match = re.search(r'(\d+)\s*(day|night|week)', q)
        days = int(days_match.group(1)) if days_match else 7
        if "week" in q:
            days = 7
        db.close()
        if city:
            total = city["avg_flight_usd"] + city["avg_hotel_per_night_usd"] * days + city["avg_food_per_day_usd"] * days + city["avg_transport_per_day_usd"] * days
            answer_parts = [
                f"💰 **{days}-night {dest} budget estimate:**\n",
                f"  ✈️ Round-trip flight: **${int(city['avg_flight_usd']):,}**",
                f"  🏨 Hotel ({days} nights × ${int(city['avg_hotel_per_night_usd'])}/night): **${int(city['avg_hotel_per_night_usd'] * days):,}**",
                f"  🍜 Food ({days} days × ${int(city['avg_food_per_day_usd'])}/day): **${int(city['avg_food_per_day_usd'] * days):,}**",
                f"  🚌 Transport ({days} days × ${int(city['avg_transport_per_day_usd'])}/day): **${int(city['avg_transport_per_day_usd'] * days):,}**",
                f"\n  📊 **Total: ~${int(total):,}**",
            ]
            if prices and prices.get("hostel_dorm"):
                budget_total = city["avg_flight_usd"] + prices["hostel_dorm"] * days + city["avg_food_per_day_usd"] * days + city["avg_transport_per_day_usd"] * days
                answer_parts.append(f"  💚 Budget option (hostel): ~**${int(budget_total):,}**")
            local = int(total * city["rate_per_usd"])
            answer_parts.append(f"  💱 In local currency: ~{local:,} {city['currency']}")
        else:
            answer_parts = [f"No cost data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {dest} safe?", f"What can I do in {dest}?", f"Best time to visit {dest}?"]}

    # ── 12. Comparison between two cities ────────────────────────────────────
    if is_compare and len(mentioned) >= 2:
        city1 = city_row(mentioned[0])
        city2 = city_row(mentioned[1])
        db.close()
        if city1 and city2:
            t1 = city1["avg_flight_usd"] + city1["avg_hotel_per_night_usd"] * 7 + city1["avg_food_per_day_usd"] * 7 + city1["avg_transport_per_day_usd"] * 7
            t2 = city2["avg_flight_usd"] + city2["avg_hotel_per_night_usd"] * 7 + city2["avg_food_per_day_usd"] * 7 + city2["avg_transport_per_day_usd"] * 7
            cheaper = mentioned[0] if t1 < t2 else mentioned[1]
            diff = abs(int(t1 - t2))
            answer_parts = [
                f"⚖️ **{mentioned[0]} vs {mentioned[1]} (7-night trip):**\n",
                f"  📍 {mentioned[0]}: ~**${int(t1):,}** total",
                f"    Flight ${int(city1['avg_flight_usd']):,} | Hotel ${int(city1['avg_hotel_per_night_usd'])}/night | Food ${int(city1['avg_food_per_day_usd'])}/day",
                f"  📍 {mentioned[1]}: ~**${int(t2):,}** total",
                f"    Flight ${int(city2['avg_flight_usd']):,} | Hotel ${int(city2['avg_hotel_per_night_usd'])}/night | Food ${int(city2['avg_food_per_day_usd'])}/day",
                f"\n✅ **{cheaper}** is cheaper by **${diff:,}** over 7 nights.",
            ]
        else:
            answer_parts = ["Couldn't find data for one of those cities."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {mentioned[0]} safe?", f"What can I do in {mentioned[1]}?", f"Do I need a visa?"]}

    # ── 13. Activities ────────────────────────────────────────────────────────
    if is_activities and dest:
        acts = activities_rows(dest)
        db.close()
        if acts:
            answer_parts = [f"🗺️ **Top things to do in {dest}:**\n"]
            for a in acts[:7]:
                cost_str = "Free" if a["cost_usd"] == 0 else f"${a['cost_usd']:.0f}"
                dur_str = f"~{a['duration_hours']:.0f}h" if a.get("duration_hours") else ""
                answer_parts.append(f"  {_cat_icon(a['category'])} **{a['name']}** — {cost_str} {dur_str}")
                answer_parts.append(f"    _{a['description']}_")
        else:
            answer_parts = [f"No activity data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How much does food cost in {dest}?", f"Is {dest} safe?", f"What's the daily budget for {dest}?"]}

    # ── 14. Currency ──────────────────────────────────────────────────────────
    if is_currency and dest:
        city = city_row(dest)
        db.close()
        if city:
            rate = city["rate_per_usd"]
            amount_match = re.search(r'\$?(\d+)', q)
            usd = int(amount_match.group(1)) if amount_match else 100
            local = int(usd * rate)
            answer_parts = [
                f"💱 **Currency in {dest}:**\n",
                f"  Local currency: **{city['currency']}**",
                f"  Exchange rate: 1 USD = **{rate:,.1f} {city['currency']}**",
                f"  ${usd} USD = **{local:,} {city['currency']}**",
                "\n💡 Use a no-fee card (Wise, Revolut) or withdraw from ATMs on arrival for best rates.",
            ]
        else:
            answer_parts = [f"No currency data for {dest}."]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"How much is food in {dest}?", f"How much is a week in {dest}?"]}

    # ── 15. Packing ───────────────────────────────────────────────────────────
    if is_packing and dest:
        city = city_row(dest)
        db.close()
        answer_parts = [f"🎒 **What to pack for {dest}:**\n"]
        if dest in ["Bali", "Bangkok", "Singapore", "Kuala Lumpur", "Ho Chi Minh City"]:
            answer_parts += ["  • Light, breathable clothes (it's hot & humid)", "  • Modest clothing for temple visits", "  • Reef-safe sunscreen", "  • Mosquito repellent", "  • Rain jacket (monsoon months)"]
        elif dest in ["Tokyo", "Seoul", "Shanghai", "Taipei", "Beijing"]:
            answer_parts += ["  • Layers — temperatures vary by season", "  • Comfortable walking shoes (you'll walk a lot)", "  • IC card / transit card for public transport", "  • Power adapter (Type A/B)"]
        elif dest in ["London", "Paris", "Amsterdam", "Berlin", "Prague", "Rome", "Barcelona"]:
            answer_parts += ["  • Layers for unpredictable weather", "  • Comfortable walking shoes", "  • Portable umbrella", "  • EU travel plug adapter", "  • European Health Insurance Card (if EU citizen)"]
        elif dest in ["Dubai", "Marrakech", "Cairo", "Istanbul"]:
            answer_parts += ["  • Modest clothing for religious sites", "  • Sunscreen & hat (intense sun)", "  • Light scarf (for mosques/temples)", "  • Hand sanitizer"]
        else:
            answer_parts += ["  • Weather-appropriate layers", "  • Good walking shoes", "  • Travel adapter for local plug type", "  • Copies of all documents (passport, visa, insurance)"]
        answer_parts += ["\n🌐 **Always bring:**", "  • Travel insurance (non-negotiable!)", "  • Copies of passport & visa", "  • Local currency for Day 1"]
        return {"answer": "\n".join(answer_parts),
                "suggestions": [f"Is {dest} safe?", f"Do I need a visa for {dest}?", f"Best time to visit {dest}?"]}

    # ── Fallback ──────────────────────────────────────────────────────────────
    db.close()
    fallback_city = dest or (mentioned[0] if mentioned else "")
    if fallback_city:
        answer_parts = [
            f"I can answer these questions about **{fallback_city}** (or any of our 33 destinations):\n",
            "  ✈️ Flight prices & duration",
            "  💰 Total trip budget",
            "  🏨 Hotel & accommodation costs",
            "  🍜 Food prices",
            "  🚌 Local transport options",
            "  📋 Visa requirements",
            "  🛡️ Safety & crime index",
            "  📅 Best time to visit",
            "  🗺️ Top things to do",
            "  💱 Currency & exchange rates",
            "\nTry asking: *\"How much is a week in Bangkok?\"* or *\"Is Tokyo safe?\"*",
        ]
        return {"answer": "\n".join(answer_parts), "suggestions": [f"How much is a week in {fallback_city}?", f"Is {fallback_city} safe?", f"Do I need a visa for {fallback_city}?"]}

    return {
        "answer": "Ask me anything about travel! Try:\n\n  • *\"Is there a direct flight from New York to Tokyo?\"*\n  • *\"How much does a week in Bali cost?\"*\n  • *\"Do I need a visa for Dubai?\"*\n  • *\"Is Bangkok safe for solo travelers?\"*\n  • *\"Where can I go for $1,500?\"*",
        "suggestions": ["Where can I go for $1,500?", "Is Bali safe?", "Best time to visit Tokyo?"],
    }


def _cat_icon(cat):
    icons = {"Sightseeing": "🏛️", "Culture": "🎭", "Food": "🍜", "Shopping": "🛍️",
             "Adventure": "⛰️", "Entertainment": "🎪", "Nature": "🌿"}
    return icons.get(cat, "📍")


# ── Routes ────────────────────────────────────────────────────────────────────


@app.route("/")
def index():
    regions = get_cities_by_region()
    all_cities = get_all_cities()
    db = get_db()
    all_indices = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_indices").fetchall()}
    all_visas   = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_visa").fetchall()}
    all_prices  = {r["city"]: dict(r) for r in db.execute("SELECT city, meal_cheap, budget_day FROM city_prices").fetchall()}
    db.close()
    for c in all_cities:
        c["total_7"] = calc_total(c, 7)
        c["safety_index"] = all_indices.get(c["city"], {}).get("safety_index", 0)
        v = all_visas.get(c["city"], {})
        c["visa_required"] = v.get("visa_required")
        c["visa_cost_usd"] = v.get("visa_cost_usd", 0)
        p = all_prices.get(c["city"], {})
        c["meal_cheap"] = p.get("meal_cheap")
        c["budget_day"] = p.get("budget_day")
    for region_name, region_cities in regions:
        for c in region_cities:
            c["total_7"] = calc_total(c, 7)
            c["safety_index"] = all_indices.get(c["city"], {}).get("safety_index", 0)
            v = all_visas.get(c["city"], {})
            c["visa_required"] = v.get("visa_required")
            c["visa_cost_usd"] = v.get("visa_cost_usd", 0)
            p = all_prices.get(c["city"], {})
            c["meal_cheap"] = p.get("meal_cheap")
            c["budget_day"] = p.get("budget_day")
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

    # Load safety indices, city prices, and visa data for all cities
    db = get_db()
    all_indices = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_indices").fetchall()}
    all_prices = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_prices").fetchall()}
    all_visas = {r["city"]: dict(r) for r in db.execute("SELECT * FROM city_visa").fetchall()}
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
        cp = all_prices.get(c["city"], {})
        c["meal_cheap"] = cp.get("meal_cheap")
        c["meal_street"] = cp.get("meal_street")
        c["hostel_dorm"] = cp.get("hostel_dorm")
        c["airbnb_private"] = cp.get("airbnb_private")
        c["budget_day"] = cp.get("budget_day")
        c["midrange_day"] = cp.get("midrange_day")
        c["beer_local"] = cp.get("beer_local")
        c["coffee"] = cp.get("coffee")
        c["cocktail"] = cp.get("cocktail")
        c["scooter_day"] = cp.get("scooter_day")
        c["day_tour"] = cp.get("day_tour")
        v = all_visas.get(c["city"], {})
        c["visa_required"] = v.get("visa_required")
        c["visa_cost_usd"] = v.get("visa_cost_usd", 0)
        c["visa_notes"] = v.get("visa_notes", "")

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
        all_prices=all_prices,
        all_visas=all_visas,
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
    days = request.args.get("days", 7, type=int)
    days = max(1, min(30, days))

    flight_price = None
    if origin:
        flight_price = get_flight_price(origin, city_name)

    city["flight_price"] = flight_price if flight_price is not None else city["avg_flight_usd"]
    city["flight_origin"] = origin if flight_price else None
    city["total_n"] = calc_total(city, days, flight_override=city["flight_price"])
    city["hotel_total_n"] = city["avg_hotel_per_night_usd"] * days
    city["food_total_n"] = city["avg_food_per_day_usd"] * days
    city["transport_total_n"] = city["avg_transport_per_day_usd"] * days

    transport_details = get_transport_details(city_name)
    origin_cities = get_origin_cities()
    indices = get_city_indices(city_name)
    taxi_fares = get_taxi_fares(city_name)
    city_prices = get_city_prices(city_name)
    city_visa = get_city_visa(city_name)

    return render_template(
        "city.html",
        city=city,
        transport_details=transport_details,
        origin_cities=origin_cities,
        origin=origin,
        days=days,
        indices=indices,
        taxi_fares=taxi_fares,
        city_prices=city_prices,
        city_visa=city_visa,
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

        trip_month = request.form.get("trip_month", "").strip() or None
        trip_style = request.form.get("trip_style", "").strip() or None

        cols = ["city", "trip_month", "trip_style"] + list(fields.keys())
        vals = [city, trip_month, trip_style] + list(fields.values())
        placeholders = ",".join(["?"] * len(cols))
        col_names = ",".join(cols)

        db = get_db()
        db.execute(f"INSERT INTO user_submissions ({col_names}) VALUES ({placeholders})", vals)
        db.commit()
        db.close()

        # Mirror to Supabase
        supabase_record = {"city": city, "trip_month": trip_month, "trip_style": trip_style}
        supabase_record.update({k: v for k, v in fields.items() if v is not None})
        ok, msg = send_to_supabase(supabase_record)
        if not ok:
            app.logger.warning(f"Supabase insert failed: {msg}")

        flash(f"Thanks! Your costs for {city} have been added ({len(filled)} fields).", "success")
        return redirect(url_for("submit"))

    # Get recent submissions and community stats
    db = get_db()
    recent = db.execute(
        "SELECT * FROM user_submissions ORDER BY id DESC LIMIT 8"
    ).fetchall()
    top_cities = db.execute(
        "SELECT city, COUNT(*) as cnt FROM user_submissions GROUP BY city ORDER BY cnt DESC LIMIT 6"
    ).fetchall()
    total_submissions = db.execute("SELECT COUNT(*) FROM user_submissions").fetchone()[0]
    db.close()

    return render_template("submit.html",
        cities=cities,
        recent=[dict(r) for r in recent],
        top_cities=[dict(r) for r in top_cities],
        total_submissions=total_submissions,
    )


@app.route("/api/city-baseline/<city_name>")
def api_city_baseline(city_name):
    """Return current database prices for a city (for live comparison in submit form)."""
    city = get_city(city_name)
    if not city:
        return jsonify({"error": "City not found"}), 404
    prices = get_city_prices(city_name)
    taxi = get_taxi_fares(city_name)

    db = get_db()
    # Community averages from user submissions
    community = db.execute("""
        SELECT
            AVG(hotel_per_night_usd) as hotel,
            AVG(hostel_per_night_usd) as hostel,
            AVG(airbnb_per_night_usd) as airbnb,
            AVG(cheap_meal_usd) as cheap_meal,
            AVG(restaurant_meal_two_usd) as restaurant_meal,
            AVG(street_food_usd) as street_food,
            AVG(coffee_usd) as coffee,
            AVG(beer_usd) as beer,
            AVG(water_bottle_usd) as water_bottle,
            AVG(bus_ticket_usd) as bus_ticket,
            AVG(taxi_start_usd) as taxi_start,
            AVG(taxi_per_km_usd) as taxi_per_km,
            AVG(grab_ride_usd) as grab_ride,
            AVG(transport_per_day_usd) as transport_per_day,
            AVG(sim_card_week_usd) as sim_card,
            AVG(laundry_usd) as laundry,
            AVG(attraction_entry_usd) as attraction,
            COUNT(*) as submissions
        FROM user_submissions WHERE city = ?
    """, (city_name,)).fetchone()
    db.close()

    return jsonify({
        "city": city_name,
        "database": {
            "hotel": city["avg_hotel_per_night_usd"],
            "food_per_day": city["avg_food_per_day_usd"],
            "transport_per_day": city["avg_transport_per_day_usd"],
            "cheap_meal": prices["meal_cheap"] if prices else None,
            "street_food": prices["meal_street"] if prices else None,
            "coffee": prices["coffee"] if prices else None,
            "beer": prices["beer_local"] if prices else None,
            "water_bottle": prices["water_bottle"] if prices else None,
            "hostel": prices["hostel_dorm"] if prices else None,
            "airbnb": prices["airbnb_private"] if prices else None,
            "bus_ticket": prices["bus_ticket"] if prices else None,
            "taxi_start": taxi["start_fare_usd"] if taxi else None,
            "taxi_per_km": taxi["per_km_usd"] if taxi else None,
        },
        "community": dict(community) if community else {},
    })


@app.route("/api/submit-stats")
def api_submit_stats():
    """Community stats for the submit page."""
    db = get_db()
    top_cities = db.execute("""
        SELECT city, COUNT(*) as cnt FROM user_submissions
        GROUP BY city ORDER BY cnt DESC LIMIT 8
    """).fetchall()
    total = db.execute("SELECT COUNT(*) FROM user_submissions").fetchone()[0]
    recent_days = db.execute("""
        SELECT COUNT(*) FROM user_submissions
        WHERE submitted_at >= datetime('now', '-7 days')
    """).fetchone()[0]
    db.close()
    return jsonify({
        "total": total,
        "recent_7d": recent_days,
        "top_cities": [{"city": r["city"], "count": r["cnt"]} for r in top_cities],
    })


@app.route("/about")
def about():
    db = get_db()
    total_submissions = db.execute("SELECT COUNT(*) FROM user_submissions").fetchone()[0]
    total_cities      = db.execute("SELECT COUNT(*) FROM cities").fetchone()[0]
    total_routes      = db.execute("SELECT COUNT(*) FROM flight_routes").fetchone()[0]
    total_transport   = db.execute("SELECT COUNT(*) FROM transport_details").fetchone()[0]
    total_countries   = db.execute("SELECT COUNT(DISTINCT country) FROM cities").fetchone()[0]
    visa_free_count   = db.execute("SELECT COUNT(*) FROM city_visa WHERE visa_required=0").fetchone()[0]
    total_price_fields = db.execute("SELECT COUNT(*) FROM city_prices").fetchone()[0]

    # Insights from real data
    cheapest_food = db.execute(
        "SELECT city FROM cities ORDER BY avg_food_per_day_usd ASC LIMIT 1"
    ).fetchone()[0]
    priciest_food = db.execute(
        "SELECT city FROM cities ORDER BY avg_food_per_day_usd DESC LIMIT 1"
    ).fetchone()[0]
    cheapest_hotel = db.execute(
        "SELECT city FROM cities ORDER BY avg_hotel_per_night_usd ASC LIMIT 1"
    ).fetchone()[0]
    priciest_hotel = db.execute(
        "SELECT city FROM cities ORDER BY avg_hotel_per_night_usd DESC LIMIT 1"
    ).fetchone()[0]
    best_value = db.execute("""
        SELECT c.city FROM cities c
        JOIN city_indices ci ON c.city=ci.city
        ORDER BY (ci.safety_index / (c.avg_hotel_per_night_usd + c.avg_food_per_day_usd*7 + c.avg_transport_per_day_usd*7)) DESC
        LIMIT 1
    """).fetchone()[0]
    cheapest_meal_city = db.execute(
        "SELECT city FROM city_prices ORDER BY meal_cheap ASC LIMIT 1"
    ).fetchone()[0]
    cheapest_meal_val  = db.execute(
        "SELECT meal_cheap FROM city_prices ORDER BY meal_cheap ASC LIMIT 1"
    ).fetchone()[0]
    priciest_meal_city = db.execute(
        "SELECT city FROM city_prices ORDER BY meal_cheap DESC LIMIT 1"
    ).fetchone()[0]
    priciest_meal_val  = db.execute(
        "SELECT meal_cheap FROM city_prices ORDER BY meal_cheap DESC LIMIT 1"
    ).fetchone()[0]
    avg_beer = db.execute("SELECT ROUND(AVG(beer_local),2) FROM city_prices").fetchone()[0]

    # Region breakdown for coverage chart
    region_counts = db.execute(
        "SELECT region, COUNT(*) as cnt FROM cities GROUP BY region ORDER BY cnt DESC"
    ).fetchall()

    # Submission trend (by city top 5)
    top_submitted = db.execute(
        "SELECT city, COUNT(*) as cnt FROM user_submissions GROUP BY city ORDER BY cnt DESC LIMIT 5"
    ).fetchall()

    db.close()

    insights = [
        {"icon": "🍜", "title": "Cheapest Food City", "city": cheapest_food, "detail": f"${db_row['avg_food_per_day_usd']}/day avg" if False else "Lowest avg daily food cost"},
        {"icon": "💸", "title": "Priciest Food City", "city": priciest_food, "detail": "Highest avg daily food cost"},
        {"icon": "🏨", "title": "Cheapest Hotel", "city": cheapest_hotel, "detail": "Lowest avg hotel per night"},
        {"icon": "🌟", "title": "Best Value City", "city": best_value, "detail": "Top safety ÷ cost ratio"},
        {"icon": "🍽️", "title": f"Cheapest Meal", "city": cheapest_meal_city, "detail": f"From ${cheapest_meal_val} per meal"},
        {"icon": "🍺", "title": "Avg Beer Price", "city": "Across all cities", "detail": f"${avg_beer} across 33 cities"},
    ]

    return render_template(
        "about.html",
        total_submissions=total_submissions,
        total_cities=total_cities,
        total_routes=total_routes,
        total_transport=total_transport,
        total_countries=total_countries,
        visa_free_count=visa_free_count,
        total_price_fields=total_price_fields,
        cheapest_food=cheapest_food,
        priciest_food=priciest_food,
        cheapest_hotel=cheapest_hotel,
        priciest_hotel=priciest_hotel,
        best_value=best_value,
        cheapest_meal_city=cheapest_meal_city,
        cheapest_meal_val=cheapest_meal_val,
        priciest_meal_city=priciest_meal_city,
        priciest_meal_val=priciest_meal_val,
        avg_beer=avg_beer,
        region_counts=[dict(r) for r in region_counts],
        top_submitted=[dict(r) for r in top_submitted],
    )


@app.route("/api/flight-search")
def api_flight_search():
    """Flight search endpoint: returns price, stops, duration, trip.com link."""
    origin_city = request.args.get("origin", "").strip()
    dest_city = request.args.get("destination", "").strip()
    date_str = request.args.get("date", "")

    if not origin_city or not dest_city:
        return jsonify({"error": "origin and destination required"}), 400
    if not date_str:
        date_str = (datetime.today() + timedelta(days=30)).strftime("%Y-%m-%d")

    origin_iata = get_iata_code(origin_city)
    dest_iata = get_iata_code(dest_city)

    # Try trip.com scraping
    trip_results = None
    if origin_iata and dest_iata:
        trip_results = scrape_trip_com(origin_iata, dest_iata, date_str)

    # Estimate duration + direct status from coordinates
    hours = _flight_hours(origin_city, dest_city)
    direct = hours is not None and hours <= 4
    if hours and hours <= 4:
        direct_label = "Direct flight likely ✅"
        stops_label = "Nonstop"
    elif hours and hours <= 8:
        direct_label = "Direct or 1 stop 🟡"
        stops_label = "0–1 stops"
    else:
        direct_label = "1–2 stops typical 🔴"
        stops_label = "1–2 stops"

    dur_str = _fmt_hours(hours) if hours else "N/A"

    # Build Kayak deep-link (reliable, always works)
    o_code = origin_iata or origin_city
    d_code = dest_iata or dest_city
    trip_url = f"https://www.kayak.com/flights/{o_code}-{d_code}/{date_str}"

    # Price: trip.com scraped → DB route → city avg
    db_price = get_flight_price(origin_city, dest_city)
    city = get_city(dest_city)
    fallback_price = db_price or (city["avg_flight_usd"] if city else None)

    if trip_results and trip_results[0].get("price_usd"):
        best = min(trip_results, key=lambda x: x["price_usd"])
        price_usd = best["price_usd"]
        price_source = "trip.com"
        stops_from_scrape = best.get("stops", -1)
        airline = best.get("airline", "")
        scraped_dur = best.get("duration", "")
        if stops_from_scrape == 0:
            stops_label = "Nonstop"
        elif stops_from_scrape > 0:
            stops_label = f"{stops_from_scrape} stop{'s' if stops_from_scrape>1 else ''}"
    else:
        price_usd = fallback_price
        price_source = "estimate"
        airline = ""
        scraped_dur = ""

    return jsonify({
        "origin": origin_city,
        "destination": dest_city,
        "origin_iata": origin_iata or "",
        "dest_iata": dest_iata or "",
        "date": date_str,
        "price_usd": round(price_usd) if price_usd else None,
        "price_source": price_source,
        "airline": airline,
        "stops_label": stops_label,
        "direct_label": direct_label,
        "is_direct": direct,
        "duration_est": scraped_dur or dur_str,
        "trip_url": trip_url,
        "all_results": trip_results or [],
    })


@app.route("/api/flights")
def api_flights():
    origin_city = request.args.get("origin", "")
    dest_city = request.args.get("destination", "")
    date_str = request.args.get("date", "")

    if not origin_city or not dest_city:
        return jsonify({"error": "origin and destination required"}), 400

    if not date_str:
        date_str = (datetime.today() + timedelta(days=30)).strftime("%Y-%m-%d")

    origin_iata = get_iata_code(origin_city)
    dest_iata = get_iata_code(dest_city)

    if not origin_iata or not dest_iata:
        return jsonify({"error": "Unknown city IATA code", "flights": [], "fallback": True})

    flights = search_amadeus_flights(origin_iata, dest_iata, date_str)
    if flights is None:
        # Fallback to DB average
        db_price = get_flight_price(origin_city, dest_city)
        city = get_city(dest_city)
        fallback_price = db_price if db_price else (city["avg_flight_usd"] if city else None)
        return jsonify({
            "flights": [],
            "fallback": True,
            "fallback_price": fallback_price,
            "origin_iata": origin_iata,
            "dest_iata": dest_iata,
        })

    rome2rio_url = f"https://www.rome2rio.com/s/{origin_city.replace(' ', '-')}/{dest_city.replace(' ', '-')}"
    return jsonify({
        "flights": flights,
        "fallback": False,
        "origin_iata": origin_iata,
        "dest_iata": dest_iata,
        "rome2rio_url": rome2rio_url,
    })


@app.route("/api/activities/<city_name>")
def api_activities(city_name):
    activities = get_activities(city_name)
    if not activities:
        return jsonify({"error": "No activities found"}), 404
    return jsonify({"city": city_name, "activities": activities})


@app.route("/itinerary")
def itinerary():
    cities = get_all_cities()
    return render_template("itinerary.html", cities=cities)


@app.route("/api/itinerary", methods=["POST"])
def api_itinerary():
    data = request.get_json()
    if not data or "cities" not in data:
        return jsonify({"error": "cities array required"}), 400

    stops = data["cities"]  # [{name, nights}]
    if len(stops) < 2:
        return jsonify({"error": "At least 2 cities required"}), 400

    all_city_data = {c["city"]: c for c in get_all_cities()}
    legs = []
    grand_total = 0
    total_nights = 0

    for i, stop in enumerate(stops[:-1]):
        from_city = stop["name"]
        to_city = stops[i + 1]["name"]
        nights = max(1, int(stop.get("nights", 3)))
        total_nights += nights

        city_info = all_city_data.get(to_city)
        if not city_info:
            continue

        flight_usd = get_flight_price(from_city, to_city) or city_info["avg_flight_usd"]
        hotel_total = city_info["avg_hotel_per_night_usd"] * nights
        food_total = city_info["avg_food_per_day_usd"] * nights
        transport_total = city_info["avg_transport_per_day_usd"] * nights
        leg_total = flight_usd + hotel_total + food_total + transport_total

        activities = get_activities(to_city)
        visa = get_city_visa(to_city)

        # Build day-by-day schedule — rotate through activity pools per slot
        days = []
        by_cat = {}
        for a in activities:
            by_cat.setdefault(a["category"], []).append(a)

        morning_pool = (by_cat.get("Sightseeing", []) + by_cat.get("Culture", []) +
                        by_cat.get("Nature", []) + by_cat.get("Adventure", []))
        afternoon_pool = (by_cat.get("Adventure", []) + by_cat.get("Shopping", []) +
                          by_cat.get("Nature", []) + by_cat.get("Sightseeing", []))
        evening_pool = (by_cat.get("Food", []) + by_cat.get("Entertainment", []) +
                        by_cat.get("Culture", []))
        if not morning_pool: morning_pool = activities
        if not afternoon_pool: afternoon_pool = activities[len(activities)//3:]
        if not evening_pool: evening_pool = activities

        for day_num in range(nights):
            days.append({
                "day": day_num + 1,
                "city": to_city,
                "hotel_per_night": city_info["avg_hotel_per_night_usd"],
                "food_per_day": city_info["avg_food_per_day_usd"],
                "transport_per_day": city_info["avg_transport_per_day_usd"],
                "activities": {
                    "Morning":   morning_pool[day_num % len(morning_pool)],
                    "Afternoon": afternoon_pool[day_num % len(afternoon_pool)],
                    "Evening":   evening_pool[day_num % len(evening_pool)],
                },
            })

        rome2rio_url = (
            f"https://www.rome2rio.com/s/{from_city.replace(' ', '-')}/{to_city.replace(' ', '-')}"
        )

        db = get_db()
        _fi = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", [from_city]).fetchone()
        _ti = db.execute("SELECT iata_code FROM iata_codes WHERE city=?", [to_city]).fetchone()
        from_iata = _fi["iata_code"] if _fi else from_city[:3].upper()
        to_iata   = _ti["iata_code"] if _ti else to_city[:3].upper()
        kayak_url = f"https://www.kayak.com/flights/{from_iata}-{to_iata}"

        visa_warning = None
        if visa and visa.get("visa_required") in [1, 2]:
            visa_warning = f"Visa required for {to_city} — approx ${visa.get('visa_cost_usd', 0):.0f}"

        legs.append({
            "from": from_city,
            "to": to_city,
            "nights": nights,
            "flight_usd": round(flight_usd, 2),
            "hotel_total": round(hotel_total, 2),
            "food_total": round(food_total, 2),
            "transport_total": round(transport_total, 2),
            "leg_total": round(leg_total, 2),
            "days": days,
            "visa_warning": visa_warning,
            "rome2rio_url": rome2rio_url,
            "from_iata": from_iata,
            "to_iata": to_iata,
            "kayak_url": kayak_url,
        })
        grand_total += leg_total

    # Add last city's nights to total_nights
    if stops:
        last_stop = stops[-1]
        total_nights += max(1, int(last_stop.get("nights", 3)))

    return jsonify({
        "legs": legs,
        "total_usd": round(grand_total, 2),
        "total_nights": total_nights,
    })


@app.route("/api/ask", methods=["POST"])
def api_ask():
    data = request.get_json() or {}
    question = data.get("question", "").strip()
    origin = data.get("origin", "")
    destination = data.get("destination", "")
    if not question:
        return jsonify({"error": "No question provided"}), 400

    # Try Groq first if API key is configured
    groq_key = os.environ.get("GROQ_API_KEY")
    if groq_key:
        db = get_db()
        all_cities = [r["city"] for r in db.execute("SELECT city FROM cities").fetchall()]
        mentioned = _extract_cities(question.lower(), all_cities)

        # Load city rows for context
        city_rows = []
        for c in list(dict.fromkeys([origin, destination] + mentioned))[:3]:
            if c and c in all_cities:
                row = db.execute(
                    "SELECT c.*, e.rate_per_usd FROM cities c JOIN exchange_rates e ON c.currency=e.currency WHERE c.city=?",
                    (c,),
                ).fetchone()
                if row:
                    city_rows.append(dict(row))
        db.close()

        groq_answer = ask_groq(question, city_rows)
        if groq_answer:
            suggestions = []
            if mentioned:
                city = mentioned[0]
                suggestions = [
                    f"How much is a week in {city}?",
                    f"Is {city} safe?",
                    f"Do I need a visa for {city}?",
                ]
            return jsonify({"answer": groq_answer, "suggestions": suggestions})

    # Fall back to rule-based engine
    result = answer_travel_question(question, origin, destination)
    return jsonify(result)


@app.route("/api/supabase-test")
def supabase_test():
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_KEY", "")
    if not url or not key:
        return jsonify({"status": "error", "message": "SUPABASE_URL or SUPABASE_KEY env var not set"}), 400

    # Try a lightweight SELECT to check connectivity
    try:
        resp = requests.get(
            f"{url.rstrip('/')}/rest/v1/user_submissions?select=id&limit=1",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
            timeout=8,
        )
        if resp.status_code == 200:
            return jsonify({"status": "ok", "message": "Connected to Supabase", "url": url})
        return jsonify({"status": "error", "http": resp.status_code, "body": resp.text}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5001)

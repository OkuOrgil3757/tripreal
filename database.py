"""
TripReal — Database initialization and seed script.
Creates travel.db with expanded city data, flight routes, transport details,
exchange rates, and user submissions.
"""

import sqlite3
import numpy as np
from datetime import datetime, timezone

DB_PATH = "travel.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("DROP TABLE IF EXISTS cities")
    c.execute("DROP TABLE IF EXISTS exchange_rates")
    c.execute("DROP TABLE IF EXISTS user_submissions")
    c.execute("DROP TABLE IF EXISTS flight_routes")
    c.execute("DROP TABLE IF EXISTS transport_details")
    c.execute("DROP TABLE IF EXISTS city_indices")
    c.execute("DROP TABLE IF EXISTS taxi_fares")

    c.execute("""
        CREATE TABLE cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT UNIQUE NOT NULL,
            country TEXT NOT NULL,
            region TEXT NOT NULL,
            currency TEXT NOT NULL,
            avg_flight_usd REAL NOT NULL,
            avg_hotel_per_night_usd REAL NOT NULL,
            avg_transport_per_day_usd REAL NOT NULL,
            avg_food_per_day_usd REAL NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE flight_routes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            avg_price_usd REAL NOT NULL,
            UNIQUE(origin, destination)
        )
    """)

    c.execute("""
        CREATE TABLE transport_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            transport_type TEXT NOT NULL,
            description TEXT NOT NULL,
            price_usd REAL NOT NULL,
            price_unit TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE exchange_rates (
            currency TEXT PRIMARY KEY,
            rate_per_usd REAL NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE city_indices (
            city TEXT PRIMARY KEY,
            safety_index REAL,
            crime_index REAL,
            pollution_index REAL,
            traffic_index REAL,
            cost_of_living_index REAL,
            healthcare_index REAL
        )
    """)

    c.execute("""
        CREATE TABLE taxi_fares (
            city TEXT PRIMARY KEY,
            start_fare_usd REAL,
            per_km_usd REAL,
            per_hour_waiting_usd REAL,
            airport_to_center_usd REAL
        )
    """)

    c.execute("""
        CREATE TABLE user_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            hotel_per_night_usd REAL,
            hostel_per_night_usd REAL,
            airbnb_per_night_usd REAL,
            cheap_meal_usd REAL,
            restaurant_meal_two_usd REAL,
            street_food_usd REAL,
            coffee_usd REAL,
            beer_usd REAL,
            water_bottle_usd REAL,
            bus_ticket_usd REAL,
            taxi_start_usd REAL,
            taxi_per_km_usd REAL,
            grab_ride_usd REAL,
            transport_per_day_usd REAL,
            sim_card_week_usd REAL,
            laundry_usd REAL,
            attraction_entry_usd REAL,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    return conn


def seed_cities(conn):
    # (city, country, region, currency, flight, hotel/night, transport/day, food/day)
    # Flight prices are global averages (used on landing page only)
    city_records = [
        # ── Asia ──
        ("Bangkok", "Thailand", "Asia", "THB", 820, 48, 5, 15),
        ("Tokyo", "Japan", "Asia", "JPY", 1180, 125, 14, 32),
        ("Bali", "Indonesia", "Asia", "IDR", 1050, 62, 8, 20),
        ("Singapore", "Singapore", "Asia", "SGD", 950, 145, 10, 25),
        ("Ho Chi Minh City", "Vietnam", "Asia", "VND", 780, 35, 4, 10),
        ("Shanghai", "China", "Asia", "CNY", 890, 85, 6, 18),
        ("Seoul", "South Korea", "Asia", "KRW", 1020, 95, 8, 22),
        ("Kuala Lumpur", "Malaysia", "Asia", "MYR", 850, 55, 5, 12),
        ("Mumbai", "India", "Asia", "INR", 920, 60, 4, 10),
        ("Taipei", "Taiwan", "Asia", "TWD", 880, 75, 5, 15),
        ("Ulaanbaatar", "Mongolia", "Asia", "MNT", 1050, 45, 4, 12),
        # ── Europe ──
        ("Paris", "France", "Europe", "EUR", 890, 185, 12, 52),
        ("London", "UK", "Europe", "GBP", 810, 195, 15, 58),
        ("Barcelona", "Spain", "Europe", "EUR", 750, 130, 9, 35),
        ("Rome", "Italy", "Europe", "EUR", 780, 140, 8, 38),
        ("Amsterdam", "Netherlands", "Europe", "EUR", 720, 165, 10, 42),
        ("Berlin", "Germany", "Europe", "EUR", 680, 110, 8, 28),
        ("Prague", "Czech Republic", "Europe", "CZK", 650, 75, 5, 20),
        ("Istanbul", "Turkey", "Europe", "TRY", 700, 65, 4, 18),
        # ── Americas ──
        ("New York", "USA", "Americas", "USD", 680, 225, 10, 62),
        ("Mexico City", "Mexico", "Americas", "MXN", 520, 72, 4, 25),
        ("Buenos Aires", "Argentina", "Americas", "ARS", 1100, 55, 3, 15),
        ("Lima", "Peru", "Americas", "PEN", 850, 60, 4, 14),
        ("Bogota", "Colombia", "Americas", "COP", 780, 50, 3, 12),
        ("Cancun", "Mexico", "Americas", "MXN", 580, 95, 6, 30),
        ("Los Angeles", "USA", "Americas", "USD", 450, 195, 12, 55),
        ("Toronto", "Canada", "Americas", "CAD", 620, 175, 10, 48),
        # ── Middle East & Africa ──
        ("Dubai", "UAE", "Middle East & Africa", "AED", 920, 155, 10, 42),
        ("Cairo", "Egypt", "Middle East & Africa", "EGP", 750, 45, 3, 12),
        ("Marrakech", "Morocco", "Middle East & Africa", "MAD", 680, 55, 4, 15),
        ("Cape Town", "South Africa", "Middle East & Africa", "ZAR", 1150, 70, 5, 20),
        # ── Oceania ──
        ("Sydney", "Australia", "Oceania", "AUD", 1200, 165, 12, 45),
        ("Auckland", "New Zealand", "Oceania", "NZD", 1250, 135, 10, 38),
    ]
    conn.executemany(
        "INSERT INTO cities (city, country, region, currency, avg_flight_usd, "
        "avg_hotel_per_night_usd, avg_transport_per_day_usd, avg_food_per_day_usd) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        city_records,
    )
    conn.commit()
    print(f"Seeded {len(city_records)} cities")


def seed_flight_routes(conn):
    # Generate flight routes between ALL city pairs using realistic base prices.
    # Prices based on region-to-region distances plus per-city hub adjustments.

    # Base round-trip prices between region pairs (economy class)
    region_base = {
        ("Asia", "Asia"): 280,
        ("Asia", "Europe"): 680,
        ("Asia", "Americas"): 920,
        ("Asia", "Middle East & Africa"): 480,
        ("Asia", "Oceania"): 520,
        ("Europe", "Europe"): 120,
        ("Europe", "Americas"): 600,
        ("Europe", "Middle East & Africa"): 380,
        ("Europe", "Oceania"): 1100,
        ("Americas", "Americas"): 350,
        ("Americas", "Middle East & Africa"): 900,
        ("Americas", "Oceania"): 1200,
        ("Middle East & Africa", "Middle East & Africa"): 320,
        ("Middle East & Africa", "Oceania"): 880,
        ("Oceania", "Oceania"): 320,
    }

    # Per-city price modifier (hub discount or remote surcharge)
    city_mod = {
        "Bangkok": -40, "Tokyo": 50, "Bali": 80, "Singapore": 0,
        "Ho Chi Minh City": -20, "Shanghai": 0, "Seoul": 20,
        "Kuala Lumpur": -30, "Mumbai": -20, "Taipei": 10, "Ulaanbaatar": 100,
        "Paris": 0, "London": -20, "Barcelona": 10, "Rome": 20,
        "Amsterdam": -10, "Berlin": -10, "Prague": 20, "Istanbul": 0,
        "New York": 0, "Mexico City": -30, "Buenos Aires": 80,
        "Lima": 50, "Bogota": 30, "Cancun": -20, "Los Angeles": -20, "Toronto": 0,
        "Dubai": 0, "Cairo": 10, "Marrakech": 30, "Cape Town": 80,
        "Sydney": 30, "Auckland": 50,
    }

    # City to region mapping
    city_regions = {
        "Bangkok": "Asia", "Tokyo": "Asia", "Bali": "Asia", "Singapore": "Asia",
        "Ho Chi Minh City": "Asia", "Shanghai": "Asia", "Seoul": "Asia",
        "Kuala Lumpur": "Asia", "Mumbai": "Asia", "Taipei": "Asia",
        "Ulaanbaatar": "Asia",
        "Paris": "Europe", "London": "Europe", "Barcelona": "Europe", "Rome": "Europe",
        "Amsterdam": "Europe", "Berlin": "Europe", "Prague": "Europe", "Istanbul": "Europe",
        "New York": "Americas", "Mexico City": "Americas", "Buenos Aires": "Americas",
        "Lima": "Americas", "Bogota": "Americas", "Cancun": "Americas",
        "Los Angeles": "Americas", "Toronto": "Americas",
        "Dubai": "Middle East & Africa", "Cairo": "Middle East & Africa",
        "Marrakech": "Middle East & Africa", "Cape Town": "Middle East & Africa",
        "Sydney": "Oceania", "Auckland": "Oceania",
    }

    # Specific overrides for well-known routes (keep realistic)
    overrides = {
        ("Bangkok", "Ho Chi Minh City"): 120, ("Bangkok", "Kuala Lumpur"): 130,
        ("Bangkok", "Singapore"): 180, ("Bangkok", "Bali"): 280,
        ("Ho Chi Minh City", "Bangkok"): 120, ("Kuala Lumpur", "Bangkok"): 130,
        ("Singapore", "Bangkok"): 180, ("Bali", "Bangkok"): 280,
        ("Singapore", "Kuala Lumpur"): 80, ("Kuala Lumpur", "Singapore"): 80,
        ("Ho Chi Minh City", "Singapore"): 150, ("Singapore", "Ho Chi Minh City"): 150,
        ("Tokyo", "Seoul"): 220, ("Seoul", "Tokyo"): 220,
        ("Tokyo", "Shanghai"): 280, ("Shanghai", "Tokyo"): 280,
        ("Tokyo", "Taipei"): 250, ("Taipei", "Tokyo"): 250,
        ("London", "Paris"): 120, ("Paris", "London"): 120,
        ("Paris", "Barcelona"): 100, ("Barcelona", "Paris"): 100,
        ("Paris", "Amsterdam"): 95, ("Amsterdam", "Paris"): 95,
        ("London", "Amsterdam"): 110, ("Amsterdam", "London"): 110,
        ("Berlin", "Prague"): 80, ("Prague", "Berlin"): 80,
        ("Paris", "Rome"): 110, ("Rome", "Paris"): 110,
        ("London", "Berlin"): 130, ("Berlin", "London"): 130,
        ("Paris", "Marrakech"): 180, ("Marrakech", "Paris"): 180,
        ("New York", "Toronto"): 250, ("Toronto", "New York"): 250,
        ("New York", "Los Angeles"): 280, ("Los Angeles", "New York"): 280,
        ("Los Angeles", "Mexico City"): 280, ("Mexico City", "Los Angeles"): 280,
        ("New York", "Cancun"): 320, ("Cancun", "New York"): 320,
        ("Los Angeles", "Cancun"): 300, ("Cancun", "Los Angeles"): 300,
        ("Dubai", "Mumbai"): 250, ("Mumbai", "Dubai"): 250,
        ("Dubai", "Cairo"): 280, ("Cairo", "Dubai"): 280,
        ("Dubai", "Istanbul"): 320, ("Istanbul", "Dubai"): 320,
        ("Sydney", "Auckland"): 320, ("Auckland", "Sydney"): 320,
        ("Sydney", "Bali"): 350, ("Bali", "Sydney"): 350,
        ("Ulaanbaatar", "Seoul"): 350, ("Seoul", "Ulaanbaatar"): 350,
        ("Ulaanbaatar", "Tokyo"): 480, ("Tokyo", "Ulaanbaatar"): 480,
        ("Ulaanbaatar", "Shanghai"): 320, ("Shanghai", "Ulaanbaatar"): 320,
        ("Ulaanbaatar", "Bangkok"): 450, ("Bangkok", "Ulaanbaatar"): 450,
    }

    rng = np.random.default_rng(42)
    cities = list(city_regions.keys())
    routes = []

    for orig in cities:
        for dest in cities:
            if orig == dest:
                continue
            if (orig, dest) in overrides:
                price = overrides[(orig, dest)]
            else:
                r1, r2 = city_regions[orig], city_regions[dest]
                key = (r1, r2) if (r1, r2) in region_base else (r2, r1)
                base = region_base[key]
                price = base + city_mod.get(orig, 0) + city_mod.get(dest, 0)
                # Add small random variation (+/- 10%)
                price = int(price * (1 + rng.uniform(-0.10, 0.10)))
                price = max(70, price)  # minimum $70
            routes.append((orig, dest, price))

    conn.executemany(
        "INSERT OR IGNORE INTO flight_routes (origin, destination, avg_price_usd) VALUES (?, ?, ?)",
        routes,
    )
    conn.commit()
    print(f"Seeded {len(routes)} flight routes from {len(cities)} origin cities")


def seed_transport_details(conn):
    # (city, type, description, price_usd, unit)
    details = [
        # ── Bangkok ──
        ("Bangkok", "Grab Motorcycle", "Motorcycle taxi via Grab app", 1.5, "per ride"),
        ("Bangkok", "Grab Car", "Car ride via Grab app", 4.0, "per ride"),
        ("Bangkok", "Tuk Tuk", "Traditional three-wheeler, negotiate price", 3.0, "per ride"),
        ("Bangkok", "BTS/MRT", "Skytrain or Metro", 0.80, "per ride"),
        ("Bangkok", "River Boat", "Chao Phraya express boat", 0.50, "per ride"),
        ("Bangkok", "Songthaew", "Shared red truck (local bus)", 0.30, "per ride"),

        # ── Tokyo ──
        ("Tokyo", "Metro/Subway", "Tokyo Metro or Toei Subway", 2.0, "per ride"),
        ("Tokyo", "JR Train", "Japan Rail local lines", 2.50, "per ride"),
        ("Tokyo", "Taxi", "Metered taxi", 8.0, "per ride"),
        ("Tokyo", "Bus", "City bus", 1.80, "per ride"),
        ("Tokyo", "Day Pass", "Tokyo Metro 24hr unlimited", 6.0, "per day"),

        # ── Bali ──
        ("Bali", "Grab Motorcycle", "Motorcycle via Grab app", 1.0, "per ride"),
        ("Bali", "Grab Car", "Car ride via Grab app", 3.0, "per ride"),
        ("Bali", "Scooter Rental", "Self-drive scooter for a day", 5.0, "per day"),
        ("Bali", "Private Driver", "Hire a car + driver for a day", 35.0, "per day"),
        ("Bali", "Taxi (Blue Bird)", "Metered taxi, reputable company", 4.0, "per ride"),

        # ── Singapore ──
        ("Singapore", "MRT", "Mass Rapid Transit", 1.50, "per ride"),
        ("Singapore", "Bus", "Public bus", 1.20, "per ride"),
        ("Singapore", "Grab Car", "Car ride via Grab", 8.0, "per ride"),
        ("Singapore", "Taxi", "Metered taxi", 10.0, "per ride"),

        # ── Ho Chi Minh City ──
        ("Ho Chi Minh City", "Grab Motorcycle", "Motorcycle via Grab app", 1.0, "per ride"),
        ("Ho Chi Minh City", "Grab Car", "Car ride via Grab", 3.0, "per ride"),
        ("Ho Chi Minh City", "City Bus", "Local bus", 0.25, "per ride"),
        ("Ho Chi Minh City", "Cyclo", "Traditional bicycle rickshaw", 2.0, "per ride"),

        # ── Shanghai ──
        ("Shanghai", "Metro", "Shanghai Metro", 0.60, "per ride"),
        ("Shanghai", "DiDi Car", "Car ride via DiDi app", 4.0, "per ride"),
        ("Shanghai", "Taxi", "Metered taxi", 5.0, "per ride"),
        ("Shanghai", "Bus", "City bus", 0.30, "per ride"),

        # ── Seoul ──
        ("Seoul", "Metro/Subway", "Seoul Metro (T-money card)", 1.20, "per ride"),
        ("Seoul", "Bus", "City bus", 1.10, "per ride"),
        ("Seoul", "Taxi", "Regular taxi", 5.0, "per ride"),
        ("Seoul", "KakaoT", "Car ride via Kakao app", 6.0, "per ride"),

        # ── Kuala Lumpur ──
        ("Kuala Lumpur", "Grab Motorcycle", "Motorcycle via Grab", 1.2, "per ride"),
        ("Kuala Lumpur", "Grab Car", "Car ride via Grab", 3.5, "per ride"),
        ("Kuala Lumpur", "LRT/MRT", "Light Rail / Metro", 0.70, "per ride"),
        ("Kuala Lumpur", "Bus", "RapidKL bus", 0.50, "per ride"),

        # ── Mumbai ──
        ("Mumbai", "Auto Rickshaw", "Three-wheeler, metered", 1.0, "per ride"),
        ("Mumbai", "Ola/Uber Car", "Car ride via app", 3.0, "per ride"),
        ("Mumbai", "Local Train", "Mumbai suburban railway", 0.15, "per ride"),
        ("Mumbai", "Bus", "BEST city bus", 0.20, "per ride"),
        ("Mumbai", "Taxi (Kaali-Peeli)", "Traditional black-yellow taxi", 2.5, "per ride"),

        # ── Taipei ──
        ("Taipei", "MRT", "Taipei Metro", 0.80, "per ride"),
        ("Taipei", "Bus", "City bus", 0.50, "per ride"),
        ("Taipei", "Taxi", "Yellow taxi", 4.0, "per ride"),
        ("Taipei", "YouBike", "Public bike share", 0.30, "per 30min"),

        # ── Paris ──
        ("Paris", "Metro", "Paris Metro single ticket", 2.50, "per ride"),
        ("Paris", "Bus", "RATP city bus", 2.50, "per ride"),
        ("Paris", "Uber", "Car ride via Uber", 12.0, "per ride"),
        ("Paris", "Navigo Day Pass", "Unlimited Metro/Bus/RER for a day", 16.0, "per day"),
        ("Paris", "Velib", "Public bike share", 3.0, "per day"),

        # ── London ──
        ("London", "Tube", "London Underground (Oyster card)", 3.50, "per ride"),
        ("London", "Bus", "Red double-decker bus", 2.0, "per ride"),
        ("London", "Uber", "Car ride via Uber", 15.0, "per ride"),
        ("London", "Black Cab", "Traditional London taxi", 18.0, "per ride"),
        ("London", "Santander Bike", "Public bike rental", 2.0, "per day"),

        # ── Barcelona ──
        ("Barcelona", "Metro", "TMB Metro", 2.50, "per ride"),
        ("Barcelona", "Bus", "TMB city bus", 2.50, "per ride"),
        ("Barcelona", "Taxi", "Metered taxi", 8.0, "per ride"),
        ("Barcelona", "Cabify", "Car ride via app", 7.0, "per ride"),
        ("Barcelona", "T-Casual", "10-trip metro/bus card", 1.20, "per ride"),

        # ── Rome ──
        ("Rome", "Metro", "Rome Metro", 1.50, "per ride"),
        ("Rome", "Bus/Tram", "ATAC bus or tram", 1.50, "per ride"),
        ("Rome", "Taxi", "Licensed taxi", 10.0, "per ride"),
        ("Rome", "Day Pass", "24hr unlimited transit", 7.0, "per day"),

        # ── Amsterdam ──
        ("Amsterdam", "Tram", "GVB tram", 2.20, "per ride"),
        ("Amsterdam", "Metro", "Amsterdam Metro", 2.20, "per ride"),
        ("Amsterdam", "Uber", "Car ride via Uber", 12.0, "per ride"),
        ("Amsterdam", "OV-fiets", "Bike rental at train station", 4.50, "per day"),

        # ── Berlin ──
        ("Berlin", "U-Bahn/S-Bahn", "Metro/suburban rail", 3.20, "per ride"),
        ("Berlin", "Bus/Tram", "BVG bus or tram", 3.20, "per ride"),
        ("Berlin", "Taxi", "Metered taxi", 8.0, "per ride"),
        ("Berlin", "Day Pass", "AB zone day ticket", 9.0, "per day"),

        # ── Prague ──
        ("Prague", "Metro", "Prague Metro", 1.50, "per ride"),
        ("Prague", "Tram", "Historic tram", 1.50, "per ride"),
        ("Prague", "Taxi (Bolt)", "Car ride via Bolt app", 4.0, "per ride"),
        ("Prague", "Day Pass", "24hr public transit pass", 5.0, "per day"),

        # ── Istanbul ──
        ("Istanbul", "Metro/Tram", "Istanbul Metro or tram", 0.60, "per ride"),
        ("Istanbul", "Ferry", "Bosphorus ferry", 0.60, "per ride"),
        ("Istanbul", "Taxi", "Metered yellow taxi", 4.0, "per ride"),
        ("Istanbul", "BiTaksi", "Car ride via app", 5.0, "per ride"),
        ("Istanbul", "Dolmus", "Shared minibus", 0.80, "per ride"),

        # ── New York ──
        ("New York", "Subway", "MTA subway", 2.90, "per ride"),
        ("New York", "Bus", "MTA bus", 2.90, "per ride"),
        ("New York", "Uber/Lyft", "Car ride via app", 18.0, "per ride"),
        ("New York", "Yellow Cab", "Traditional NYC taxi", 15.0, "per ride"),
        ("New York", "Citi Bike", "Public bike share", 4.50, "per day"),

        # ── Mexico City ──
        ("Mexico City", "Metro", "CDMX Metro", 0.25, "per ride"),
        ("Mexico City", "Metrobus", "BRT rapid bus", 0.30, "per ride"),
        ("Mexico City", "Uber", "Car ride via Uber", 4.0, "per ride"),
        ("Mexico City", "Taxi (Libre)", "Street taxi", 3.0, "per ride"),

        # ── Buenos Aires ──
        ("Buenos Aires", "Subte", "Buenos Aires Metro", 0.25, "per ride"),
        ("Buenos Aires", "Bus (Colectivo)", "City bus", 0.25, "per ride"),
        ("Buenos Aires", "Taxi", "Radio taxi", 3.0, "per ride"),
        ("Buenos Aires", "Uber", "Car ride via Uber", 4.0, "per ride"),

        # ── Lima ──
        ("Lima", "Metropolitano", "BRT rapid bus", 0.40, "per ride"),
        ("Lima", "Combi", "Minibus", 0.30, "per ride"),
        ("Lima", "Taxi", "Street taxi (negotiate)", 3.0, "per ride"),
        ("Lima", "Uber", "Car ride via Uber", 4.0, "per ride"),

        # ── Bogota ──
        ("Bogota", "TransMilenio", "BRT rapid bus", 0.35, "per ride"),
        ("Bogota", "Taxi", "Metered yellow taxi", 3.0, "per ride"),
        ("Bogota", "Uber/DiDi", "Car ride via app", 3.5, "per ride"),

        # ── Cancun ──
        ("Cancun", "ADO Bus", "City bus to hotel zone", 1.0, "per ride"),
        ("Cancun", "Taxi", "Taxi (negotiate in hotel zone)", 8.0, "per ride"),
        ("Cancun", "Uber", "Car ride via Uber", 5.0, "per ride"),
        ("Cancun", "Colectivo", "Shared van to Playa del Carmen", 2.5, "per ride"),

        # ── Los Angeles ──
        ("Los Angeles", "Metro Rail", "LA Metro rail", 1.75, "per ride"),
        ("Los Angeles", "Bus", "Metro bus", 1.75, "per ride"),
        ("Los Angeles", "Uber/Lyft", "Car ride via app", 15.0, "per ride"),
        ("Los Angeles", "Day Pass", "Metro day pass", 3.50, "per day"),

        # ── Toronto ──
        ("Toronto", "TTC Subway", "Toronto subway", 2.60, "per ride"),
        ("Toronto", "Streetcar", "TTC streetcar", 2.60, "per ride"),
        ("Toronto", "Uber", "Car ride via Uber", 12.0, "per ride"),
        ("Toronto", "Day Pass", "TTC day pass", 10.50, "per day"),

        # ── Dubai ──
        ("Dubai", "Metro", "Dubai Metro (Red/Green line)", 1.50, "per ride"),
        ("Dubai", "Bus", "RTA city bus", 1.20, "per ride"),
        ("Dubai", "Uber/Careem", "Car ride via app", 8.0, "per ride"),
        ("Dubai", "Taxi", "RTA metered taxi", 7.0, "per ride"),
        ("Dubai", "Water Taxi", "Abra boat across Creek", 0.30, "per ride"),

        # ── Cairo ──
        ("Cairo", "Metro", "Cairo Metro", 0.20, "per ride"),
        ("Cairo", "Uber", "Car ride via Uber", 2.5, "per ride"),
        ("Cairo", "Taxi", "White taxi (metered)", 2.0, "per ride"),
        ("Cairo", "Microbus", "Shared minibus", 0.15, "per ride"),

        # ── Marrakech ──
        ("Marrakech", "Bus", "ALSA city bus", 0.40, "per ride"),
        ("Marrakech", "Taxi (Petit)", "Small taxi within city", 1.5, "per ride"),
        ("Marrakech", "Taxi (Grand)", "Shared grand taxi", 2.0, "per ride"),
        ("Marrakech", "Carriage", "Horse-drawn carriage", 5.0, "per ride"),

        # ── Cape Town ──
        ("Cape Town", "MyCiti Bus", "Rapid transit bus", 1.50, "per ride"),
        ("Cape Town", "Uber", "Car ride via Uber", 5.0, "per ride"),
        ("Cape Town", "Minibus Taxi", "Shared minibus", 0.80, "per ride"),
        ("Cape Town", "Bolt", "Car ride via Bolt", 4.5, "per ride"),

        # ── Sydney ──
        ("Sydney", "Train", "Sydney Trains (Opal card)", 3.0, "per ride"),
        ("Sydney", "Bus", "City bus", 2.50, "per ride"),
        ("Sydney", "Ferry", "Harbour ferry", 5.0, "per ride"),
        ("Sydney", "Uber", "Car ride via Uber", 15.0, "per ride"),

        # ── Auckland ──
        ("Auckland", "Bus", "AT bus", 2.50, "per ride"),
        ("Auckland", "Train", "AT commuter train", 3.0, "per ride"),
        ("Auckland", "Uber", "Car ride via Uber", 12.0, "per ride"),
        ("Auckland", "Ferry", "Harbour ferry", 5.0, "per ride"),

        # ── Ulaanbaatar ──
        ("Ulaanbaatar", "City Bus", "Public bus (smart card)", 0.30, "per ride"),
        ("Ulaanbaatar", "Trolleybus", "Electric trolleybus", 0.30, "per ride"),
        ("Ulaanbaatar", "Taxi", "Metered taxi or unofficial taxi", 2.0, "per ride"),
        ("Ulaanbaatar", "UBCab", "Ride-hail app (local Uber)", 2.5, "per ride"),
        ("Ulaanbaatar", "Shared Minivan", "Mikr (marshrutka-style van)", 0.25, "per ride"),
    ]

    conn.executemany(
        "INSERT INTO transport_details (city, transport_type, description, price_usd, price_unit) "
        "VALUES (?, ?, ?, ?, ?)",
        details,
    )
    conn.commit()
    print(f"Seeded {len(details)} transport options across {len(set(d[0] for d in details))} cities")


def seed_city_indices(conn):
    # (city, safety, crime, pollution, traffic, cost_of_living, healthcare)
    # Scale 0-100. Higher safety/healthcare = better. Higher crime/pollution/traffic = worse.
    # Based on Numbeo-style data patterns
    indices = [
        # Asia
        ("Bangkok", 58, 42, 62, 72, 35, 68),
        ("Tokyo", 85, 15, 42, 55, 72, 88),
        ("Bali", 60, 40, 48, 65, 28, 52),
        ("Singapore", 88, 12, 30, 58, 78, 90),
        ("Ho Chi Minh City", 52, 48, 82, 88, 25, 55),  # High pollution - motorcycles!
        ("Shanghai", 72, 28, 68, 62, 48, 70),
        ("Seoul", 82, 18, 48, 60, 65, 85),
        ("Kuala Lumpur", 55, 45, 58, 70, 32, 65),
        ("Mumbai", 42, 58, 78, 85, 22, 58),
        ("Taipei", 84, 16, 38, 52, 48, 82),
        ("Ulaanbaatar", 48, 52, 85, 78, 22, 42),  # High pollution (coal heating + traffic), low cost
        # Europe
        ("Paris", 58, 42, 45, 65, 82, 88),
        ("London", 55, 45, 42, 68, 85, 82),
        ("Barcelona", 48, 52, 38, 55, 62, 78),
        ("Rome", 52, 48, 42, 72, 65, 75),
        ("Amsterdam", 72, 28, 32, 48, 75, 85),
        ("Berlin", 68, 32, 35, 42, 58, 82),
        ("Prague", 78, 22, 35, 48, 42, 72),
        ("Istanbul", 52, 48, 62, 75, 35, 62),
        # Americas
        ("New York", 48, 52, 42, 78, 92, 80),
        ("Mexico City", 35, 65, 68, 82, 32, 58),
        ("Buenos Aires", 38, 62, 42, 68, 28, 62),
        ("Lima", 32, 68, 58, 75, 28, 52),
        ("Bogota", 30, 70, 48, 72, 25, 55),
        ("Cancun", 45, 55, 35, 42, 45, 55),
        ("Los Angeles", 42, 58, 55, 85, 88, 78),
        ("Toronto", 68, 32, 28, 62, 72, 85),
        # Middle East & Africa
        ("Dubai", 88, 12, 55, 65, 68, 75),
        ("Cairo", 38, 62, 82, 88, 22, 48),
        ("Marrakech", 52, 48, 52, 58, 28, 42),
        ("Cape Town", 25, 75, 32, 55, 35, 62),
        # Oceania
        ("Sydney", 72, 28, 25, 58, 82, 88),
        ("Auckland", 75, 25, 22, 45, 72, 82),
    ]
    conn.executemany(
        "INSERT INTO city_indices (city, safety_index, crime_index, pollution_index, "
        "traffic_index, cost_of_living_index, healthcare_index) VALUES (?, ?, ?, ?, ?, ?, ?)",
        indices,
    )
    conn.commit()
    print(f"Seeded indices for {len(indices)} cities")


def seed_taxi_fares(conn):
    # (city, start_fare, per_km, per_hour_waiting, airport_to_center)
    fares = [
        ("Bangkok", 1.0, 0.18, 3.0, 12.0),
        ("Tokyo", 4.0, 2.80, 15.0, 65.0),
        ("Bali", 0.50, 0.40, 2.0, 15.0),
        ("Singapore", 3.50, 0.70, 8.0, 25.0),
        ("Ho Chi Minh City", 0.50, 0.25, 1.5, 8.0),
        ("Shanghai", 2.10, 0.35, 4.0, 20.0),
        ("Seoul", 3.50, 0.70, 8.0, 55.0),
        ("Kuala Lumpur", 0.70, 0.30, 2.5, 18.0),
        ("Mumbai", 0.50, 0.20, 1.5, 12.0),
        ("Taipei", 1.50, 0.50, 5.0, 30.0),
        ("Ulaanbaatar", 0.50, 0.30, 1.5, 6.0),
        ("Paris", 2.80, 1.20, 12.0, 55.0),
        ("London", 4.00, 2.50, 18.0, 70.0),
        ("Barcelona", 2.50, 1.10, 10.0, 40.0),
        ("Rome", 3.00, 1.30, 10.0, 50.0),
        ("Amsterdam", 3.20, 2.40, 14.0, 45.0),
        ("Berlin", 4.00, 2.20, 12.0, 35.0),
        ("Prague", 1.20, 0.50, 4.0, 22.0),
        ("Istanbul", 0.80, 0.35, 3.0, 18.0),
        ("New York", 3.00, 2.00, 15.0, 60.0),
        ("Mexico City", 0.50, 0.40, 3.0, 15.0),
        ("Buenos Aires", 0.80, 0.30, 2.0, 18.0),
        ("Lima", 0.40, 0.30, 2.0, 15.0),
        ("Bogota", 0.80, 0.50, 3.0, 12.0),
        ("Cancun", 2.50, 1.20, 5.0, 30.0),
        ("Los Angeles", 3.00, 1.80, 12.0, 45.0),
        ("Toronto", 3.50, 1.60, 10.0, 50.0),
        ("Dubai", 1.40, 0.55, 5.0, 22.0),
        ("Cairo", 0.30, 0.10, 1.0, 8.0),
        ("Marrakech", 0.70, 0.40, 2.0, 10.0),
        ("Cape Town", 1.20, 0.60, 4.0, 20.0),
        ("Sydney", 4.00, 2.20, 14.0, 45.0),
        ("Auckland", 3.50, 2.00, 12.0, 40.0),
    ]
    conn.executemany(
        "INSERT INTO taxi_fares (city, start_fare_usd, per_km_usd, per_hour_waiting_usd, airport_to_center_usd) "
        "VALUES (?, ?, ?, ?, ?)",
        fares,
    )
    conn.commit()
    print(f"Seeded taxi fares for {len(fares)} cities")


def seed_exchange_rates(conn):
    now = datetime.now(timezone.utc).isoformat()
    rates = [
        ("THB", 35.2), ("JPY", 149.8), ("EUR", 0.92), ("USD", 1.0),
        ("IDR", 15750.0), ("GBP", 0.79), ("MXN", 17.1), ("AED", 3.67),
        ("SGD", 1.34), ("VND", 24500.0), ("CNY", 7.24), ("KRW", 1320.0),
        ("MYR", 4.47), ("INR", 83.5), ("TWD", 31.5),
        ("CZK", 23.2), ("TRY", 32.0),
        ("ARS", 870.0), ("PEN", 3.72), ("COP", 3950.0), ("CAD", 1.36),
        ("EGP", 30.9), ("MAD", 10.1), ("ZAR", 18.5),
        ("AUD", 1.53), ("NZD", 1.65), ("MNT", 3450.0),
    ]
    conn.executemany(
        "INSERT INTO exchange_rates (currency, rate_per_usd, updated_at) VALUES (?, ?, ?)",
        [(r[0], r[1], now) for r in rates],
    )
    conn.commit()
    print(f"Seeded {len(rates)} exchange rates")


def seed_user_submissions(conn):
    np.random.seed(42)

    cities = conn.execute(
        "SELECT city, avg_hotel_per_night_usd, avg_transport_per_day_usd, avg_food_per_day_usd FROM cities"
    ).fetchall()

    entries = []
    for city_row in cities:
        city, hotel, transport, food = city_row
        n = np.random.randint(8, 14)
        for _ in range(n):
            h = max(10, round(np.random.normal(hotel, hotel * 0.25)))
            t = max(1, round(np.random.normal(transport, transport * 0.30), 1))
            f = max(5, round(np.random.normal(food, food * 0.20)))
            entries.append((
                city, h,                                      # hotel
                max(5, round(h * 0.35)),                      # hostel (~35% of hotel)
                max(15, round(h * 0.8)),                      # airbnb (~80% of hotel)
                max(2, round(f * 0.4, 1)),                    # cheap meal
                max(10, round(f * 2.5)),                      # restaurant for 2
                max(1, round(f * 0.3, 1)),                    # street food
                max(0.5, round(np.random.normal(3, 1.5), 1)), # coffee
                max(1, round(np.random.normal(4, 2), 1)),     # beer
                max(0.2, round(np.random.normal(1, 0.5), 1)), # water
                max(0.1, round(t * 0.3, 2)),                  # bus ticket
                max(0.3, round(t * 0.6, 1)),                  # taxi start
                max(0.1, round(t * 0.15, 2)),                 # taxi/km
                max(1, round(t * 1.2, 1)),                    # grab
                t,                                             # daily transport
                max(1, round(np.random.normal(5, 3), 1)),     # sim card
                max(1, round(np.random.normal(4, 2), 1)),     # laundry
                max(2, round(np.random.normal(10, 5))),       # attraction
            ))

    conn.executemany(
        "INSERT INTO user_submissions (city, hotel_per_night_usd, hostel_per_night_usd, "
        "airbnb_per_night_usd, cheap_meal_usd, restaurant_meal_two_usd, street_food_usd, "
        "coffee_usd, beer_usd, water_bottle_usd, bus_ticket_usd, taxi_start_usd, "
        "taxi_per_km_usd, grab_ride_usd, transport_per_day_usd, sim_card_week_usd, "
        "laundry_usd, attraction_entry_usd) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        entries,
    )
    conn.commit()
    print(f"Seeded {len(entries)} user submissions")


if __name__ == "__main__":
    conn = init_db()
    seed_cities(conn)
    seed_flight_routes(conn)
    seed_transport_details(conn)
    seed_city_indices(conn)
    seed_taxi_fares(conn)
    seed_exchange_rates(conn)
    seed_user_submissions(conn)
    conn.close()
    print(f"\nDatabase created: {DB_PATH}")

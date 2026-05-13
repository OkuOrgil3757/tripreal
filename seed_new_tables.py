"""Seed script — adds iata_codes and city_activities tables to travel.db."""

import sqlite3

DB_PATH = "travel.db"

IATA_CODES = [
    ("Amsterdam", "AMS"), ("Auckland", "AKL"), ("Bali", "DPS"),
    ("Bangkok", "BKK"), ("Barcelona", "BCN"), ("Berlin", "BER"),
    ("Bogota", "BOG"), ("Buenos Aires", "EZE"), ("Cairo", "CAI"),
    ("Cancun", "CUN"), ("Cape Town", "CPT"), ("Dubai", "DXB"),
    ("Ho Chi Minh City", "SGN"), ("Istanbul", "IST"), ("Kuala Lumpur", "KUL"),
    ("Lima", "LIM"), ("London", "LHR"), ("Los Angeles", "LAX"),
    ("Marrakech", "RAK"), ("Mexico City", "MEX"), ("Mumbai", "BOM"),
    ("New York", "JFK"), ("Paris", "CDG"), ("Prague", "PRG"),
    ("Rome", "FCO"), ("Seoul", "ICN"), ("Shanghai", "PVG"),
    ("Singapore", "SIN"), ("Sydney", "SYD"), ("Taipei", "TPE"),
    ("Tokyo", "NRT"), ("Toronto", "YYZ"), ("Ulaanbaatar", "ULN"),
]

# (city, name, cost_usd, duration_hours, category, description, best_for)
ACTIVITIES = [
    # Bangkok
    ("Bangkok", "Grand Palace & Wat Phra Kaew", 15, 3.0, "Sightseeing", "Thailand's iconic royal palace and temple complex", "all"),
    ("Bangkok", "Wat Pho (Reclining Buddha)", 5, 1.5, "Culture", "Temple housing the famous 46m reclining Buddha", "all"),
    ("Bangkok", "Chatuchak Weekend Market", 0, 3.0, "Shopping", "One of the world's largest weekend markets with 8,000+ stalls", "all"),
    ("Bangkok", "Chao Phraya River Boat", 2, 1.0, "Sightseeing", "Scenic river commute linking major temples and attractions", "all"),
    ("Bangkok", "Muay Thai Evening Show", 35, 2.5, "Entertainment", "Live Muay Thai boxing at Rajadamnern or Lumpinee stadium", "solo"),
    ("Bangkok", "Street Food Night Tour (Yaowarat)", 25, 3.0, "Food", "Guided night food tour through Bangkok's Chinatown", "all"),
    ("Bangkok", "Damnoen Saduak Floating Market", 30, 4.0, "Culture", "Classic floating market with vendors selling from boats", "couple"),

    # Tokyo
    ("Tokyo", "Senso-ji Temple, Asakusa", 0, 2.0, "Culture", "Tokyo's oldest Buddhist temple with iconic Kaminarimon gate", "all"),
    ("Tokyo", "teamLab Borderless Digital Art", 32, 2.5, "Entertainment", "Immersive digital art museum in Odaiba", "all"),
    ("Tokyo", "Tsukiji Outer Market Breakfast", 15, 2.0, "Food", "Morning sushi breakfast and fresh seafood stalls", "all"),
    ("Tokyo", "Shinjuku Gyoen Garden", 5, 2.0, "Nature", "58-hectare national garden with Japanese, French and English sections", "all"),
    ("Tokyo", "Akihabara Electric Town", 0, 3.0, "Shopping", "Tokyo's famous electronics and anime culture district", "solo"),
    ("Tokyo", "Day Trip to Mt. Fuji via Hakone", 55, 8.0, "Adventure", "Scenic round trip with Fuji views and hot springs", "all"),
    ("Tokyo", "Robot Restaurant Show", 80, 2.0, "Entertainment", "Over-the-top robot dinner theatre in Shinjuku", "couple"),

    # Singapore
    ("Singapore", "Gardens by the Bay", 32, 3.0, "Sightseeing", "Futuristic Supertree Grove and Cloud Forest conservatory", "all"),
    ("Singapore", "Marina Bay Sands SkyPark", 23, 1.5, "Sightseeing", "Observation deck with panoramic city skyline views", "all"),
    ("Singapore", "Hawker Centre Food Tour", 10, 2.0, "Food", "Try laksa, char kway teow and chili crab at local hawker stalls", "all"),
    ("Singapore", "Sentosa Island Day Pass", 20, 6.0, "Adventure", "Beach, Universal Studios, and resort activities", "all"),
    ("Singapore", "Chinatown & Little India Walk", 0, 2.0, "Culture", "Self-guided walk through colorful heritage districts", "all"),
    ("Singapore", "Night Safari (Singapore Zoo)", 47, 3.0, "Nature", "World's first nocturnal wildlife zoo with tram ride", "all"),

    # Seoul
    ("Seoul", "Gyeongbokgung Palace", 3, 2.0, "Culture", "Joseon dynasty's main royal palace with guard changing ceremony", "all"),
    ("Seoul", "Bukchon Hanok Village", 0, 2.0, "Sightseeing", "Traditional Korean village with 600+ preserved hanok houses", "all"),
    ("Seoul", "Myeongdong Shopping Street", 0, 3.0, "Shopping", "Korea's busiest district with K-beauty and street food", "all"),
    ("Seoul", "Korean Cooking Class", 60, 3.0, "Food", "Make bibimbap and kimchi in a traditional kitchen", "couple"),
    ("Seoul", "N Seoul Tower (Namsan)", 12, 2.0, "Sightseeing", "Iconic tower with city panoramas and love locks wall", "couple"),
    ("Seoul", "DMZ Tour", 50, 7.0, "Culture", "Guided tour of the Demilitarized Zone between North and South Korea", "all"),
    ("Seoul", "Insadong Antiques & Teahouses", 0, 2.0, "Culture", "Artisan galleries, traditional tea houses and craft shops", "all"),

    # London
    ("London", "British Museum", 0, 3.0, "Culture", "One of the world's greatest museums with 8 million works", "all"),
    ("London", "Tower of London & Crown Jewels", 35, 2.5, "Sightseeing", "Historic castle with Crown Jewels and Beefeater guided tours", "all"),
    ("London", "Borough Market Food Walk", 0, 2.0, "Food", "London's oldest and most famous food market under London Bridge", "all"),
    ("London", "Thames Clipper River Cruise", 10, 1.5, "Sightseeing", "Scenic boat ride past Tower Bridge, Greenwich and Westminster", "all"),
    ("London", "West End Theatre Show", 75, 2.5, "Entertainment", "World-class musical theatre in London's theatre district", "couple"),
    ("London", "Hyde Park & Kensington Gardens", 0, 2.0, "Nature", "Royal parks with Serpentine, Diana Memorial and Kensington Palace", "all"),

    # Paris
    ("Paris", "Eiffel Tower", 28, 2.0, "Sightseeing", "Iconic iron tower — take stairs for cheaper access, summit for views", "all"),
    ("Paris", "Louvre Museum", 22, 4.0, "Culture", "World's largest art museum with the Mona Lisa and Venus de Milo", "all"),
    ("Paris", "Montmartre & Sacre-Coeur", 0, 3.0, "Sightseeing", "Bohemian hilltop neighborhood with stunning views of Paris", "all"),
    ("Paris", "Seine River Evening Cruise", 17, 1.5, "Sightseeing", "Classic 1-hour illuminated cruise past Notre-Dame", "couple"),
    ("Paris", "Versailles Day Trip", 27, 6.0, "Culture", "UNESCO-listed royal palace with Hall of Mirrors and gardens", "all"),
    ("Paris", "French Market Breakfast", 12, 1.5, "Food", "Coffee and croissants at a traditional Parisian street market", "all"),

    # Rome
    ("Rome", "Colosseum & Roman Forum", 18, 3.0, "Culture", "Ancient gladiatorial arena and ruins of Roman civic life", "all"),
    ("Rome", "Vatican Museums & Sistine Chapel", 21, 3.0, "Culture", "Michelangelo's masterpiece ceiling and St Peter's Basilica", "all"),
    ("Rome", "Pantheon", 5, 1.0, "Culture", "Remarkably preserved 2,000-year-old temple now a church", "all"),
    ("Rome", "Trastevere Food Walk", 20, 2.5, "Food", "Evening walk with gelato, pasta and wine in Rome's charming quarter", "couple"),
    ("Rome", "Borghese Gallery", 15, 2.0, "Culture", "Baroque villa with Bernini sculptures and Caravaggio paintings", "all"),
    ("Rome", "St Peter's Basilica (Free)", 0, 1.5, "Culture", "Free entry to St Peter's Basilica — queue early to avoid crowds", "all"),

    # Barcelona
    ("Barcelona", "Sagrada Familia", 26, 2.0, "Sightseeing", "Gaudi's unfinished masterpiece basilica under construction since 1882", "all"),
    ("Barcelona", "Park Guell", 10, 2.0, "Sightseeing", "Gaudi's whimsical park with mosaic terraces and city views", "all"),
    ("Barcelona", "La Boqueria Market", 0, 1.5, "Food", "Iconic covered food market on Las Ramblas — try fresh juice and jamon", "all"),
    ("Barcelona", "Gothic Quarter Walk", 0, 2.0, "Culture", "Labyrinthine medieval streets with Roman ruins and hidden plazas", "all"),
    ("Barcelona", "Barceloneta Beach", 0, 3.0, "Adventure", "City beach with sunbathing, volleyball and beachside bars", "all"),
    ("Barcelona", "Flamenco Show & Tapas Dinner", 55, 3.0, "Entertainment", "Traditional flamenco performance followed by tapas and wine", "couple"),

    # Amsterdam
    ("Amsterdam", "Rijksmuseum", 22, 3.0, "Culture", "Dutch national museum with Rembrandt and Vermeer masterworks", "all"),
    ("Amsterdam", "Anne Frank House", 16, 1.5, "Culture", "Moving museum in the house where Anne Frank wrote her diary", "all"),
    ("Amsterdam", "Canal Boat Tour", 17, 1.0, "Sightseeing", "Scenic 1-hour cruise through Amsterdam's UNESCO-listed canals", "all"),
    ("Amsterdam", "Van Gogh Museum", 22, 2.5, "Culture", "World's largest collection of Van Gogh's works", "all"),
    ("Amsterdam", "Jordaan Neighborhood Walk", 0, 2.0, "Sightseeing", "Charming canal-side neighborhood with art galleries and cafes", "all"),
    ("Amsterdam", "Heineken Experience Brewery", 23, 1.5, "Entertainment", "Interactive brewery tour with beer tasting and history", "solo"),

    # Dubai
    ("Dubai", "Burj Khalifa At the Top", 45, 2.0, "Sightseeing", "World's tallest building — observation deck on floor 124", "all"),
    ("Dubai", "Dubai Mall & Aquarium", 0, 3.0, "Shopping", "World's largest mall with underwater zoo and ice rink", "all"),
    ("Dubai", "Desert Safari with BBQ Dinner", 75, 6.0, "Adventure", "Dune bashing, camel ride, falconry and traditional dinner show", "all"),
    ("Dubai", "Dubai Creek & Gold Souk", 0, 2.0, "Culture", "Traditional old Dubai with gold and spice markets, abra water taxi", "all"),
    ("Dubai", "Burj Al Arab Afternoon Tea", 120, 2.0, "Food", "Luxury tea service at the world's most photographed hotel", "couple"),
    ("Dubai", "Palm Jumeirah Monorail", 8, 1.5, "Sightseeing", "Ride across the iconic palm island with resort views", "all"),

    # Istanbul
    ("Istanbul", "Hagia Sophia", 0, 2.0, "Culture", "Stunning 6th-century basilica turned mosque — free entry", "all"),
    ("Istanbul", "Grand Bazaar", 0, 2.0, "Shopping", "One of the world's oldest covered markets with 4,000+ shops", "all"),
    ("Istanbul", "Topkapi Palace", 18, 2.5, "Culture", "Ottoman imperial palace with treasury, harem and Bosphorus views", "all"),
    ("Istanbul", "Bosphorus Sunset Cruise", 20, 2.0, "Sightseeing", "Scenic cruise between Europe and Asia past imperial palaces", "couple"),
    ("Istanbul", "Turkish Bath (Hamam)", 35, 2.0, "Adventure", "Traditional hammam experience with scrub and foam massage", "all"),
    ("Istanbul", "Spice Bazaar & Galata Tower", 10, 3.0, "Culture", "Egyptian bazaar with spices and sweets plus panoramic tower views", "all"),

    # Bali
    ("Bali", "Ubud Monkey Forest", 5, 1.5, "Nature", "Sacred monkey sanctuary inside a lush jungle temple complex", "all"),
    ("Bali", "Tegalalang Rice Terraces", 3, 2.0, "Nature", "UNESCO-recognized emerald rice paddies near Ubud", "all"),
    ("Bali", "Uluwatu Temple Sunset Kecak Dance", 12, 2.5, "Culture", "Clifftop Hindu temple with dramatic sunset fire dance performance", "all"),
    ("Bali", "Balinese Cooking Class, Ubud", 35, 4.0, "Food", "Morning market visit and hands-on Balinese cooking lesson", "couple"),
    ("Bali", "Surf Lesson at Kuta Beach", 25, 2.0, "Adventure", "Beginner surf lesson in Bali's most famous surf break", "solo"),
    ("Bali", "Mount Batur Sunrise Trek", 40, 6.0, "Adventure", "Pre-dawn hike to active volcano for a spectacular sunrise", "solo"),
    ("Bali", "Tanah Lot Sea Temple", 4, 1.5, "Culture", "Iconic sea temple perched on a rock formation at sunset", "all"),

    # Ho Chi Minh City
    ("Ho Chi Minh City", "War Remnants Museum", 2, 2.0, "Culture", "Powerful museum documenting the Vietnam War", "all"),
    ("Ho Chi Minh City", "Ben Thanh Market", 0, 2.0, "Shopping", "Central market with souvenirs, street food and local goods", "all"),
    ("Ho Chi Minh City", "Cu Chi Tunnels Tour", 18, 4.0, "Culture", "Underground Viet Cong tunnel network from the Vietnam War", "all"),
    ("Ho Chi Minh City", "Pho Breakfast Street Food Tour", 15, 2.0, "Food", "Guided morning tour of local breakfast spots and bia hoi", "all"),
    ("Ho Chi Minh City", "Mekong Delta Day Trip", 30, 8.0, "Nature", "Boat trip through rivers and floating markets of the Mekong Delta", "all"),
    ("Ho Chi Minh City", "Reunification Palace", 2, 1.5, "Culture", "Former South Vietnamese presidential palace frozen in 1975", "all"),

    # Kuala Lumpur
    ("Kuala Lumpur", "Petronas Twin Towers Sky Bridge", 25, 1.5, "Sightseeing", "Observation deck and sky bridge at the iconic 88-floor towers", "all"),
    ("Kuala Lumpur", "Batu Caves", 1, 2.0, "Culture", "Sacred Hindu cave temple with 272 colorful rainbow stairs", "all"),
    ("Kuala Lumpur", "Jalan Alor Night Food Street", 10, 2.0, "Food", "KL's famous outdoor food street with satay, char kway teow and durian", "all"),
    ("Kuala Lumpur", "Chinatown Petaling Street Market", 0, 2.0, "Shopping", "Bustling street market for bargain clothes, watches and street food", "all"),
    ("Kuala Lumpur", "KL Forest Eco Park Canopy Walk", 0, 2.0, "Nature", "Canopy walkway through rainforest in the heart of the city", "all"),
    ("Kuala Lumpur", "Bukit Bintang Nightlife District", 15, 3.0, "Entertainment", "KL's golden triangle entertainment and dining district", "solo"),

    # New York
    ("New York", "Metropolitan Museum of Art", 25, 4.0, "Culture", "One of the world's greatest art museums with 5,000 years of art", "all"),
    ("New York", "Central Park Walk or Bike Ride", 0, 3.0, "Nature", "Iconic 843-acre urban park — rent a bike or row a boat", "all"),
    ("New York", "One World Observatory", 45, 2.0, "Sightseeing", "Summit views of Manhattan from the rebuilt World Trade Center", "all"),
    ("New York", "Brooklyn Bridge Walk & DUMBO", 0, 2.0, "Sightseeing", "Walk the iconic suspension bridge and explore the artsy neighborhood", "all"),
    ("New York", "Chelsea Market Food Tour & High Line", 40, 3.0, "Food", "Guided tasting tour through Chelsea Market and elevated park", "couple"),
    ("New York", "Broadway Show", 120, 3.0, "Entertainment", "World-class musical or play in the Theatre District", "couple"),

    # Los Angeles
    ("Los Angeles", "Getty Center", 0, 3.0, "Culture", "Free world-class art museum with city views above Brentwood", "all"),
    ("Los Angeles", "Hollywood Walk of Fame & Griffith Observatory", 0, 3.0, "Sightseeing", "Iconic star-studded boulevard and hilltop observatory with LA views", "all"),
    ("Los Angeles", "Santa Monica Pier & Beach", 0, 3.0, "Adventure", "Iconic pier with funfair, beach volleyball and Pacific sunsets", "all"),
    ("Los Angeles", "Universal Studios Hollywood", 109, 8.0, "Entertainment", "Theme park with Harry Potter world and studio tram tour", "all"),
    ("Los Angeles", "Grand Central Market Food Hall", 15, 2.0, "Food", "Historic downtown food hall with diverse LA vendors", "all"),
    ("Los Angeles", "Venice Beach Boardwalk", 0, 2.0, "Sightseeing", "Quirky beachfront boardwalk with street performers and murals", "all"),

    # Cairo
    ("Cairo", "Pyramids of Giza & Sphinx", 15, 4.0, "Sightseeing", "The only remaining ancient wonder of the world", "all"),
    ("Cairo", "Egyptian Museum", 15, 3.0, "Culture", "Vast collection including Tutankhamun's treasures", "all"),
    ("Cairo", "Khan el-Khalili Bazaar", 0, 2.0, "Shopping", "Medieval Islamic bazaar for spices, lanterns, gold and souvenirs", "all"),
    ("Cairo", "Nile Felucca Sunset Sail", 10, 1.5, "Sightseeing", "Traditional wooden sailing boat trip on the Nile at sunset", "couple"),
    ("Cairo", "Coptic Cairo Walk", 0, 2.0, "Culture", "Ancient Christian quarter with Cairo's oldest churches and synagogue", "all"),
    ("Cairo", "Sound & Light Show at the Pyramids", 18, 1.5, "Entertainment", "Dramatic narrated light show projected onto the Pyramids at night", "all"),

    # Cape Town
    ("Cape Town", "Table Mountain Cable Car", 30, 3.0, "Sightseeing", "Rotating cable car to the iconic flat-topped mountain", "all"),
    ("Cape Town", "Cape Peninsula Tour & Cape of Good Hope", 45, 8.0, "Adventure", "Day trip to the southernmost tip of Africa with Boulders penguins", "all"),
    ("Cape Town", "Robben Island Ferry Tour", 25, 3.0, "Culture", "Prison island where Nelson Mandela was held for 18 years", "all"),
    ("Cape Town", "Bo-Kaap Neighborhood & Cooking Class", 35, 3.0, "Culture", "Colorful Cape Malay neighborhood with spice cooking lesson", "couple"),
    ("Cape Town", "V&A Waterfront & Zeitz MOCAA", 15, 3.0, "Shopping", "Bustling waterfront with Africa's leading contemporary art museum", "all"),
    ("Cape Town", "Stellenbosch Winelands Day Trip", 50, 6.0, "Food", "Wine tasting at South Africa's premier wine estates", "couple"),

    # Sydney
    ("Sydney", "Sydney Opera House Guided Tour", 42, 1.5, "Culture", "Inside look at the iconic UNESCO-listed performing arts venue", "all"),
    ("Sydney", "Bondi to Coogee Coastal Walk", 0, 3.0, "Adventure", "6km coastal cliff walk with stunning ocean views and rock pools", "all"),
    ("Sydney", "Sydney Harbour Bridge Climb", 200, 3.5, "Adventure", "Guided climb to the top of the famous Coathanger bridge", "solo"),
    ("Sydney", "Taronga Zoo", 50, 4.0, "Nature", "World-class zoo with Australian wildlife and Harbour views", "all"),
    ("Sydney", "Darling Harbour & Chinatown", 0, 2.0, "Sightseeing", "Waterfront precinct with museums, dining and evening entertainment", "all"),
    ("Sydney", "Blue Mountains Day Trip", 35, 8.0, "Nature", "Train to the Three Sisters rock formation and Wentworth Falls", "all"),

    # Mumbai
    ("Mumbai", "Gateway of India & Taj Mahal Palace", 0, 2.0, "Sightseeing", "Iconic colonial arch on the waterfront opposite the historic Taj hotel", "all"),
    ("Mumbai", "Dharavi Slum Reality Tour", 20, 2.5, "Culture", "Ethical walking tour through Asia's largest slum — enterprise focus", "all"),
    ("Mumbai", "Bollywood Film City Studio Tour", 25, 3.0, "Entertainment", "Go behind the scenes of India's most prolific film industry", "all"),
    ("Mumbai", "Juhu Beach Chaat Crawl", 8, 2.0, "Food", "Evening street food tour of Mumbai's favourite snack foods", "all"),
    ("Mumbai", "Elephanta Caves UNESCO Site", 8, 3.0, "Culture", "Boat trip to 5th-century rock-cut cave temples dedicated to Shiva", "all"),
    ("Mumbai", "Crawford Market & Spice Walk", 5, 2.0, "Shopping", "Victorian-era covered market for fresh produce, spices and dry fruits", "all"),

    # Taipei
    ("Taipei", "Taipei 101 Observatory", 20, 1.5, "Sightseeing", "Observation deck on floor 89 of the iconic bamboo-inspired skyscraper", "all"),
    ("Taipei", "Jiufen Old Street Day Trip", 10, 4.0, "Culture", "Hillside mining village that inspired Studio Ghibli's Spirited Away", "all"),
    ("Taipei", "Shilin Night Market", 10, 2.0, "Food", "Taiwan's largest night market with stinky tofu and oyster omelette", "all"),
    ("Taipei", "National Palace Museum", 8, 3.0, "Culture", "One of the world's greatest Chinese art collections", "all"),
    ("Taipei", "Elephant Mountain Hike", 0, 2.0, "Adventure", "45-minute hike for the best Taipei 101 skyline views", "solo"),
    ("Taipei", "Beitou Hot Springs", 15, 2.0, "Adventure", "Natural hot springs spa district accessible by MRT", "couple"),

    # Shanghai
    ("Shanghai", "The Bund Waterfront Walk", 0, 2.0, "Sightseeing", "Iconic colonial riverside promenade facing Pudong's skyline", "all"),
    ("Shanghai", "Yu Garden & Old Town", 5, 2.0, "Culture", "Classical Ming-dynasty garden in the heart of the old city bazaar", "all"),
    ("Shanghai", "Shanghai Tower SkyWalk", 25, 1.5, "Sightseeing", "World's second-tallest building observation deck on floor 118", "all"),
    ("Shanghai", "French Concession Cafe Hop", 15, 3.0, "Food", "Explore tree-lined streets of the former French quarter for brunch spots", "couple"),
    ("Shanghai", "Xintiandi Nightlife District", 20, 2.5, "Entertainment", "Reconstructed Shikumen architecture with bars and restaurants", "couple"),
    ("Shanghai", "Zhujiajiao Water Town Day Trip", 20, 5.0, "Culture", "Serene Ming-dynasty canal town 40km from Shanghai", "all"),

    # Prague
    ("Prague", "Prague Castle & St. Vitus Cathedral", 15, 3.0, "Culture", "Largest ancient castle complex in the world with Gothic cathedral", "all"),
    ("Prague", "Charles Bridge at Dawn", 0, 1.0, "Sightseeing", "Medieval stone bridge — magical before tourist crowds", "all"),
    ("Prague", "Old Town Square & Astronomical Clock", 0, 1.5, "Sightseeing", "Gothic clock with hourly mechanical show in Prague's medieval heart", "all"),
    ("Prague", "Czech Beer Pub Tour", 25, 3.0, "Food", "Guided tour through Prague's historic taverns with Pilsner Urquell", "solo"),
    ("Prague", "Vinohrady Farmers Market & Brunch", 0, 2.0, "Food", "Upscale residential district with weekend organic market", "couple"),
    ("Prague", "Bohemian Switzerland Day Trip", 25, 8.0, "Nature", "Sandstone rock formations and Europe's largest natural arch", "all"),

    # Berlin
    ("Berlin", "Berlin Wall & East Side Gallery", 0, 2.0, "Culture", "1.3km of the original wall with 105 murals by international artists", "all"),
    ("Berlin", "Brandenburg Gate & Reichstag Dome", 0, 2.5, "Sightseeing", "Iconic gate and free Reichstag dome rooftop walk (register online)", "all"),
    ("Berlin", "Museum Island", 18, 3.0, "Culture", "UNESCO-listed ensemble of 5 world-class museums on a river island", "all"),
    ("Berlin", "Markthalle Neun Street Food Thursday", 15, 2.0, "Food", "Berlin's best indoor market with global street food every Thursday", "all"),
    ("Berlin", "Berghain Club Night", 20, 6.0, "Entertainment", "World's most famous techno club in a former power plant", "solo"),
    ("Berlin", "Sachsenhausen Memorial", 0, 3.0, "Culture", "Former Nazi concentration camp — guided tours from Oranienburg", "all"),

    # Buenos Aires
    ("Buenos Aires", "La Boca & El Caminito Tango Walk", 15, 3.0, "Culture", "Colorful waterfront neighborhood and birthplace of tango", "couple"),
    ("Buenos Aires", "Recoleta Cemetery", 0, 2.0, "Sightseeing", "Elaborate necropolis including Eva Peron's tomb — outdoor art museum", "all"),
    ("Buenos Aires", "Traditional Asado BBQ Experience", 45, 3.0, "Food", "Argentine grilled beef dinner at a parrilla with local families", "couple"),
    ("Buenos Aires", "San Telmo Sunday Market", 0, 3.0, "Shopping", "Antique flea market in cobblestoned colonial neighborhood with buskers", "all"),
    ("Buenos Aires", "Tango Milonga Evening", 20, 3.0, "Entertainment", "Traditional tango dance hall — beginners welcome with lessons from 9pm", "couple"),
    ("Buenos Aires", "MALBA Latin American Art Museum", 14, 2.0, "Culture", "World-class collection of 20th-century Latin American art", "all"),

    # Mexico City
    ("Mexico City", "Teotihuacan Pyramids Day Trip", 20, 6.0, "Culture", "Climb the Pyramid of the Sun and Moon at this ancient pre-Aztec city", "all"),
    ("Mexico City", "Museo Nacional de Antropologia", 5, 3.0, "Culture", "World's finest collection of Mesoamerican art and artefacts", "all"),
    ("Mexico City", "Xochimilco Trajinera Boat Ride", 25, 3.0, "Sightseeing", "Colourful flower-covered gondolas through ancient Aztec canals", "couple"),
    ("Mexico City", "Mercado de la Merced Food Tour", 15, 2.0, "Food", "Mexico City's largest market — try tlayudas, elotes and aguas frescas", "all"),
    ("Mexico City", "Lucha Libre Wrestling Show", 10, 2.5, "Entertainment", "Iconic Mexican masked wrestling at Arena Mexico", "all"),
    ("Mexico City", "Frida Kahlo Museum (La Casa Azul)", 14, 2.0, "Culture", "Artist's iconic blue house filled with personal artefacts and paintings", "all"),

    # Lima
    ("Lima", "Huaca Pucllana Archaeological Site", 5, 1.5, "Culture", "Ancient Lima culture pyramid (500 AD) in Miraflores district", "all"),
    ("Lima", "Miraflores Cliff Paragliding", 75, 1.5, "Adventure", "Paraglide over the Pacific from Lima's clifftop park", "solo"),
    ("Lima", "Peruvian Cooking Class", 55, 4.0, "Food", "Learn ceviche, lomo saltado and pisco sour with a local chef", "couple"),
    ("Lima", "Barranco Bohemian Walk", 0, 2.0, "Culture", "Lima's artsy coastal neighbourhood with murals, galleries and craft beer", "all"),
    ("Lima", "Larco Museum", 15, 2.0, "Culture", "8,000 years of Peruvian history including famous erotic pottery collection", "all"),
    ("Lima", "Mercado Surquillo Food Crawl", 10, 2.0, "Food", "Local market with ceviche, fresh fruit and Peruvian snacks", "all"),

    # Bogota
    ("Bogota", "Gold Museum (Museo del Oro)", 2, 2.0, "Culture", "55,000 pre-Hispanic gold artefacts — world's largest collection", "all"),
    ("Bogota", "Monserrate Funicular or Hike", 6, 2.0, "Sightseeing", "Cable car to the 3,152m peak shrine overlooking Bogota", "all"),
    ("Bogota", "La Candelaria Walking Tour", 0, 2.5, "Culture", "Colonial old town with graffiti murals, Botero art and street markets", "all"),
    ("Bogota", "Coffee Region Day Trip (Salento)", 40, 10.0, "Nature", "Colorful coffee town with wax palm forest and coffee farm tours", "all"),
    ("Bogota", "Mercado de Paloquemao", 5, 2.0, "Food", "Colombia's largest fresh market — tropical fruits, flowers and arepas", "all"),
    ("Bogota", "Andres Carne de Res Dinner & Party", 50, 5.0, "Entertainment", "Legendary village-sized restaurant and salsa party outside Bogota", "couple"),

    # Cancun
    ("Cancun", "Chichen Itza Day Trip", 35, 8.0, "Culture", "UNESCO World Wonder Mayan pyramid — one of Mexico's top sites", "all"),
    ("Cancun", "Isla Mujeres Snorkel Day", 40, 6.0, "Adventure", "Boat trip to the island with snorkeling in crystal-clear Caribbean water", "all"),
    ("Cancun", "Cenote Swim (Ik Kil or Dos Ojos)", 25, 3.0, "Adventure", "Swim in a sacred Maya sinkhole with hanging vines and turquoise water", "all"),
    ("Cancun", "Xel-Ha Water Park", 80, 6.0, "Adventure", "Natural aquatic park with snorkeling, ziplines and cenote swimming", "all"),
    ("Cancun", "Hotel Zone Beach Club Day", 20, 5.0, "Adventure", "Beachfront clubs with kayaking, parasailing and free facilities", "all"),
    ("Cancun", "Tulum Ruins & Beach", 5, 3.0, "Culture", "Clifftop Mayan ruins above the turquoise Caribbean Sea", "all"),

    # Marrakech
    ("Marrakech", "Djemaa el-Fna Square at Night", 0, 2.0, "Entertainment", "UNESCO square with food stalls, musicians and snake charmers at dusk", "all"),
    ("Marrakech", "Medina Souk Walk", 0, 2.0, "Shopping", "Labyrinthine medieval markets for spices, leather, lamps and carpets", "all"),
    ("Marrakech", "Majorelle Garden & YSL Museum", 15, 2.0, "Culture", "Striking cobalt-blue garden designed by painter Jacques Majorelle", "couple"),
    ("Marrakech", "Atlas Mountains 4x4 Day Trip", 45, 8.0, "Adventure", "4x4 excursion through Berber villages and High Atlas valleys", "all"),
    ("Marrakech", "Traditional Hammam & Argan Massage", 25, 2.0, "Adventure", "Authentic Moroccan bath ritual in a neighbourhood hammam", "couple"),
    ("Marrakech", "Moroccan Cooking Class", 40, 4.0, "Food", "Morning market visit then cook tagine and pastilla with a local family", "couple"),

    # Auckland
    ("Auckland", "Sky Tower Observation Deck", 32, 1.5, "Sightseeing", "360 degree views from the Southern Hemisphere's tallest structure", "all"),
    ("Auckland", "Waiheke Island Wine & Beach Day", 50, 8.0, "Food", "Ferry to the island of wine with top estate tastings and beaches", "couple"),
    ("Auckland", "Hobbiton Movie Set Tour", 89, 4.0, "Entertainment", "Visit the real Shire from Lord of the Rings in rural Matamata", "all"),
    ("Auckland", "Rangitoto Island Hike", 25, 5.0, "Nature", "Ferry and hike to the dormant volcanic island in the Hauraki Gulf", "all"),
    ("Auckland", "Viaduct Harbour Waterfront Walk", 0, 2.0, "Sightseeing", "Waterfront precinct with superyachts, restaurants and bars", "all"),
    ("Auckland", "Waitomo Glowworm Caves", 55, 5.0, "Nature", "Boat through a limestone cave lit by thousands of bioluminescent glowworms", "all"),

    # Toronto
    ("Toronto", "CN Tower EdgeWalk", 225, 1.5, "Adventure", "Walk on the outside ledge of the CN Tower 356m above Toronto", "solo"),
    ("Toronto", "Royal Ontario Museum", 23, 3.0, "Culture", "Canada's largest museum with 13 million artefacts", "all"),
    ("Toronto", "Distillery District & St. Lawrence Market", 0, 2.5, "Food", "Victorian industrial area with artisan food, craft beer and galleries", "all"),
    ("Toronto", "Toronto Islands Ferry & Beach", 9, 4.0, "Nature", "Car-free island park with beaches, bike rentals and city skyline views", "all"),
    ("Toronto", "Niagara Falls Day Trip", 50, 8.0, "Nature", "Canada's most famous natural landmark — boat tour gets you close", "all"),
    ("Toronto", "Kensington Market & Chinatown Walk", 0, 2.0, "Culture", "Bohemian neighbourhood with vintage shops, global food and street art", "all"),

    # Ulaanbaatar
    ("Ulaanbaatar", "Gandan Monastery", 2, 1.5, "Culture", "Mongolia's largest active Buddhist monastery with 26m gold Buddha", "all"),
    ("Ulaanbaatar", "National Museum of Mongolia", 5, 2.0, "Culture", "Covers Mongol Empire history and traditional nomadic culture", "all"),
    ("Ulaanbaatar", "Genghis Khan Statue Complex", 8, 3.0, "Sightseeing", "40m equestrian statue — world's largest equestrian statue", "all"),
    ("Ulaanbaatar", "Ger Camp Overnight (Terelj Park)", 60, 24.0, "Adventure", "Stay in a traditional felt tent in the Mongolian steppe with horse riding", "all"),
    ("Ulaanbaatar", "Naadam Festival (Jul 11-13 only)", 10, 5.0, "Culture", "National festival with horse racing, archery and wrestling", "all"),
    ("Ulaanbaatar", "Narantuul Black Market", 0, 2.0, "Shopping", "Mongolia's largest outdoor market for cashmere, del robes and crafts", "all"),
]


def seed():
    db = sqlite3.connect(DB_PATH)

    db.execute("DROP TABLE IF EXISTS iata_codes")
    db.execute("""
        CREATE TABLE iata_codes (
            city TEXT PRIMARY KEY,
            iata_code TEXT NOT NULL
        )
    """)
    db.executemany("INSERT INTO iata_codes VALUES (?, ?)", IATA_CODES)

    db.execute("DROP TABLE IF EXISTS city_activities")
    db.execute("""
        CREATE TABLE city_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            name TEXT NOT NULL,
            cost_usd REAL DEFAULT 0,
            duration_hours REAL,
            category TEXT,
            description TEXT,
            best_for TEXT
        )
    """)
    db.executemany(
        "INSERT INTO city_activities (city, name, cost_usd, duration_hours, category, description, best_for) VALUES (?,?,?,?,?,?,?)",
        ACTIVITIES,
    )

    db.commit()
    db.close()
    print(f"Done — seeded {len(IATA_CODES)} IATA codes and {len(ACTIVITIES)} activities.")


if __name__ == "__main__":
    seed()

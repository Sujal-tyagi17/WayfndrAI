from __future__ import annotations

import json
import math
import os
from copy import deepcopy
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


NOMINATIM_BASE = "https://nominatim.openstreetmap.org"
OPEN_METEO_BASE = "https://api.open-meteo.com/v1/forecast"
OVERPASS_BASE = "https://overpass-api.de/api/interpreter"
WIKIPEDIA_SUMMARY_BASE = "https://en.wikipedia.org/api/rest_v1/page/summary"

HTTP_TIMEOUT = 20.0
OVERPASS_CACHE: dict[tuple, list[dict[str, Any]]] = {}


def _get_json(url: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> Any:
    query = f"?{urlencode(params)}" if params else ""
    request = Request(f"{url}{query}", headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Accept-Language": "en", **(headers or {})})
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_form(url: str, data: dict[str, Any], headers: dict[str, str] | None = None) -> Any:
    body = urlencode(data).encode("utf-8")
    request_headers = {"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    request = Request(url, data=body, headers=request_headers, method="POST")
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict[str, Any]) -> Any:
    body = json.dumps(payload).encode("utf-8")
    request = Request(url, data=body, headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _weather_code_label(code: int) -> str:
    mapping = {
        0: ("Clear sky", "☀️"),
        1: ("Mainly clear", "🌤️"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Fog", "🌫️"),
        48: ("Depositing rime fog", "🌫️"),
        51: ("Light drizzle", "🌦️"),
        53: ("Moderate drizzle", "🌦️"),
        61: ("Light rain", "🌧️"),
        63: ("Moderate rain", "🌧️"),
        65: ("Heavy rain", "⛈️"),
        71: ("Light snow", "❄️"),
        73: ("Moderate snow", "❄️"),
        75: ("Heavy snow", "❄️"),
        95: ("Thunderstorm", "⛈️"),
    }
    return mapping.get(code, ("Mixed conditions", "🌦️"))


def _budget_multiplier(budget: str) -> float:
    return {"economy": 0.82, "mid-range": 1.0, "luxury": 1.55}.get(budget.lower(), 1.0)


def _style_bias(style: str) -> str:
    normalized = style.lower()
    if "adventure" in normalized:
        return "Adventure"
    if "relaxed" in normalized:
        return "Relaxed"
    if "family" in normalized:
        return "Family"
    return "Cultural"


CITY_FALLBACKS = {
    "london": {
        "hotels": [
            ("The Savoy", 450, 5, ["Free Wi-Fi", "Pool", "Luxury Spa", "Butler Service"]),
            ("The Ritz London", 600, 5, ["Michelin Restaurant", "Free Wi-Fi", "Valet Parking"]),
            ("CitizenM Tower of London", 160, 4, ["Free Wi-Fi", "Rooftop Bar", "Modern Rooms"]),
            ("Premier Inn London County Hall", 110, 3, ["Free Wi-Fi", "Family Rooms", "On-site Restaurant"]),
            ("Soho Hostel", 45, 2, ["Shared Lounge", "Free Wi-Fi", "Bar"]),
            ("Park Plaza Westminster Bridge", 240, 4, ["Indoor Pool", "Spa", "Gym", "Big Ben Views"])
        ],
        "attractions": [
            ("British Museum", "Cultural", "A world-renowned museum dedicated to human history, art, and culture."),
            ("Tower of London", "Cultural", "Historic castle on the north bank of the River Thames housing the Crown Jewels."),
            ("London Eye", "Sightseeing", "Giant Ferris wheel on the South Bank of the River Thames with panoramic city views."),
            ("Hyde Park", "Leisure", "One of the largest Royal Parks of London, featuring the Serpentine lake."),
            ("Tate Modern", "Cultural", "Britain's national gallery of international modern and contemporary art."),
            ("Westminster Abbey", "Cultural", "Historic, gothic abbey church of coronation and burial for British monarchs."),
            ("Covent Garden", "Leisure", "Bustling shopping and entertainment hub with street performers and markets."),
            ("Tower Bridge", "Sightseeing", "Iconic Victorian suspension bridge with glass-floor walkways and history exhibits."),
            ("Science Museum", "Family", "Interactive science museum featuring rockets, steam engines, and technology displays."),
            ("Warner Bros. Studio Tour", "Adventure", "The Making of Harry Potter, featuring authentic sets, costumes, and props."),
            ("Kew Gardens", "Relaxed", "Vast botanical gardens containing the world's largest collection of living plants."),
            ("Thames River Cruise", "Adventure", "A scenic boat tour along the River Thames showing London's major landmarks.")
        ]
    },
    "tokyo": {
        "hotels": [
            ("Park Hyatt Tokyo", 550, 5, ["Indoor Pool", "Luxury Spa", "Rooftop Bar", "Free Wi-Fi"]),
            ("Hotel Gracery Shinjuku", 150, 4, ["Godzilla View", "Free Wi-Fi", "Central Location"]),
            ("Shibuya Excel Hotel Tokyu", 220, 4, ["Panoramic Views", "Free Wi-Fi", "Direct Shibuya Access"]),
            ("APA Hotel Shinjuku Kabukicho", 90, 3, ["Onsen Style Bath", "Free Wi-Fi", "Compact Rooms"]),
            ("Capsule Hotel Anshin Oyado", 45, 2, ["Capsule Bed", "Free Wi-Fi", "Spa", "Shared Bath"]),
            ("The Ritz-Carlton Tokyo", 700, 5, ["Michelin Dining", "Free Wi-Fi", "Panoramic Spa"])
        ],
        "attractions": [
            ("Senso-ji Temple", "Cultural", "Tokyo's oldest and most iconic Buddhist temple located in Asakusa."),
            ("Shibuya Crossing", "Sightseeing", "The world's busiest pedestrian scramble intersection, surrounded by neon lights."),
            ("Tokyo Skytree", "Sightseeing", "The tallest structure in Japan, offering breathtaking 360-degree views."),
            ("Shinjuku Gyoen National Garden", "Leisure", "A large park with beautiful Japanese traditional, English, and French gardens."),
            ("Ghibli Museum", "Cultural", "A whimsical museum showcasing the animation and work of Studio Ghibli."),
            ("Meiji Jingu Shrine", "Cultural", "A peaceful Shinto shrine surrounded by a dense forest in Shibuya."),
            ("Tsukiji Outer Market", "Leisure", "A bustling market with fresh seafood stalls, street food, and kitchenware."),
            ("Tokyo Tower", "Sightseeing", "Eiffel Tower-inspired communications and observation tower painted white and orange."),
            ("Ueno Park & Zoo", "Family", "Large public park with museums, temples, cherry blossoms, and giant pandas."),
            ("Tokyo Disneyland", "Adventure", "A world-class theme park featuring classic Disney attractions and themed lands."),
            ("teamLab Planets", "Relaxed", "A digital art museum where visitors walk through water and immersive light installations."),
            ("Mount Takao Hiking", "Adventure", "A scenic mountain near Tokyo with cable cars, temples, and hiking trails.")
        ]
    },
    "delhi": {
        "hotels": [
            ("The Leela Palace New Delhi", 350, 5, ["Rooftop Pool", "Luxury Spa", "Fine Dining", "Free Wi-Fi"]),
            ("Taj Mahal Hotel New Delhi", 300, 5, ["Historic Luxury", "Free Wi-Fi", "Landscaped Pool"]),
            ("The Lalit New Delhi", 140, 4, ["Spa", "Gym", "Central Location", "Nightclub"]),
            ("Bloomrooms @ Janpath", 80, 3, ["Clean Minimalist Rooms", "Free Wi-Fi", "Cafe"]),
            ("Smyle Inn Hostel", 25, 2, ["Backpacker Lounge", "Free Wi-Fi", "Near Railway Station"]),
            ("ITC Maurya New Delhi", 280, 5, ["Award-winning Dining", "Luxury Spa", "Outdoor Pool"])
        ],
        "attractions": [
            ("Red Fort", "Cultural", "Historic 17th-century Mughal fortress built of massive red sandstone."),
            ("Qutub Minar", "Cultural", "A 73-meter towering minaret built in 1193, surrounded by ancient ruins."),
            ("India Gate", "Sightseeing", "A majestic triumphal arch war memorial located on the Rajpath."),
            ("Lodhi Gardens", "Leisure", "A beautiful city park containing historic tombs and architectural ruins."),
            ("National Museum", "Cultural", "India's premier museum showcasing history, art, and archaeological treasures."),
            ("Humayun's Tomb", "Cultural", "The magnificent garden tomb of the Mughal Emperor Humayun, built in 1570."),
            ("Chandni Chowk", "Leisure", "One of Old Delhi's oldest and busiest markets, famous for street food and spices."),
            ("Lotus Temple", "Sightseeing", "A stunning flowerlike Bahá'í House of Worship famous for its architecture."),
            ("National Zoological Park", "Family", "Spacious zoo featuring white tigers, elephants, and native Indian wildlife."),
            ("Kingdom of Dreams", "Adventure", "A grand entertainment and theatrical hub celebrating Indian culture."),
            ("Garden of Five Senses", "Relaxed", "A peaceful public park designed to stimulate the five senses with sculpture and flora."),
            ("Sanjay Van Forest Trek", "Adventure", "A lush, sprawling forest area in South Delhi popular for nature walks and birdwatching.")
        ]
    },
    "paris": {
        "hotels": [
            ("The Ritz Paris", 800, 5, ["Historic Luxury", "Indoor Pool", "Michelin Dining", "Free Wi-Fi"]),
            ("Pullman Paris Tour Eiffel", 280, 4, ["Eiffel Tower View", "Fitness Center", "Free Wi-Fi"]),
            ("Hotel Regina Louvre", 240, 4, ["Classic French Decor", "Opposite Louvre Museum", "Free Wi-Fi"]),
            ("Hotel de Oceanie", 130, 3, ["Quiet Courtyard", "Free Wi-Fi", "Modern Rooms"]),
            ("Les Piaules Hostel", 45, 2, ["Rooftop Bar", "Shared Rooms", "Free Wi-Fi"]),
            ("Le Bristol Paris", 900, 5, ["Rooftop Pool", "Michelin Dining", "Luxury Gardens"])
        ],
        "attractions": [
            ("Eiffel Tower", "Sightseeing", "Iconic 19th-century iron lattice tower on the Champ de Mars, offering city views."),
            ("Louvre Museum", "Cultural", "The world's largest art museum, home to the Mona Lisa and Venus de Milo."),
            ("Arc de Triomphe", "Sightseeing", "Famous monumental arch honoring those who fought for France, at the Champs-Élysées."),
            ("Jardin du Luxembourg", "Leisure", "Beautiful 17th-century palace gardens featuring lawns, fountains, and statues."),
            ("Musée d'Orsay", "Cultural", "Renowned museum showcasing French Impressionist and Post-Impressionist art."),
            ("Notre-Dame Cathedral", "Cultural", "Historic gothic cathedral famous for its gargoyles and architectural grandeur."),
            ("Montmartre & Sacré-Cœur", "Leisure", "Hillside bohemian artistic quarter topped by the white dome basilica."),
            ("Palace of Versailles", "Cultural", "Grand royal palace outside Paris with spectacular hall of mirrors and gardens."),
            ("Jardin des Plantes & Menagerie", "Family", "Main botanical garden of France with historic glasshouses and a small zoo."),
            ("Disneyland Paris", "Adventure", "Magical theme park resort featuring classic Disney rides, shows, and parades."),
            ("Tuileries Garden", "Relaxed", "Peaceful public garden between the Louvre and Place de la Concorde."),
            ("Seine River Cruise", "Adventure", "A scenic boat tour along the Seine River showing Paris's historic monuments.")
        ]
    },
    "new york": {
        "hotels": [
            ("The Plaza Hotel", 750, 5, ["Historic Luxury", "Butler Service", "Free Wi-Fi"]),
            ("Arlo NoMad", 190, 4, ["Rooftop Bar", "Compact Modern Rooms", "Free Wi-Fi"]),
            ("Pod 39 Hotel", 120, 3, ["Rooftop Lounge", "Playroom", "Free Wi-Fi"]),
            ("Freehand New York", 150, 4, ["Hip Design", "Multiple Bars", "Free Wi-Fi"]),
            ("Chelsea International Hostel", 45, 2, ["Free Wi-Fi", "Shared Courtyard", "Kitchen Access"]),
            ("The Ritz-Carlton Central Park", 850, 5, ["Central Park Views", "Luxury Spa", "Michelin Dining"])
        ],
        "attractions": [
            ("Statue of Liberty", "Sightseeing", "Iconic colossal neoclassical sculpture on Liberty Island in New York Harbor."),
            ("Central Park", "Leisure", "Sprawling urban park with paths, lakes, zoo, and theatrical events."),
            ("Empire State Building", "Sightseeing", "Famous 102-story Art Deco skyscraper in Midtown Manhattan."),
            ("Metropolitan Museum of Art", "Cultural", "One of the world's largest and finest art museums, situated on Museum Mile."),
            ("Broadway Theatre District", "Cultural", "Famous district of theatrical performances and musicals."),
            ("Times Square", "Sightseeing", "Bustling, neon-lit hub of the theater district and street performers."),
            ("High Line", "Leisure", "Elevated linear park, greenway, and rail trail on a former rail line."),
            ("9/11 Memorial & Museum", "Cultural", "Tribute to the victims of the 2001 attacks, set in the footprints of the Twin Towers."),
            ("Bronx Zoo", "Family", "One of the largest metropolitan zoos in the world, with diverse animal habitats."),
            ("Coney Island Amusement Park", "Adventure", "Historic seaside resort with rollercoasters, boardwalk, and carnival atmosphere."),
            ("Brooklyn Botanic Garden", "Relaxed", "Peaceful botanical garden with cherry blossoms, rose gardens, and glasshouses."),
            ("Rockefeller Center Tour", "Adventure", "A tour of the historic Art Deco complex, home to NBC studios and Top of the Rock.")
        ]
    },
    "chennai": {
        "hotels": [
            ("The Taj Coromandel Chennai", 220, 5, ["Luxury Spa", "Fine Dining", "Outdoor Pool", "Free Wi-Fi"]),
            ("The Leela Palace Chennai", 280, 5, ["Sea Views", "Outdoor Pool", "Luxury Spa", "Free Wi-Fi"]),
            ("ITC Grand Chola Chennai", 320, 5, ["Colossal Luxury Palace", "Multiple Pools", "Award Dining"]),
            ("Residency Towers Chennai", 110, 4, ["Rooftop Bar", "Spa", "Central Location"]),
            ("Zostel Chennai", 20, 2, ["Backpacker Vibes", "Free Wi-Fi", "Shared Lounge"]),
            ("Treebo Trend Center Point", 45, 3, ["Clean Comfort", "Free Breakfast", "Free Wi-Fi"])
        ],
        "attractions": [
            ("Marina Beach", "Leisure", "The longest natural urban beach in the country, along the Bay of Bengal."),
            ("Kapaleeshwarar Temple", "Cultural", "A historic 7th-century Hindu temple dedicated to Lord Shiva, in Mylapore."),
            ("San Thome Basilica", "Cultural", "A neo-gothic Catholic basilica built over the tomb of St. Thomas."),
            ("Guindy National Park", "Leisure", "One of the few national parks situated inside a city, featuring deer and birds."),
            ("Government Museum", "Cultural", "A multi-department museum of history, archaeology, and bronze galleries."),
            ("Fort St. George", "Cultural", "The first English fortress in India, housing a museum of colonial history."),
            ("Santhome Beach Promenade", "Leisure", "A beautiful seaside promenade popular for evening strolls."),
            ("Valluvar Kottai", "Sightseeing", "A monument dedicated to the classical Tamil poet and philosopher Thiruvalluvar."),
            ("Arignar Anna Zoological Park", "Family", "A massive modern zoo housing diverse wildlife, safari parks, and birds."),
            ("MGM Dizzee World", "Adventure", "A popular amusement park with exciting rides and water slides."),
            ("Semmozhi Poonga Botanical Garden", "Relaxed", "A quiet botanical garden in the city center with rare plants and fountains."),
            ("Muttukadu Boat House", "Adventure", "A scenic backwater boat house offering water sports and speed boat rides.")
        ]
    },
    "rome": {
        "hotels": [
            ("Hotel de Russie Rome", 650, 5, ["Private Gardens", "Luxury Spa", "Outdoor Dining", "Free Wi-Fi"]),
            ("Rome Cavalieri Waldorf Astoria", 400, 5, ["Panoramic Views", "3-Star Michelin Restaurant", "Pools"]),
            ("The Hoxton Rome", 180, 4, ["Stylish Modern Design", "Free Wi-Fi", "Restaurant & Bar"]),
            ("Hotel Santa Maria", 140, 3, ["Charming Courtyard", "Free Wi-Fi", "Trastevere District"]),
            ("Generator Rome Hostel", 45, 2, ["Modern Shared Rooms", "Free Wi-Fi", "Bustling Bar"]),
            ("Starhotels Metropole", 200, 4, ["Central Location", "Gym", "Comfortable Family Rooms"])
        ],
        "attractions": [
            ("Colosseum", "Cultural", "The iconic ancient amphitheater famous for gladiatorial contests."),
            ("Vatican Museums & Sistine Chapel", "Cultural", "Immense collection of art, featuring Michelangelo's famous ceiling frescos."),
            ("Trevi Fountain", "Sightseeing", "Stunning Baroque fountain where throwing a coin ensures a return to Rome."),
            ("Pantheon", "Cultural", "Ancient Roman temple famous for its massive concrete dome and open oculus."),
            ("Roman Forum", "Cultural", "Sprawling ruins of ancient temples, government buildings, and markets."),
            ("Villa Borghese Gardens", "Leisure", "Large landscape gardens with museum, lake, and walking paths."),
            ("Piazza Navona", "Sightseeing", "Elegant square featuring fountains, outdoor cafes, and street artists."),
            ("St. Peter's Basilica", "Cultural", "The largest and most grand church in Christendom, designed by Michelangelo."),
            ("Bioparco di Roma", "Family", "Historic zoo inside the Villa Borghese gardens."),
            ("Ostia Antica Ruins", "Adventure", "Large archaeological site of the ancient harbour city of Rome."),
            ("Gianicolo Hill Park", "Relaxed", "A quiet park offering panoramic sunset views over Rome's rooftops."),
            ("Tiber River Boat Tour", "Adventure", "A scenic cruise showing Rome's historic bridges and monuments from the river.")
        ]
    },
    "sydney": {
        "hotels": [
            ("Park Hyatt Sydney", 750, 5, ["Opera House Views", "Rooftop Pool", "Luxury Spa"]),
            ("The Fullerton Hotel Sydney", 260, 5, ["Historic Post Office", "Free Wi-Fi", "Central Location"]),
            ("Ovolo 1888 Darling Harbour", 190, 4, ["Industrial Chic", "Free Mini Bar", "Free Wi-Fi"]),
            ("Sydney Harbour YHA", 55, 2, ["Opera House Views Rooftop", "Free Wi-Fi", "Shared Kitchen"]),
            ("The Grace Hotel", 160, 4, ["Neo-Gothic Architecture", "Indoor Lap Pool", "Gym"]),
            ("ibis budget Sydney Airport", 95, 3, ["Affordable Comfort", "Close to Terminals", "Free Wi-Fi"])
        ],
        "attractions": [
            ("Sydney Opera House", "Cultural", "World-famous multi-venue performing arts centre in Sydney Harbour."),
            ("Sydney Harbour Bridge Climb", "Adventure", "Scale the heights of the iconic Sydney bridge for spectacular vistas."),
            ("Bondi to Coogee Coastal Walk", "Leisure", "Stunning cliffside coastal walk passing sandy beaches and rock pools."),
            ("Taronga Zoo", "Family", "Beautiful harborside zoo housing exotic and native Australian wildlife."),
            ("Royal Botanic Garden", "Relaxed", "Lush heritage botanical garden wrapped around Farm Cove."),
            ("Darling Harbour", "Sightseeing", "Bustling waterfront pedestrian precinct with dining, museums, and aquarium."),
            ("Manly Ferry Ride", "Sightseeing", "A scenic ferry ride from Circular Quay to the beachside suburb of Manly."),
            ("Art Gallery of New South Wales", "Cultural", "Sydney's leading art museum displaying classical, modern, and indigenous art."),
            ("Blue Mountains Day Trip", "Adventure", "Explore dramatic cliffs, eucalyptus forests, and the Three Sisters rock formation."),
            ("Hyde Park Barracks", "Cultural", "UNESCO World Heritage site detailing the history of early Australian convict life."),
            ("Watsons Bay Sunset View", "Relaxed", "A historic fishing village offering fresh seafood and clifftop harbor sunset views."),
            ("Featherdale Sydney Wildlife Park", "Family", "Hands-on wildlife park where visitors can meet koalas and feed kangaroos.")
        ]
    },
    "bali": {
        "hotels": [
            ("Ayana Resort and Spa Bali", 380, 5, ["Rock Bar Access", "Infinity Pools", "Private Beach", "Spa"]),
            ("Alila Seminyak Bali", 320, 5, ["Beachfront Resort", "Sunset Terrace", "Luxury Wellness"]),
            ("Ubud Hanging Gardens", 450, 5, ["Famous Split-Level Pool", "Jungle Views", "Luxury Villas"]),
            ("The Haven Bali Seminyak", 75, 4, ["Modern Comforts", "Walk to Seminyak Beach", "Pool Access"]),
            ("Seminyak Beach Hostel", 20, 2, ["Backpacker Hub", "Free Wi-Fi", "Shared Pool"]),
            ("Green Garden Hotel Kuta", 40, 3, ["Quiet Spa Resort", "Family Suites", "Walk to Kuta Beach"])
        ],
        "attractions": [
            ("Tanah Lot Temple", "Cultural", "Historic offshore Shinto-like temple set on an iconic wave-swept rock."),
            ("Ubud Sacred Monkey Forest", "Leisure", "Sanctuary and natural jungle habitat populated by Balinese long-tailed monkeys."),
            ("Uluwatu Temple Cliff Walk", "Cultural", "Magnificent clifftop sea temple offering traditional Kecak fire dance shows."),
            ("Tegallalang Rice Terraces", "Sightseeing", "Scenic, terraced hillside rice paddies with valleys and palm trees."),
            ("Mount Batur Sunrise Trek", "Adventure", "An early morning hike up an active volcano to watch the sunrise."),
            ("Tegenungan Waterfall", "Leisure", "Lush jungle waterfall featuring swimming pools and scenic viewpoints."),
            ("Garuda Wisnu Kencana", "Cultural", "A massive cultural park featuring a colossal 120m statue of Lord Vishnu."),
            ("Waterbom Bali Waterpark", "Family", "World-class water slides and lazy rivers set in tropical gardens."),
            ("Sanur Beach Cycling", "Relaxed", "A quiet, paved seaside cycling path alongside calm reef-protected beaches."),
            ("Nusa Penida Day Tour", "Adventure", "A boat trip to see Kelingking Beach and broken cliffs on Nusa Penida."),
            ("Campuhan Ridge Walk Ubud", "Relaxed", "A scenic, paved walking trail over green valleys and hills in Ubud."),
            ("Jatiluwih Rice Fields", "Sightseeing", "Vast UNESCO-listed traditional rice farming landscapes and scenery.")
        ]
    },
    "singapore": {
        "hotels": [
            ("Marina Bay Sands", 550, 5, ["World's Largest Infinity Pool", "SkyPark", "Luxury Dining"]),
            ("Raffles Hotel Singapore", 700, 5, ["Legendary Colonial Luxury", "Butler Service", "Historic Bar"]),
            ("Carlton Hotel Singapore", 180, 4, ["Central Location", "Outdoor Pool", "Executive Club"]),
            ("Lloyd's Inn Singapore", 130, 3, ["Minimalist Garden Hotel", "Free Wi-Fi", "Quiet Oasis"]),
            ("The Pod Boutique Capsule Hotel", 45, 2, ["Capsule Comforts", "Shared Lounge", "Free Wi-Fi"]),
            ("Hotel Boss Singapore", 95, 3, ["Sky Terrace Pool", "Halal Restaurant", "Direct Bus Access"])
        ],
        "attractions": [
            ("Gardens by the Bay", "Sightseeing", "Colossal futuristic botanical park featuring Supertree groves and domes."),
            ("Marina Bay Sands SkyPark", "Sightseeing", "Giant boat-shaped observation deck looking over the entire city skyline."),
            ("Sentosa Island & Universal Studios", "Adventure", "Action-packed island resort with theme parks, beaches, and cable cars."),
            ("Singapore Botanic Gardens", "Leisure", "UNESCO-listed lush botanical sanctuary and National Orchid Garden."),
            ("Singapore Zoo & Night Safari", "Family", "World-famous open-concept wildlife parks showing nocturnal animals."),
            ("Chinatown Heritage Centre", "Cultural", "Historic shop-houses detailing early Chinese immigrant lives and trade."),
            ("Little India & Sri Veeramakaliamman Temple", "Cultural", "Vibrant, historic neighborhood filled with spices, fabrics, and temples."),
            ("Jewel Changi Airport", "Sightseeing", "Architectural marvel featuring the world's tallest indoor waterfall and gardens."),
            ("MacRitchie Reservoir Treetop Walk", "Adventure", "Suspension bridge walk through the forest canopy of Singapore's central catchment."),
            ("Clarke Quay Boat Cruise", "Leisure", "A scenic evening boat cruise along the Singapore River by historic warehouses."),
            ("Merlion Park Promenade", "Sightseeing", "Iconic half-fish, half-lion statue looking out over Marina Bay."),
            ("Katong & Joo Chiat Peranakan Trail", "Cultural", "Explore colorful heritage shophouses and traditional Peranakan culture.")
        ]
    }
}


def get_city_fallbacks(query: str) -> dict[str, Any] | None:
    if not query:
        return None
    normalized = query.lower()
    for city_key in CITY_FALLBACKS:
        if city_key in normalized:
            return CITY_FALLBACKS[city_key]
    return None


def resolve_destination(destination_query: str) -> dict[str, Any]:
    import re
    cleaned = re.sub(r'[\(\[\{].*?[\)\]\}]', '', destination_query)
    cleaned = re.sub(r'\b[A-Z]{3}\b', '', cleaned)
    cleaned = cleaned.strip()

    payload = _get_json(
        f"{NOMINATIM_BASE}/search",
        params={"q": cleaned, "format": "jsonv2", "addressdetails": 1, "namedetails": 1, "limit": 1, "accept-language": "en"},
    )
    if not payload:
        raise ValueError(f'No live destination match found for "{destination_query}".')

    result = payload[0]
    address = result.get("address", {})
    namedetails = result.get("namedetails", {}) or {}
    english_name = (
        namedetails.get("name:en") or
        namedetails.get("int_name") or
        namedetails.get("alt_name:en") or
        namedetails.get("official_name:en") or
        namedetails.get("short_name:en")
    )
    name = english_name or result.get("name") or address.get("city") or address.get("town") or address.get("village") or destination_query
    country = address.get("country", "")
    lat = float(result["lat"])
    lon = float(result["lon"])

    summary = ""
    try:
      wiki = _get_json(f"{WIKIPEDIA_SUMMARY_BASE}/{name.replace(' ', '%20')}")
      summary = wiki.get("extract", "")
    except Exception:
      summary = result.get("display_name", "")

    return {
        "key": destination_query.strip().lower().replace(" ", "-"),
        "name": name,
        "country": country,
        "displayName": result.get("display_name", name),
        "summary": summary,
        "lat": lat,
        "lon": lon,
        "raw": result,
    }


def fetch_weather(lat: float, lon: float) -> dict[str, Any]:
    payload = _get_json(
        OPEN_METEO_BASE,
        params={
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min",
            "timezone": "auto",
        },
    )
    current = payload.get("current_weather", {})
    daily = payload.get("daily", {})
    code_label, icon = _weather_code_label(int(current.get("weathercode", 3)))

    forecast = []
    for idx, day in enumerate(daily.get("time", [])[:5]):
        day_code = int(daily.get("weathercode", [3])[idx])
        _, day_icon = _weather_code_label(day_code)
        forecast.append(
            {
                "day": date.fromisoformat(day).strftime("%a"),
                "temp": round(float(daily.get("temperature_2m_max", [current.get("temperature", 0)])[idx])),
                "cond": day_icon,
            }
        )

    return {
        "temp": f'{round(float(current.get("temperature", 0)))}°C',
        "condition": code_label,
        "icon": icon,
        "packAdvice": "Check local conditions before departure and pack layers suited to the forecast.",
        "forecast": forecast,
    }


def _overpass_query(lat: float, lon: float, radius_m: int, filters: list[str]) -> list[dict[str, Any]]:
    # Simple in-memory cache to prevent multiple heavy requests to Overpass API for the same location
    cache_key = (round(lat, 4), round(lon, 4), radius_m, tuple(sorted(filters)))
    if cache_key in OVERPASS_CACHE:
        import sys
        print(f"Overpass cache HIT for key: {cache_key}", file=sys.stderr)
        return OVERPASS_CACHE[cache_key]

    clauses = "\n".join([f'node(around:{radius_m},{lat},{lon})[{item}];' for item in filters])
    query = f"[out:json][timeout:15];({clauses});out center 25;"
    
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://z.overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]
    
    import sys
    for endpoint in endpoints:
        try:
            request = Request(
                endpoint,
                data=urlencode({"data": query}).encode("utf-8"),
                headers={"User-Agent": "WayfndrAI/1.0 (travel-planner)", "Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urlopen(request, timeout=HTTP_TIMEOUT) as response:
                payload = json.loads(response.read().decode("utf-8"))
            elements = payload.get("elements", [])
            if elements:
                # Cache results on success
                OVERPASS_CACHE[cache_key] = elements
                return elements
        except Exception as e:
            print(f"Overpass query failed on {endpoint} (radius={radius_m}): {e}", file=sys.stderr)
            
    return []


def _element_name(element: dict[str, Any]) -> str:
    tags = element.get("tags", {})
    english_name = (
        tags.get("name:en") or 
        tags.get("int_name") or 
        tags.get("alt_name:en") or 
        tags.get("official_name:en") or 
        tags.get("short_name:en")
    )
    if english_name:
        return english_name
    return tags.get("name") or tags.get("brand") or tags.get("operator") or "Unnamed location"


def fetch_hotels(lat: float, lon: float, budget: str, destination_name: str = "") -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 8000, ["tourism=hotel", "tourism=hostel", "tourism=guest_house", "tourism=apartment"])
    hotels = []
    budget_factor = _budget_multiplier(budget)
    
    if elements:
        for idx, element in enumerate(elements[:6], start=1):
            tags = element.get("tags", {})
            base_name = _element_name(element)
            level = tags.get("tourism", "hotel")
            base_price_usd = 55 if level == "hostel" else 130 if level == "guest_house" else 240 if level == "apartment" else 180
            price_usd = int(round(base_price_usd * budget_factor * 1.1))
            price_inr = int(price_usd * 83.0)
            hotels.append(
                {
                    "id": f"live-h-{idx}",
                    "name": base_name,
                    "type": "Economy" if price_usd < 120 else "Mid-range" if price_usd < 260 else "Luxury",
                    "price": price_inr,
                    "rating": round(3.8 + min(1.0, idx * 0.15), 1),
                    "stars": 5 if price_usd >= 300 else 4 if price_usd >= 180 else 3,
                    "image": None,
                    "amenities": [tag.replace("_", " ").title() for tag in sorted(tags.keys())[:4]] or ["Live listing"],
                    "tagline": f"Live accommodation listing near the destination center.",
                }
            )
            
    if not hotels:
        city_data = get_city_fallbacks(destination_name)
        if city_data and "hotels" in city_data:
            fallbacks = city_data["hotels"]
            for idx, (name, base_price_usd, stars, amenities) in enumerate(fallbacks, start=1):
                price_usd = int(round(base_price_usd * budget_factor))
                price_inr = int(price_usd * 83.0)
                hotels.append(
                    {
                        "id": f"fallback-h-{idx}",
                        "name": name,
                        "type": "Economy" if price_usd < 120 else "Mid-range" if price_usd < 260 else "Luxury",
                        "price": price_inr,
                        "rating": round(4.0 + min(0.9, idx * 0.1), 1),
                        "stars": stars,
                        "image": None,
                        "amenities": amenities,
                        "tagline": f"Premium fallback accommodation recommended in {destination_name}.",
                    }
                )
        else:
            fallbacks = [
                ("Grand Plaza Hotel", 150, 4, ["Free Wi-Fi", "Pool", "Room Service"]),
                ("Royal Regency Suites", 220, 4, ["Free Wi-Fi", "Gym", "Breakfast Included"]),
                ("The Landmark Boutique Hotel", 120, 3, ["Free Wi-Fi", "Central Location"]),
                ("Starlight Premium Resort", 350, 5, ["Spa", "Valet Parking", "Ocean View"]),
                ("Urban Explorer Hostel", 45, 2, ["Free Wi-Fi", "Shared Lounge", "Kitchen Access"]),
                ("Heritage Inn & Spa", 180, 4, ["Spa", "Restaurant", "Gardens"])
            ]
            for idx, (name, base_price_usd, stars, amenities) in enumerate(fallbacks, start=1):
                price_usd = int(round(base_price_usd * budget_factor))
                price_inr = int(price_usd * 83.0)
                hotels.append(
                    {
                        "id": f"fallback-h-{idx}",
                        "name": name,
                        "type": "Economy" if price_usd < 120 else "Mid-range" if price_usd < 260 else "Luxury",
                        "price": price_inr,
                        "rating": round(4.0 + min(0.9, idx * 0.1), 1),
                        "stars": stars,
                        "image": None,
                        "amenities": amenities,
                        "tagline": "Premium fallback accommodation recommended by WayfndrAI.",
                    }
                )
            
    return hotels


def fetch_attractions(lat: float, lon: float, destination_name: str = "") -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 10000, ["tourism=attraction", "tourism=museum", "tourism=viewpoint", "historic=monument", "leisure=park"])
    attractions = []
    
    if elements:
        for idx, element in enumerate(elements[:12], start=1):
            tags = element.get("tags", {})
            title = _element_name(element)
            category = "Sightseeing"
            if tags.get("tourism") == "museum":
                category = "Cultural"
            elif tags.get("leisure") == "park":
                category = "Leisure"
            attractions.append(
                {
                    "name": title,
                    "style": _style_bias(category),
                    "cost": 0,
                    "duration": "2 hours",
                    "desc": f'Live place listing from OpenStreetMap for {title}.',
                    "category": category,
                    "lat": element.get("lat") or element.get("center", {}).get("lat", lat),
                    "lon": element.get("lon") or element.get("center", {}).get("lon", lon),
                }
            )
            
    if not attractions:
        city_data = get_city_fallbacks(destination_name)
        if city_data and "attractions" in city_data:
            fallbacks = city_data["attractions"]
            for title, category, desc in fallbacks:
                attractions.append(
                    {
                        "name": title,
                        "style": _style_bias(category),
                        "cost": 0,
                        "duration": "2 hours",
                        "desc": desc,
                        "category": category,
                        "lat": lat,
                        "lon": lon,
                    }
                )
        else:
            fallbacks = [
                ("City Historic Quarter", "Cultural", "Historic streets and colonial architecture walking tour."),
                ("Central Botanic Park", "Leisure", "Lush botanical gardens with walking paths and scenic lake."),
                ("Metropolitan Art Museum", "Cultural", "World-class collection of classical and modern art masterpieces."),
                ("Skyline Observation Deck", "Sightseeing", "Breathtaking panoramic views over the entire city skyline."),
                ("Old Town Market Square", "Cultural", "Bustling local market filled with street food and handmade crafts."),
                ("Grand Cathedral", "Cultural", "Historic cathedral featuring magnificent stained glass and architecture."),
                ("Riverfront Promenade", "Leisure", "Scenic walk along the river lined with cafes and street performers."),
                ("Ancient Fortress Ruins", "Cultural", "Explore historic ruins offering panoramic views of the region."),
                ("National Science Center", "Family", "Interactive science exhibits and planetary simulations."),
                ("Adventure Theme Park", "Adventure", "Exciting roller coasters and entertainment for all ages."),
                ("Serenity Gardens & Tea House", "Relaxed", "A quiet Japanese-style garden featuring a premium tea ceremony."),
                ("Sunset Peak Trail", "Adventure", "A scenic hiking trail leading to a beautiful sunset vantage point.")
            ]
            for title, category, desc in fallbacks:
                attractions.append(
                    {
                        "name": title,
                        "style": _style_bias(category),
                        "cost": 0,
                        "duration": "2 hours",
                        "desc": desc,
                        "category": category,
                        "lat": lat,
                        "lon": lon,
                    }
                )
            
    return attractions


def fetch_airports(lat: float, lon: float) -> list[dict[str, Any]]:
    elements = _overpass_query(lat, lon, 80000, ["aeroway=aerodrome", "aeroway=airport"])
    airports = []
    
    if elements:
        for idx, element in enumerate(elements[:10], start=1):
            tags = element.get("tags", {})
            code = tags.get("iata") or tags.get("icao") or f"AIR{idx:02d}"
            airports.append(
                {
                    "name": _element_name(element),
                    "code": code,
                    "lat": element.get("lat") or element.get("center", {}).get("lat", lat),
                    "lon": element.get("lon") or element.get("center", {}).get("lon", lon),
                }
            )
            
    if not airports:
        airports.append(
            {
                "name": "Central International Airport",
                "code": "APX",
                "lat": lat + 0.15,
                "lon": lon - 0.15,
            }
        )
        
    return airports


def fetch_flights(origin: dict[str, Any], destination_airport: dict[str, Any], budget: str) -> list[dict[str, Any]]:
    distance_km = _haversine_km(origin["lat"], origin["lon"], destination_airport["lat"], destination_airport["lon"])
    base_price_usd = max(110, int(distance_km * 0.42))
    budget_factor = _budget_multiplier(budget)
    price_inr = int(base_price_usd * budget_factor * 83.0)
    return [
        {
            "id": "live-f-1",
            "carrier": "Live flight estimate",
            "logo": "✈️",
            "price": price_inr,
            "duration": f"{max(2, int(distance_km / 850))}h {int((distance_km % 850) / 14)}m",
            "type": "Live estimate",
            "time": "Available after provider connection",
            "class": budget.title(),
            "rating": 4.0,
        }
    ]


def _airport_pick(airports: list[dict[str, Any]], lat: float, lon: float) -> dict[str, Any]:
    if not airports:
        return {"name": "Nearest airport", "code": None, "lat": lat, "lon": lon}
    return sorted(airports, key=lambda airport: _haversine_km(lat, lon, airport["lat"], airport["lon"]))[0]


def _pick_activity_pool(attractions: list[dict[str, Any]], style: str) -> list[dict[str, Any]]:
    chosen = [item for item in attractions if item.get("style") == _style_bias(style)]
    return chosen if chosen else attractions[:]


def get_padding_activities(city_name: str, count: int) -> list[dict[str, Any]]:
    generic_activities = [
        ("Traditional Local Lunch", "Dining", "Sample authentic local dishes at a highly-rated traditional eatery."),
        ("Neighborhood Walking Tour", "Sightseeing", "Walk through historic streets to discover hidden architecture and local stories."),
        ("Shopping at Local Bazaar", "Leisure", "Browse unique souvenirs, handmade crafts, and regional specialties."),
        ("Scenic Sunset Viewpoint", "Sightseeing", "Relax and watch the sunset from a popular local vantage point."),
        ("Dinner & Cultural Evening", "Dining", "Enjoy a delicious dinner accompanied by local music or traditional performances."),
        ("Morning Cafe & People Watching", "Leisure", "Start the day relaxing at a cozy cafe, enjoying regional coffee or tea."),
        ("Historic Downtown Stroll", "Sightseeing", "Discover the city's main squares, statues, and historic landmarks on foot."),
        ("Street Food Culinary Adventure", "Dining", "Embark on a guided taste-testing tour of the city's famous street delicacies."),
        ("Modern Shopping District", "Leisure", "Explore contemporary shopping malls, fashion boutiques, and modern plazas."),
        ("Artisanal Crafts Workshop", "Cultural", "Meet local artisans and watch traditional crafting techniques in action."),
        ("Evening Promenade Walk", "Leisure", "Stroll along the city's popular evening pathway, enjoying the lively atmosphere."),
        ("Local Park & Garden Relaxation", "Leisure", "Take a peaceful break under the trees in one of the city's lovely public parks."),
        ("Museum of Local History", "Cultural", "Explore exhibits detailing the rich historical heritage and artifacts of the region."),
        ("Panoramic Rooftop Lounge", "Dining", "Sip local drinks while enjoying panoramic, high-altitude views of the city."),
        ("Botanical Conservatory Visit", "Leisure", "Walk through beautiful glasshouses featuring tropical plants and exotic flowers."),
        ("Historic Landmark Photo-op", "Sightseeing", "Capture memories at one of the city's most photographed historical landmarks."),
        ("Traditional Tea & Dessert Ceremony", "Cultural", "Indulge in a local tea or coffee tasting paired with traditional sweet treats."),
        ("Local Market Fresh Food Tour", "Dining", "Visit a bustling food market to sample freshly harvested fruits and regional snacks."),
        ("Art Gallery & Exhibition Walk", "Cultural", "Browse collections of local contemporary painters, sculptors, and designers."),
        ("Scenic Riverfront Stroll", "Leisure", "Enjoy a scenic walk along the waterfront lined with boats and bustling harbors."),
        ("Folk Music & Performance Show", "Cultural", "Witness a live showcase of traditional dance, folklore, and instruments."),
        ("Local Souvenir & Gift Hunt", "Leisure", "Find authentic local goods, spices, and clothing to take back home."),
        ("Old Quarters Exploration", "Sightseeing", "Get lost in the charm of the city's oldest alleys and traditional storefronts."),
        ("Scenic Bridge Crossing", "Sightseeing", "Cross the city's famous bridge to enjoy river views and historic monuments."),
        ("Cozy Local Bakery Visit", "Dining", "Treat yourself to fresh baked goods and regional pastries at a beloved local bakery.")
    ]
    
    padded = []
    for i in range(count):
        title_suffix, category, desc_template = generic_activities[i % len(generic_activities)]
        padded.append({
            "name": f"{city_name} {title_suffix}",
            "style": _style_bias(category),
            "cost": 0,
            "duration": "2 hours",
            "desc": desc_template,
            "category": category,
            "lat": None,
            "lon": None
        })
    return padded


def build_itinerary(destination: dict[str, Any], style: str, duration_days: int, attractions: list[dict[str, Any]], departure_date: str | None = None) -> tuple[list[dict[str, Any]], int]:
    # Deduplicate attractions by name to ensure no repeats
    seen_names = set()
    unique_attractions = []
    for item in attractions:
        name = item.get("name")
        if name and name not in seen_names and name != f"Explore {destination['name']}":
            seen_names.add(name)
            unique_attractions.append(item)
            
    # Filter based on style preference to prioritize them
    style_prioritized = [item for item in unique_attractions if item.get("style") == _style_bias(style)]
    style_other = [item for item in unique_attractions if item.get("style") != _style_bias(style)]
    
    # Combined pool prioritizing the chosen style first, then other styles
    pool = style_prioritized + style_other
    
    # We need exactly duration_days * 3 activities
    required_count = duration_days * 3
    if len(pool) < required_count:
        missing_count = required_count - len(pool)
        padding = get_padding_activities(destination["name"], missing_count)
        pool.extend(padding)
        
    # Parse departure date or default to tomorrow
    if not departure_date:
        departure_date = (date.today() + timedelta(days=1)).isoformat()
    try:
        start_date = date.fromisoformat(departure_date)
    except Exception:
        start_date = date.today() + timedelta(days=1)

    daily_itinerary: list[dict[str, Any]] = []
    activity_cost = 0
    
    for day_number in range(1, duration_days + 1):
        idx_base = (day_number - 1) * 3
        primary = pool[idx_base]
        secondary = pool[idx_base + 1]
        tertiary = pool[idx_base + 2]
        
        day_date = start_date + timedelta(days=day_number - 1)
        date_label = day_date.strftime("%a, %b %d") # E.g. "Mon, Jun 08"
        date_full = day_date.strftime("%B %d, %Y") # E.g. "June 08, 2026"

        daily_itinerary.append(
            {
                "day": day_number,
                "dateLabel": date_label,
                "dateFull": date_full,
                "title": f"Day {day_number}: {style} Highlights",
                "events": [
                    {"time": "09:00 AM", "title": primary["name"], "desc": primary.get("desc", "A live travel experience."), "cost": primary.get("cost", 0), "duration": primary.get("duration", "2 hours"), "category": primary.get("category", "Sightseeing"), "primary": True},
                    {"time": "01:00 PM", "title": secondary["name"], "desc": secondary.get("desc", "A live travel experience."), "cost": secondary.get("cost", 0), "duration": secondary.get("duration", "2 hours"), "category": secondary.get("category", "Dining"), "primary": False},
                    {"time": "05:00 PM", "title": tertiary["name"], "desc": tertiary.get("desc", "A live travel experience."), "cost": tertiary.get("cost", 0), "duration": tertiary.get("duration", "2 hours"), "category": tertiary.get("category", "Leisure"), "primary": False},
                ],
            }
        )
        activity_cost += primary.get("cost", 0) + secondary.get("cost", 0) + tertiary.get("cost", 0)

    return daily_itinerary, activity_cost


def platform_snapshot() -> dict[str, Any]:
    return {
        "mode": "Live travel platform",
        "agents": [
            {"name": "Flight Search Agent", "status": "ready", "source": "Distance-based live flight estimator"},
            {"name": "Hotel Recommendation Agent", "status": "ready", "source": "OpenStreetMap live hotel listings"},
            {"name": "Weather Information Agent", "status": "ready", "source": "Open-Meteo live forecast"},
            {"name": "Itinerary Planning Agent", "status": "ready", "source": "Python orchestrator"},
        ],
        "mcpServers": [
            {"name": "Travel API MCP", "status": "active", "source": "Live travel orchestration tools"},
            {"name": "Weather MCP", "status": "active", "source": "Open-Meteo integration"},
            {"name": "Maps MCP", "status": "active", "source": "Nominatim + Overpass integration"},
        ],
        "a2a": {"status": "active", "source": "Planner coordinates live data tools"},
        "providers": {
            "weather": True,
            "maps": True,
        },
    }


def itinerary_planning(destination_query: str, origin_query: str, budget: str, style: str, duration_days: int, departure_date: str | None = None) -> dict[str, Any]:
    destination = resolve_destination(destination_query)
    origin = resolve_destination(origin_query)
    weather = fetch_weather(destination["lat"], destination["lon"])
    attractions = fetch_attractions(destination["lat"], destination["lon"], destination["name"])
    hotels = fetch_hotels(destination["lat"], destination["lon"], budget, destination["name"])
    destination_airports = fetch_airports(destination["lat"], destination["lon"])
    origin_airports = fetch_airports(origin["lat"], origin["lon"])
    selected_destination_airport = _airport_pick(destination_airports, destination["lat"], destination["lon"])
    selected_origin_airport = _airport_pick(origin_airports, origin["lat"], origin["lon"])
    flights = fetch_flights(selected_origin_airport, selected_destination_airport, budget)

    selected_flight = flights[0]
    selected_hotel = hotels[0] if hotels else {
        "id": "live-h-0",
        "name": f"Live stay near {destination['name']}",
        "type": budget,
        "price": int(180 * _budget_multiplier(budget) * 83.0),
        "rating": 4.0,
        "stars": 4,
        "image": None,
        "amenities": ["Live listing"],
        "tagline": "A live accommodation estimate generated from current map data.",
    }
    itinerary, activity_price = build_itinerary(destination, style, duration_days, attractions, departure_date)

    flight_price = selected_flight["price"]
    hotel_price = selected_hotel["price"] * duration_days
    food_price = int(45 * duration_days * 83.0)
    total_price = flight_price + hotel_price + activity_price + food_price

    return {
        "destination": destination,
        "origin": origin,
        "flights": flights,
        "selectedFlight": selected_flight,
        "hotels": hotels,
        "selectedHotel": selected_hotel,
        "weather": weather,
        "attractions": attractions,
        "itinerary": itinerary,
        "expenses": {
            "flight": flight_price,
            "hotel": hotel_price,
            "activities": activity_price,
            "food": food_price,
            "total": total_price,
        },
        "searchConfig": {
            "destinationQuery": destination_query,
            "originQuery": origin_query,
            "budget": budget,
            "style": style,
            "durationDays": duration_days,
            "departureDate": departure_date,
        },
        "providers": platform_snapshot()["providers"],
        "airports": {
            "origin": selected_origin_airport,
            "destination": selected_destination_airport,
        },
    }


def chat_modify(current_plan: dict[str, Any], message: str) -> dict[str, Any]:
    search_config = current_plan.get("searchConfig", {})
    normalized = message.lower()
    destination_query = search_config.get("destinationQuery", "")
    origin_query = search_config.get("originQuery", "San Francisco")
    budget = search_config.get("budget", "Mid-range")
    style = search_config.get("style", "Cultural")
    duration_days = int(search_config.get("durationDays", 5))

    if any(token in normalized for token in ["cheaper", "cheapest", "cheap", "budget", "economy", "affordable", "low cost", "low-cost"]):
        budget = "Economy"
    elif any(token in normalized for token in ["luxury", "luxurious", "upgrade", "premium", "expensive", "high-end", "highend", "five star", "5 star", "5-star"]):
        budget = "Luxury"
    elif any(token in normalized for token in ["mid-range", "mid range", "moderate", "reasonable", "standard", "average"]):
        budget = "Mid-range"

    if any(token in normalized for token in ["adventure", "thrill", "hike"]):
        style = "Adventure"
    elif any(token in normalized for token in ["culture", "historical", "museum"]):
        style = "Cultural"
    elif any(token in normalized for token in ["relaxed", "chill", "leisure"]):
        style = "Relaxed"
    elif any(token in normalized for token in ["family", "kid"]):
        style = "Family"

    import re

    # 1. Extract duration: Look for patterns like "3 days", "3-day", "3day", "3 nights"
    duration_match = None
    day_match = re.search(r'\b(\d+)\s*(?:-)?\s*(?:day|night|date)', normalized)
    if day_match:
        duration_match = int(day_match.group(1))
    else:
        # Fallback to scanning tokens for any digit
        for token in normalized.replace("-", " ").split():
            if token.isdigit():
                duration_match = int(token)
                break
    if duration_match:
        duration_days = max(3, min(7, duration_match))

    # 2. Extract destination query dynamically: scan all matches to find a valid location
    dest_matches = re.finditer(r'\b(?:to|visit|go to|change\s+(?:the\s+)?destination\s+to|in|about|for)\s+([a-zA-Z\s,0-9]+)', normalized)
    for match in dest_matches:
        loc = match.group(1).strip()
        loc = re.split(r'\b(?:from|starting|origin|source|for|during|with|and|at|budget|cheaper|luxury|upgrade|economy|mid-range|mid\s+range|relaxed|adventure|cultural|family|days|day|night|nights)\b', loc)[0].strip()
        loc = loc.strip(".,?! ")
        letters_only = re.sub(r'[^a-zA-Z]', '', loc)
        if len(letters_only) >= 2 and loc.lower() not in ["economy", "luxury", "mid-range", "mid range", "adventure", "cultural", "relaxed", "family", "days", "day", "night", "nights"]:
            destination_query = loc.title()
            break

    # 3. Extract origin/source query dynamically: scan all matches to find a valid location
    origin_matches = re.finditer(r'\b(?:from|starting\s+(?:at|from)?|change\s+(?:the\s+)?origin\s+to|source\s+is)\s+([a-zA-Z\s,0-9]+)', normalized)
    for match in origin_matches:
        loc = match.group(1).strip()
        loc = re.split(r'\b(?:to|visit|destination|for|during|with|and|at|budget|cheaper|luxury|upgrade|economy|mid-range|mid\s+range|relaxed|adventure|cultural|family|days|day|night|nights)\b', loc)[0].strip()
        loc = loc.strip(".,?! ")
        letters_only = re.sub(r'[^a-zA-Z]', '', loc)
        if len(letters_only) >= 2 and loc.lower() not in ["economy", "luxury", "mid-range", "mid range", "adventure", "cultural", "relaxed", "family", "days", "day", "night", "nights"]:
            origin_query = loc.title()
            break

    departure_date = search_config.get("departureDate")
    if destination_query == search_config.get("destinationQuery") and budget == search_config.get("budget") and style == search_config.get("style") and duration_days == int(search_config.get("durationDays", 5)):
        return {"modified": False, "plan": current_plan}

    return {"modified": True, "plan": itinerary_planning(destination_query, origin_query, budget, style, duration_days, departure_date)}

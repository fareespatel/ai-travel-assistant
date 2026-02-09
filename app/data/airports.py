"""Airport data and search utilities."""

AIRPORTS = [
    # -- United States --
    {"iata": "ATL", "name": "Hartsfield-Jackson Atlanta International Airport", "city": "Atlanta", "country": "US"},
    {"iata": "LAX", "name": "Los Angeles International Airport", "city": "Los Angeles", "country": "US"},
    {"iata": "ORD", "name": "O'Hare International Airport", "city": "Chicago", "country": "US"},
    {"iata": "DFW", "name": "Dallas/Fort Worth International Airport", "city": "Dallas", "country": "US"},
    {"iata": "DEN", "name": "Denver International Airport", "city": "Denver", "country": "US"},
    {"iata": "JFK", "name": "John F. Kennedy International Airport", "city": "New York", "country": "US"},
    {"iata": "SFO", "name": "San Francisco International Airport", "city": "San Francisco", "country": "US"},
    {"iata": "SEA", "name": "Seattle-Tacoma International Airport", "city": "Seattle", "country": "US"},
    {"iata": "LAS", "name": "Harry Reid International Airport", "city": "Las Vegas", "country": "US"},
    {"iata": "MCO", "name": "Orlando International Airport", "city": "Orlando", "country": "US"},
    {"iata": "EWR", "name": "Newark Liberty International Airport", "city": "Newark", "country": "US"},
    {"iata": "MIA", "name": "Miami International Airport", "city": "Miami", "country": "US"},
    {"iata": "CLT", "name": "Charlotte Douglas International Airport", "city": "Charlotte", "country": "US"},
    {"iata": "PHX", "name": "Phoenix Sky Harbor International Airport", "city": "Phoenix", "country": "US"},
    {"iata": "IAH", "name": "George Bush Intercontinental Airport", "city": "Houston", "country": "US"},
    {"iata": "BOS", "name": "Boston Logan International Airport", "city": "Boston", "country": "US"},
    {"iata": "MSP", "name": "Minneapolis-Saint Paul International Airport", "city": "Minneapolis", "country": "US"},
    {"iata": "DTW", "name": "Detroit Metropolitan Wayne County Airport", "city": "Detroit", "country": "US"},
    {"iata": "FLL", "name": "Fort Lauderdale-Hollywood International Airport", "city": "Fort Lauderdale", "country": "US"},
    {"iata": "PHL", "name": "Philadelphia International Airport", "city": "Philadelphia", "country": "US"},
    {"iata": "LGA", "name": "LaGuardia Airport", "city": "New York", "country": "US"},
    {"iata": "BWI", "name": "Baltimore/Washington International Airport", "city": "Baltimore", "country": "US"},
    {"iata": "SLC", "name": "Salt Lake City International Airport", "city": "Salt Lake City", "country": "US"},
    {"iata": "DCA", "name": "Ronald Reagan Washington National Airport", "city": "Washington D.C.", "country": "US"},
    {"iata": "IAD", "name": "Washington Dulles International Airport", "city": "Washington D.C.", "country": "US"},
    {"iata": "SAN", "name": "San Diego International Airport", "city": "San Diego", "country": "US"},
    {"iata": "TPA", "name": "Tampa International Airport", "city": "Tampa", "country": "US"},
    {"iata": "PDX", "name": "Portland International Airport", "city": "Portland", "country": "US"},
    {"iata": "HNL", "name": "Daniel K. Inouye International Airport", "city": "Honolulu", "country": "US"},
    {"iata": "AUS", "name": "Austin-Bergstrom International Airport", "city": "Austin", "country": "US"},
    {"iata": "BNA", "name": "Nashville International Airport", "city": "Nashville", "country": "US"},
    {"iata": "RDU", "name": "Raleigh-Durham International Airport", "city": "Raleigh", "country": "US"},
    {"iata": "STL", "name": "St. Louis Lambert International Airport", "city": "St. Louis", "country": "US"},
    {"iata": "SMF", "name": "Sacramento International Airport", "city": "Sacramento", "country": "US"},
    {"iata": "SJC", "name": "San Jose International Airport", "city": "San Jose", "country": "US"},
    {"iata": "OAK", "name": "Oakland International Airport", "city": "Oakland", "country": "US"},
    {"iata": "IND", "name": "Indianapolis International Airport", "city": "Indianapolis", "country": "US"},
    {"iata": "CLE", "name": "Cleveland Hopkins International Airport", "city": "Cleveland", "country": "US"},
    {"iata": "CMH", "name": "John Glenn Columbus International Airport", "city": "Columbus", "country": "US"},
    {"iata": "PIT", "name": "Pittsburgh International Airport", "city": "Pittsburgh", "country": "US"},
    {"iata": "MCI", "name": "Kansas City International Airport", "city": "Kansas City", "country": "US"},
    {"iata": "MSY", "name": "Louis Armstrong New Orleans International Airport", "city": "New Orleans", "country": "US"},
    {"iata": "MKE", "name": "Milwaukee Mitchell International Airport", "city": "Milwaukee", "country": "US"},
    {"iata": "JAX", "name": "Jacksonville International Airport", "city": "Jacksonville", "country": "US"},
    {"iata": "OMA", "name": "Eppley Airfield", "city": "Omaha", "country": "US"},
    {"iata": "RIC", "name": "Richmond International Airport", "city": "Richmond", "country": "US"},
    {"iata": "SNA", "name": "John Wayne Airport", "city": "Santa Ana", "country": "US"},
    {"iata": "BUF", "name": "Buffalo Niagara International Airport", "city": "Buffalo", "country": "US"},
    {"iata": "ABQ", "name": "Albuquerque International Sunport", "city": "Albuquerque", "country": "US"},
    {"iata": "ANC", "name": "Ted Stevens Anchorage International Airport", "city": "Anchorage", "country": "US"},
    # -- United Kingdom --
    {"iata": "LHR", "name": "London Heathrow Airport", "city": "London", "country": "GB"},
    {"iata": "LGW", "name": "London Gatwick Airport", "city": "London", "country": "GB"},
    {"iata": "MAN", "name": "Manchester Airport", "city": "Manchester", "country": "GB"},
    {"iata": "EDI", "name": "Edinburgh Airport", "city": "Edinburgh", "country": "GB"},
    {"iata": "STN", "name": "London Stansted Airport", "city": "London", "country": "GB"},
    {"iata": "BHX", "name": "Birmingham Airport", "city": "Birmingham", "country": "GB"},
    # -- France --
    {"iata": "CDG", "name": "Charles de Gaulle Airport", "city": "Paris", "country": "FR"},
    {"iata": "ORY", "name": "Paris Orly Airport", "city": "Paris", "country": "FR"},
    {"iata": "NCE", "name": "Nice Cote d'Azur Airport", "city": "Nice", "country": "FR"},
    # -- Germany --
    {"iata": "FRA", "name": "Frankfurt Airport", "city": "Frankfurt", "country": "DE"},
    {"iata": "MUC", "name": "Munich Airport", "city": "Munich", "country": "DE"},
    {"iata": "BER", "name": "Berlin Brandenburg Airport", "city": "Berlin", "country": "DE"},
    {"iata": "DUS", "name": "Dusseldorf Airport", "city": "Dusseldorf", "country": "DE"},
    {"iata": "HAM", "name": "Hamburg Airport", "city": "Hamburg", "country": "DE"},
    # -- Netherlands --
    {"iata": "AMS", "name": "Amsterdam Schiphol Airport", "city": "Amsterdam", "country": "NL"},
    # -- Spain --
    {"iata": "MAD", "name": "Adolfo Suarez Madrid-Barajas Airport", "city": "Madrid", "country": "ES"},
    {"iata": "BCN", "name": "Barcelona-El Prat Airport", "city": "Barcelona", "country": "ES"},
    {"iata": "PMI", "name": "Palma de Mallorca Airport", "city": "Palma de Mallorca", "country": "ES"},
    # -- Italy --
    {"iata": "FCO", "name": "Leonardo da Vinci-Fiumicino Airport", "city": "Rome", "country": "IT"},
    {"iata": "MXP", "name": "Milan Malpensa Airport", "city": "Milan", "country": "IT"},
    {"iata": "VCE", "name": "Venice Marco Polo Airport", "city": "Venice", "country": "IT"},
    # -- Switzerland --
    {"iata": "ZRH", "name": "Zurich Airport", "city": "Zurich", "country": "CH"},
    {"iata": "GVA", "name": "Geneva Airport", "city": "Geneva", "country": "CH"},
    # -- Turkey --
    {"iata": "IST", "name": "Istanbul Airport", "city": "Istanbul", "country": "TR"},
    {"iata": "SAW", "name": "Istanbul Sabiha Gokcen International Airport", "city": "Istanbul", "country": "TR"},
    # -- Middle East --
    {"iata": "DXB", "name": "Dubai International Airport", "city": "Dubai", "country": "AE"},
    {"iata": "AUH", "name": "Abu Dhabi International Airport", "city": "Abu Dhabi", "country": "AE"},
    {"iata": "DOH", "name": "Hamad International Airport", "city": "Doha", "country": "QA"},
    {"iata": "RUH", "name": "King Khalid International Airport", "city": "Riyadh", "country": "SA"},
    {"iata": "JED", "name": "King Abdulaziz International Airport", "city": "Jeddah", "country": "SA"},
    {"iata": "TLV", "name": "Ben Gurion Airport", "city": "Tel Aviv", "country": "IL"},
    # -- Asia --
    {"iata": "SIN", "name": "Singapore Changi Airport", "city": "Singapore", "country": "SG"},
    {"iata": "HKG", "name": "Hong Kong International Airport", "city": "Hong Kong", "country": "HK"},
    {"iata": "NRT", "name": "Narita International Airport", "city": "Tokyo", "country": "JP"},
    {"iata": "HND", "name": "Tokyo Haneda Airport", "city": "Tokyo", "country": "JP"},
    {"iata": "KIX", "name": "Kansai International Airport", "city": "Osaka", "country": "JP"},
    {"iata": "ICN", "name": "Incheon International Airport", "city": "Seoul", "country": "KR"},
    {"iata": "GMP", "name": "Gimpo International Airport", "city": "Seoul", "country": "KR"},
    {"iata": "PEK", "name": "Beijing Capital International Airport", "city": "Beijing", "country": "CN"},
    {"iata": "PVG", "name": "Shanghai Pudong International Airport", "city": "Shanghai", "country": "CN"},
    {"iata": "CAN", "name": "Guangzhou Baiyun International Airport", "city": "Guangzhou", "country": "CN"},
    {"iata": "HGH", "name": "Hangzhou Xiaoshan International Airport", "city": "Hangzhou", "country": "CN"},
    {"iata": "BKK", "name": "Suvarnabhumi Airport", "city": "Bangkok", "country": "TH"},
    {"iata": "DEL", "name": "Indira Gandhi International Airport", "city": "New Delhi", "country": "IN"},
    {"iata": "BOM", "name": "Chhatrapati Shivaji Maharaj International Airport", "city": "Mumbai", "country": "IN"},
    {"iata": "BLR", "name": "Kempegowda International Airport", "city": "Bangalore", "country": "IN"},
    {"iata": "MAA", "name": "Chennai International Airport", "city": "Chennai", "country": "IN"},
    {"iata": "HYD", "name": "Rajiv Gandhi International Airport", "city": "Hyderabad", "country": "IN"},
    {"iata": "KUL", "name": "Kuala Lumpur International Airport", "city": "Kuala Lumpur", "country": "MY"},
    {"iata": "MNL", "name": "Ninoy Aquino International Airport", "city": "Manila", "country": "PH"},
    {"iata": "CGK", "name": "Soekarno-Hatta International Airport", "city": "Jakarta", "country": "ID"},
    {"iata": "TPE", "name": "Taiwan Taoyuan International Airport", "city": "Taipei", "country": "TW"},
    {"iata": "SGN", "name": "Tan Son Nhat International Airport", "city": "Ho Chi Minh City", "country": "VN"},
    {"iata": "HAN", "name": "Noi Bai International Airport", "city": "Hanoi", "country": "VN"},
    # -- Oceania --
    {"iata": "SYD", "name": "Sydney Kingsford Smith Airport", "city": "Sydney", "country": "AU"},
    {"iata": "MEL", "name": "Melbourne Airport", "city": "Melbourne", "country": "AU"},
    {"iata": "BNE", "name": "Brisbane Airport", "city": "Brisbane", "country": "AU"},
    {"iata": "PER", "name": "Perth Airport", "city": "Perth", "country": "AU"},
    {"iata": "AKL", "name": "Auckland Airport", "city": "Auckland", "country": "NZ"},
    {"iata": "WLG", "name": "Wellington Airport", "city": "Wellington", "country": "NZ"},
    # -- Canada --
    {"iata": "YYZ", "name": "Toronto Pearson International Airport", "city": "Toronto", "country": "CA"},
    {"iata": "YVR", "name": "Vancouver International Airport", "city": "Vancouver", "country": "CA"},
    {"iata": "YUL", "name": "Montreal-Pierre Elliott Trudeau International Airport", "city": "Montreal", "country": "CA"},
    {"iata": "YYC", "name": "Calgary International Airport", "city": "Calgary", "country": "CA"},
    {"iata": "YOW", "name": "Ottawa Macdonald-Cartier International Airport", "city": "Ottawa", "country": "CA"},
    # -- Mexico & Caribbean --
    {"iata": "MEX", "name": "Mexico City International Airport", "city": "Mexico City", "country": "MX"},
    {"iata": "CUN", "name": "Cancun International Airport", "city": "Cancun", "country": "MX"},
    {"iata": "GDL", "name": "Guadalajara International Airport", "city": "Guadalajara", "country": "MX"},
    {"iata": "SJU", "name": "Luis Munoz Marin International Airport", "city": "San Juan", "country": "PR"},
    # -- South America --
    {"iata": "GRU", "name": "Sao Paulo-Guarulhos International Airport", "city": "Sao Paulo", "country": "BR"},
    {"iata": "GIG", "name": "Rio de Janeiro-Galeao International Airport", "city": "Rio de Janeiro", "country": "BR"},
    {"iata": "EZE", "name": "Ministro Pistarini International Airport", "city": "Buenos Aires", "country": "AR"},
    {"iata": "SCL", "name": "Arturo Merino Benitez International Airport", "city": "Santiago", "country": "CL"},
    {"iata": "BOG", "name": "El Dorado International Airport", "city": "Bogota", "country": "CO"},
    {"iata": "LIM", "name": "Jorge Chavez International Airport", "city": "Lima", "country": "PE"},
    # -- Africa --
    {"iata": "JNB", "name": "O.R. Tambo International Airport", "city": "Johannesburg", "country": "ZA"},
    {"iata": "CPT", "name": "Cape Town International Airport", "city": "Cape Town", "country": "ZA"},
    {"iata": "CAI", "name": "Cairo International Airport", "city": "Cairo", "country": "EG"},
    {"iata": "ADD", "name": "Addis Ababa Bole International Airport", "city": "Addis Ababa", "country": "ET"},
    {"iata": "NBO", "name": "Jomo Kenyatta International Airport", "city": "Nairobi", "country": "KE"},
    {"iata": "LOS", "name": "Murtala Muhammed International Airport", "city": "Lagos", "country": "NG"},
    {"iata": "CMN", "name": "Mohammed V International Airport", "city": "Casablanca", "country": "MA"},
    {"iata": "ACC", "name": "Kotoka International Airport", "city": "Accra", "country": "GH"},
    # -- Scandinavia & Northern Europe --
    {"iata": "CPH", "name": "Copenhagen Airport", "city": "Copenhagen", "country": "DK"},
    {"iata": "OSL", "name": "Oslo Gardermoen Airport", "city": "Oslo", "country": "NO"},
    {"iata": "ARN", "name": "Stockholm Arlanda Airport", "city": "Stockholm", "country": "SE"},
    {"iata": "HEL", "name": "Helsinki-Vantaa Airport", "city": "Helsinki", "country": "FI"},
    # -- Central & Eastern Europe --
    {"iata": "VIE", "name": "Vienna International Airport", "city": "Vienna", "country": "AT"},
    {"iata": "BRU", "name": "Brussels Airport", "city": "Brussels", "country": "BE"},
    {"iata": "WAW", "name": "Warsaw Chopin Airport", "city": "Warsaw", "country": "PL"},
    {"iata": "PRG", "name": "Vaclav Havel Airport Prague", "city": "Prague", "country": "CZ"},
    {"iata": "BUD", "name": "Budapest Ferenc Liszt International Airport", "city": "Budapest", "country": "HU"},
    {"iata": "OTP", "name": "Henri Coanda International Airport", "city": "Bucharest", "country": "RO"},
    {"iata": "SOF", "name": "Sofia Airport", "city": "Sofia", "country": "BG"},
    # -- Southern Europe --
    {"iata": "ATH", "name": "Athens International Airport", "city": "Athens", "country": "GR"},
    {"iata": "LIS", "name": "Lisbon Humberto Delgado Airport", "city": "Lisbon", "country": "PT"},
    {"iata": "DUB", "name": "Dublin Airport", "city": "Dublin", "country": "IE"},
    # -- Russia & CIS --
    {"iata": "SVO", "name": "Sheremetyevo International Airport", "city": "Moscow", "country": "RU"},
    {"iata": "DME", "name": "Domodedovo International Airport", "city": "Moscow", "country": "RU"},
]


_COUNTRY_BY_IATA: dict[str, str] = {a["iata"]: a["country"] for a in AIRPORTS}


def get_country(iata: str) -> str | None:
    """Return the country code for an IATA airport code, or None if unknown."""
    return _COUNTRY_BY_IATA.get(iata.upper())


def is_domestic_flight(origin: str, destination: str) -> bool:
    """Return True if both airports are in the same country.

    Unknown airports are treated as international (safer default).
    """
    origin_country = get_country(origin)
    dest_country = get_country(destination)
    if origin_country is None or dest_country is None:
        return False
    return origin_country == dest_country


def search_airports(query: str, limit: int = 10) -> list[dict]:
    """Search airports by IATA code, city, name, or country. Case-insensitive."""
    if not query or len(query) < 1:
        return []

    q = query.lower()
    results = []

    for airport in AIRPORTS:
        if (
            q in airport["iata"].lower()
            or q in airport["city"].lower()
            or q in airport["name"].lower()
            or q in airport["country"].lower()
        ):
            results.append(airport)
            if len(results) >= limit:
                break

    return results

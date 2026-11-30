"""Istanbul's 39 districts, where offices hand over cars (search by district).

Values are plain ASCII slugs for URLs; labels keep the Turkish letters. The two
airports and the best-known areas are named in brackets so tourists find them.
"""

DISTRICTS = [
    ("adalar", "Adalar (Princes' Islands)"),
    ("arnavutkoy", "Arnavutköy (Istanbul Airport)"),
    ("atasehir", "Ataşehir"),
    ("avcilar", "Avcılar"),
    ("bagcilar", "Bağcılar"),
    ("bahcelievler", "Bahçelievler"),
    ("bakirkoy", "Bakırköy"),
    ("basaksehir", "Başakşehir"),
    ("bayrampasa", "Bayrampaşa"),
    ("besiktas", "Beşiktaş"),
    ("beykoz", "Beykoz"),
    ("beylikduzu", "Beylikdüzü"),
    ("beyoglu", "Beyoğlu (Taksim, Galata)"),
    ("buyukcekmece", "Büyükçekmece"),
    ("catalca", "Çatalca"),
    ("cekmekoy", "Çekmeköy"),
    ("esenler", "Esenler"),
    ("esenyurt", "Esenyurt"),
    ("eyupsultan", "Eyüpsultan"),
    ("fatih", "Fatih (Sultanahmet, old city)"),
    ("gaziosmanpasa", "Gaziosmanpaşa"),
    ("gungoren", "Güngören"),
    ("kadikoy", "Kadıköy"),
    ("kagithane", "Kağıthane"),
    ("kartal", "Kartal"),
    ("kucukcekmece", "Küçükçekmece"),
    ("maltepe", "Maltepe"),
    ("pendik", "Pendik (Sabiha Gökçen Airport)"),
    ("sancaktepe", "Sancaktepe"),
    ("sariyer", "Sarıyer"),
    ("silivri", "Silivri"),
    ("sultanbeyli", "Sultanbeyli"),
    ("sultangazi", "Sultangazi"),
    ("sile", "Şile"),
    ("sisli", "Şişli"),
    ("tuzla", "Tuzla"),
    ("umraniye", "Ümraniye"),
    ("uskudar", "Üsküdar"),
    ("zeytinburnu", "Zeytinburnu"),
]

DISTRICT_NAMES = dict(DISTRICTS)

# Rough centres (latitude, longitude) for the map. Offices give only a district, so the
# map shows areas, not exact offices. The airport districts point at their airport.
DISTRICT_CENTRES = {
    "adalar": (40.876, 29.091), "arnavutkoy": (41.262, 28.742), "atasehir": (40.984, 29.106),
    "avcilar": (40.979, 28.721), "bagcilar": (41.039, 28.856), "bahcelievler": (41.000, 28.861),
    "bakirkoy": (40.980, 28.873), "basaksehir": (41.093, 28.802), "bayrampasa": (41.046, 28.903),
    "besiktas": (41.043, 29.007), "beykoz": (41.134, 29.093), "beylikduzu": (40.982, 28.640),
    "beyoglu": (41.037, 28.980), "buyukcekmece": (41.021, 28.585), "catalca": (41.143, 28.461),
    "cekmekoy": (41.033, 29.177), "esenler": (41.043, 28.876), "esenyurt": (41.034, 28.680),
    "eyupsultan": (41.048, 28.934), "fatih": (41.007, 28.976), "gaziosmanpasa": (41.065, 28.912),
    "gungoren": (41.019, 28.873), "kadikoy": (40.990, 29.029), "kagithane": (41.079, 28.972),
    "kartal": (40.906, 29.188), "kucukcekmece": (41.001, 28.776), "maltepe": (40.935, 29.131),
    "pendik": (40.898, 29.309), "sancaktepe": (41.000, 29.231), "sariyer": (41.167, 29.050),
    "silivri": (41.074, 28.246), "sultanbeyli": (40.965, 29.262), "sultangazi": (41.106, 28.866),
    "sile": (41.176, 29.612), "sisli": (41.060, 28.987), "tuzla": (40.816, 29.300),
    "umraniye": (41.016, 29.124), "uskudar": (41.023, 29.015), "zeytinburnu": (40.994, 28.903),
}


# Districts on the Asian side of the Bosphorus (the rest are on the European side).
ASIAN_SIDE = {"adalar", "atasehir", "beykoz", "cekmekoy", "kadikoy", "kartal", "maltepe", "pendik",
              "sancaktepe", "sile", "sultanbeyli", "tuzla", "umraniye", "uskudar"}
AIRPORTS = [("arnavutkoy", "Istanbul Airport", "IST · Arnavutköy"),
            ("pendik", "Sabiha Gökçen Airport", "SAW · Pendik")]
POPULAR = ["beyoglu", "fatih", "kadikoy", "besiktas", "uskudar", "sisli"]

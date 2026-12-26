"""Well-known areas in each city, so an address gets its own pin and an honest delivery time.

Coordinates are approximate area centres. Addresses are matched here, on our own server: sending a home
address to an outside map service would share it with someone the user never chose.
"""

import re

AREAS: dict[str, dict[str, tuple[float, float]]] = {
    "Bengaluru": {
        "Banashankari": (12.9255, 77.5468), "Bellandur": (12.9304, 77.6784), "BTM Layout": (12.9166, 77.6101),
        "Electronic City": (12.8452, 77.6602), "Hebbal": (13.0358, 77.5970), "HSR Layout": (12.9116, 77.6389),
        "Indiranagar": (12.9719, 77.6412), "Jayanagar": (12.9250, 77.5938), "JP Nagar": (12.9063, 77.5857),
        "Koramangala": (12.9352, 77.6245), "Malleshwaram": (13.0031, 77.5643),
        "Marathahalli": (12.9591, 77.6974), "MG Road": (12.9756, 77.6068), "Rajajinagar": (12.9982, 77.5530),
        "Whitefield": (12.9698, 77.7500), "Yelahanka": (13.1007, 77.5963),
    },
    "Mumbai": {
        "Andheri": (19.1136, 72.8697), "Bandra": (19.0596, 72.8295), "Borivali": (19.2307, 72.8567),
        "Chembur": (19.0522, 72.9005), "Colaba": (18.9067, 72.8147), "Dadar": (19.0178, 72.8478),
        "Ghatkopar": (19.0790, 72.9080), "Goregaon": (19.1663, 72.8526), "Juhu": (19.1075, 72.8263),
        "Kurla": (19.0726, 72.8845), "Lower Parel": (18.9953, 72.8300), "Malad": (19.1874, 72.8484),
        "Powai": (19.1176, 72.9060), "Worli": (19.0176, 72.8170),
    },
    "Delhi": {
        "Chandni Chowk": (28.6506, 77.2303), "Connaught Place": (28.6315, 77.2167),
        "Dwarka": (28.5921, 77.0460), "Greater Kailash": (28.5482, 77.2380), "Hauz Khas": (28.5494, 77.2001),
        "Janakpuri": (28.6219, 77.0878), "Karol Bagh": (28.6514, 77.1907), "Lajpat Nagar": (28.5677, 77.2433),
        "Mayur Vihar": (28.6043, 77.2946), "Nehru Place": (28.5491, 77.2533), "Pitampura": (28.7033, 77.1322),
        "Rajouri Garden": (28.6415, 77.1209), "Rohini": (28.7495, 77.0565), "Saket": (28.5245, 77.2066),
        "Vasant Kunj": (28.5200, 77.1587),
    },
    "Hyderabad": {
        "Ameerpet": (17.4375, 78.4483), "Banjara Hills": (17.4156, 78.4347), "Begumpet": (17.4447, 78.4664),
        "Charminar": (17.3616, 78.4747), "Dilsukhnagar": (17.3688, 78.5247), "Gachibowli": (17.4401, 78.3489),
        "Hitech City": (17.4435, 78.3772), "Jubilee Hills": (17.4326, 78.4071),
        "Kondapur": (17.4615, 78.3640), "Kukatpally": (17.4948, 78.3996), "LB Nagar": (17.3457, 78.5522),
        "Madhapur": (17.4483, 78.3915), "Secunderabad": (17.4399, 78.4983), "Uppal": (17.4058, 78.5591),
    },
    "Chennai": {
        "Adyar": (13.0012, 80.2565), "Anna Nagar": (13.0850, 80.2101), "Besant Nagar": (13.0003, 80.2667),
        "Egmore": (13.0732, 80.2609), "Guindy": (13.0067, 80.2206), "Kodambakkam": (13.0521, 80.2255),
        "Mylapore": (13.0368, 80.2676), "Nungambakkam": (13.0569, 80.2425), "Perungudi": (12.9654, 80.2461),
        "Porur": (13.0382, 80.1565), "Sholinganallur": (12.9010, 80.2279), "T Nagar": (13.0418, 80.2341),
        "Tambaram": (12.9249, 80.1000), "Thiruvanmiyur": (12.9830, 80.2594), "Velachery": (12.9815, 80.2180),
    },
    "Pune": {
        "Aundh": (18.5580, 73.8075), "Baner": (18.5590, 73.7868), "Deccan Gymkhana": (18.5158, 73.8411),
        "Hadapsar": (18.5089, 73.9260), "Hinjewadi": (18.5913, 73.7389), "Kalyani Nagar": (18.5463, 73.9033),
        "Kharadi": (18.5515, 73.9348), "Koregaon Park": (18.5362, 73.8940), "Kothrud": (18.5074, 73.8077),
        "Magarpatta": (18.5158, 73.9272), "Shivajinagar": (18.5308, 73.8475), "Swargate": (18.5018, 73.8636),
        "Viman Nagar": (18.5679, 73.9143), "Wakad": (18.5975, 73.7700),
    },
}  # fmt: skip


def _letters(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def find_area(city: str, address: str) -> str | None:
    """The area an address names. Spaces and dots do not matter: "J.P. Nagar" is JP Nagar."""
    text = _letters(address)
    found = [name for name in AREAS[city] if _letters(name) in text]
    return max(found, key=len, default=None)

"""Hindi and Hinglish words, and what they mean on our English menus."""

# Menus are in English letters, so a request in Hindi script is read as these.
MENU_WORDS = {
    "मीठा": "meetha", "मीठी": "meetha", "मिठाई": "mithai", "तीखा": "teekha", "तीखी": "teekha",
    "मसालेदार": "spicy", "मसाला": "masala", "डोसा": "dosa", "इडली": "idli", "वड़ा": "vada", "उपमा": "upma",
    "बिरयानी": "biryani", "पनीर": "paneer", "चिकन": "chicken", "मटन": "mutton", "मछली": "fish",
    "झींगा": "prawn", "अंडा": "egg", "दाल": "dal", "चावल": "rice", "छोले": "chole", "पाव": "pav",
    "भाजी": "bhaji", "पुरी": "puri", "पराठा": "paratha", "खिचड़ी": "khichdi", "थाली": "thali",
    "नूडल्स": "noodles", "सलाद": "salad", "गुलाब": "gulab", "जामुन": "jamun", "रसमलाई": "rasmalai",
    "शाकाहारी": "veg", "वेज": "veg", "जैन": "jain", "नान": "naan", "रोटी": "roti", "टिक्का": "tikka",
    "लेवल": "level", "ज़्यादा": "zyada", "ज्यादा": "zyada", "सबसे": "sabse",
    "मिर्च": "mirchi", "मिर्ची": "mirchi", "तीखे": "teekha",
    # Limits and allergies. Some spellings are how Whisper writes the word.
    "के": "ke", "से": "se", "कम": "kam", "अंदर": "andar", "अन्दर": "andar", "तक": "tak", "मिनट": "min",
    "रुपये": "rupees", "रुपए": "rupees", "रुपे": "rupees", "रूपये": "rupees", "रूपीस": "rupees",
    "बिना": "bina", "नहीं": "nahi", "मत": "mat", "और": "aur", "या": "ya", "बहुत": "bahut",
    "एलर्जी": "allergy", "अलर्जी": "allergy", "आलर्जी": "allergy", "ऐलर्जी": "allergy", "एलर्जिक": "allergic",
    "मूंगफली": "peanut", "मूँगफली": "peanut", "मुंगफली": "peanut", "मुंखफली": "peanut", "मूंखफली": "peanut",
    "मुगफली": "peanut", "दूध": "milk", "डेयरी": "dairy", "अंडे": "egg", "अण्डा": "egg", "अण्डे": "egg",
    "झींगे": "prawn", "काजू": "kaju", "बादाम": "badam", "अखरोट": "akhrot", "पिस्ता": "pista",
    "घी": "ghee", "दही": "dahi", "मैदा": "maida", "वीगन": "vegan",
    "नट्स": "nuts", "गेहूं": "wheat", "गेहूँ": "wheat", "ग्लूटेन": "gluten", "सोया": "soy",
}  # fmt: skip

# Allergens as people write them in Hinglish. Only allergies use these: "kaju katli" is a dish.
ALLERGENS = {
    "peanut": r"m(?:oo|u)ng?(?:f|ph)al(?:i|ee)", "milk": "d(?:oo|u)dh",
    "egg": "and[ae]y?", "prawn": "jhinga|jhinge", "cashew": "kaju",
    "almond": "badaam|badam", "walnut": "akhrot", "pistachio": "pista", "wheat": "gehu|gehun",
}  # fmt: skip

HUNDREDS = {
    "ek": 100, "एक": 100, "do": 200, "दो": 200, "teen": 300, "तीन": 300, "chaar": 400, "char": 400,
    "चार": 400, "paanch": 500, "panch": 500, "पांच": 500, "पाँच": 500, "chhe": 600, "छह": 600, "saat": 700,
    "सात": 700, "aath": 800, "आठ": 800, "nau": 900, "नौ": 900, "dedh": 150, "डेढ़": 150,
    "dhai": 250, "ढाई": 250,
}  # fmt: skip

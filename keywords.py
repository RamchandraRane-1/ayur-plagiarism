# keywords.py
# These are core Ayurvedic terms used to boost sensitivity
# when flagging sentences that contain domain-specific content

AYURVEDIC_KEYWORDS = [
    "vata", "pitta", "kapha", "dosha", "tridosha",
    "agni", "ojas", "prana", "tejas", "srotas",
    "dhatu", "mala", "prakriti", "vikriti", "rasayana",
    "panchakarma", "charaka", "sushruta", "ayurveda",
    "samhita", "shloka", "dravya", "guna", "karma",
    "nidana", "chikitsa", "aushadhi", "rasa", "virya",
    "vipaka", "prabhava", "ama", "bala", "satva"
]

def keyword_boost(sentence: str, boost_value: float = 0.05) -> float:
    """
    Returns a small boost value if the sentence contains
    Ayurvedic keywords. This makes the tool more sensitive
    to domain-specific overlap.
    """
    sentence_lower = sentence.lower()
    for keyword in AYURVEDIC_KEYWORDS:
        if keyword in sentence_lower:
            return boost_value
    return 0.0
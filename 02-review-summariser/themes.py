"""Theme detection, risk flags and sentence splitting. Everything here is keyword rules, so every result is explainable."""
import re
from sentiment import sentence_polarity

THEMES = {
    "Cleanliness": r"\b(clean\w*|dirt\w*|dust\w*|stain\w*|smell\w*|smelt|odou?r\w*|mold\w*|mildew|filth\w*|spotless|hygien\w*|housekeep\w*|tidy|sanitar\w*|grim\w*|musty|stink\w*|hair|sticky|bugs?|roach\w*|cockroach\w*)\b",
    "Staff and service": r"\b(staff|service|reception\w*|manager|front desk|desk clerk|clerk|helpful|friendly|rude\w*|courteous|courtesy|host|hostess|employee\w*|concierge|owner|check[- ]?in|check[- ]?out|attentive|welcom\w*|unhelpful|bellman|housekeeper)\b",
    "Room and bed": r"\b(rooms?|beds?|mattress\w*|pillows?|bathrooms?|showers?|bathtub|tub|tv|television|air condition\w*|a/?c|heater|heating|suite|balcon\w*|carpet\w*|furniture|sheets?|linens?|towels?|hangers?|microwave|fridge|refrigerator|kitchen\w*|toilet|window\w*|decor|view)\b",
    "Breakfast and food": r"\b(breakfast|food|restaurants?|coffee|buffet|meals?|dinner|lunch|bar|drinks?|waffle\w*|eggs?|bagels?|menu|cafe|snacks?)\b",
    "Location": r"\b(location|located|close to|near|nearby|walking distance|walk to|downtown|airport|beach|station|metro|neighbou?rhood|street|highway|convenient|minutes from|attractions?)\b",
    "Noise": r"\b(nois\w*|loud\w*|quiet\w*|thin walls?|traffic|music|sleep\w*|peaceful|trains?|party|parties|slamming|hallway)\b",
    "Value for money": r"\b(prices?|priced|value|cost\w*|cheap\w*|expensive|overpriced|money|rates?|fees?|worth|pay|paid|afford\w*|bargain|charg\w*|bill\w*)\b",
    "Facilities": r"\b(wi-?fi|internet|parking|pool|gym|fitness|elevators?|lifts?|spa|laundry|shuttle|lobby|facilit\w*|amenit\w*|hot tub|jacuzzi|business center|computer)\b",
}
THEME_RE = {name: re.compile(rx, re.I) for name, rx in THEMES.items()}

RISKS = {
    "pests": r"\b(bed ?bugs?|roach\w*|cockroach\w*|rats?|mice|mouse|infest\w*|lice|insects?|ants|bugs)\b",
    "safety or security": r"\b(unsafe|robbed|robbery|stolen|stole|theft|assault\w*|threat\w*|police|gun|drugs?|break[- ]?in|sketchy|dangerous|fire alarm|stabb\w*|stab|shoot\w*|gunshots?|knife|weapon\w*|violen\w*|attack\w*|blood|fights?|fighting)\b",
    "health": r"\b(sick|ill|illness|food poisoning|mold|mildew|allerg\w*|asthma|rash|infection|vomit\w*|sewage|sewer|throw up|threw up|puk\w*)\b",
    "money dispute or legal": r"\b(refund\w*|scam|fraud\w*|lawyer|attorney|sue|lawsuit|overcharg\w*|chargeback|double charged)\b",
    "discrimination or conduct": r"\b(racis\w*|discriminat\w*|harass\w*|insult\w*|yelled|screamed|threaten\w*)\b",
}
RISK_RE = {name: re.compile(rx, re.I) for name, rx in RISKS.items()}


def sentences(text):
    """Split 'Title - body' text into sentences. The title counts as a sentence too."""
    parts = re.split(r"(?<=[.!?])\s+|\s+-\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) >= 8]


def find_themes(text):
    """Return {theme: {'positive': n, 'negative': n, 'neutral': n, 'quotes': [sentences]}} for themes mentioned."""
    out = {}
    for sent in sentences(text):
        pol = sentence_polarity(sent)
        for name, rx in THEME_RE.items():
            if rx.search(sent):
                t = out.setdefault(name, {"positive": 0, "negative": 0, "neutral": 0, "quotes": []})
                t[pol] += 1
                t["quotes"].append((pol, sent))
    return out


def theme_polarity(t):
    if t["positive"] > t["negative"]:
        return "positive"
    if t["negative"] > t["positive"]:
        return "negative"
    return "mixed" if t["positive"] else "neutral"


def risk_flags(text):
    return [name for name, rx in RISK_RE.items() if rx.search(text)]

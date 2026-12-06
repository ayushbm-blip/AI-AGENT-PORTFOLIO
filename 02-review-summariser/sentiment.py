"""Rule-based sentiment: word lists, negation, intensifiers and 'but' handling. No machine learning, no LLM."""
import re

POS = """good great excellent amazing wonderful fantastic perfect lovely nice clean comfortable comfy friendly helpful
polite courteous pleasant beautiful spacious quiet convenient delicious tasty fresh cozy charming gorgeous superb
outstanding awesome terrific fabulous brilliant welcoming attentive accommodating professional recommend recommended
enjoy enjoyed enjoyable loved love happy pleased impressed satisfied relaxing relaxed stunning immaculate spotless
modern updated renovated affordable reasonable bargain worth value safe peaceful cheerful warm generous tidy
fine decent ok okay adequate acceptable superior luxurious elegant stylish easy smooth efficient prompt quick
thank thanks hospitable knowledgeable flawless fun
gem charm enchanted quality surprised exceeded exceptional breathtaking inviting homey sparkling roomy plush""".split()
NEG = """bad poor terrible awful horrible dirty filthy disgusting worst rude unfriendly unhelpful noisy loud smelly smell
stink stinks stained broken uncomfortable cramped small tiny old outdated dated shabby run-down rundown disappointed
disappointing disappointment unacceptable overpriced expensive cold moldy mold mildew bugs roaches roach cockroach
cockroaches bedbugs bedbug rats mice leak leaking leaky slow lousy mediocre dismal nasty gross unsafe sketchy
scary dangerous hostile arrogant incompetent unprofessional lack lacking lacked problem problems issue issues
complaint complained horrid pathetic ridiculous useless worn damaged torn stained hard thin overcrowded crowded
avoid regret regretted waste wasted sad unhappy angry upset annoyed annoying frustrating frustrated mess messy
insects infested infestation noise stained broken fail failed failure nightmare dump rundown unclean unsanitary
unfortunately smelt slick poorly missed confused disrepair nonexistent dead delay delayed waited cancelled overbooked refused ignored dishonest shady scam rudely smoky smoke stuffy sticky grimy dingy sagging stale cheap-looking unreliable inconvenient understaffed uncooperative
weed worn-out cracked peeling needs flimsy lumpy sagging creaky""".split()
STRONG_POS = set("amazing wonderful fantastic perfect excellent superb outstanding awesome terrific fabulous stunning immaculate spotless flawless gorgeous".split())
STRONG_NEG = set("terrible awful horrible disgusting worst filthy nasty horrid pathetic nightmare dump unacceptable bedbugs bedbug cockroach cockroaches infested infestation".split())
WEAK = set("fine decent ok okay adequate acceptable average mediocre".split())
NEGATORS = set("not no never without hardly barely isnt wasnt werent arent dont didnt doesnt cant couldnt wouldnt wont havent hasnt hadnt nothing none neither nor".split())
BOOST = set("very really extremely so absolutely totally incredibly super quite truly highly".split())
DAMP = set("slightly little bit somewhat kinda fairly rather".split())
PHRASES = [
    (r"would not recommend|wouldn't recommend|do not recommend|don't recommend|not recommend|can't recommend|cannot recommend", " strongneg "),
    (r"would (highly )?recommend|highly recommend|definitely recommend|will recommend", " strongpos "),
    (r"never (again|going back|return|returning|stay)|will not return|won't be back|not coming back|never going back", " strongneg "),
    (r"will (definitely )?(be back|return|stay here again|come back)|stay here again|come back again|can't wait to (come|return|go) back", " strongpos "),
    (r"waste of money|not worth|rip[- ]?off|stay away|run[- ]?down|hit or miss", " strongneg "),
    (r"worth (every|the)|great value|good value|good location|great location", " strongpos "),
    (r"nothing (to complain|wrong)|no complaints", " strongpos "),
    (r"not (very |too |that )?(good|great|nice|clean|happy|comfortable|friendly|helpful|impressed|pleased)", " mildneg "),
]
TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?|!")


def normalise(text):
    t = text.lower().replace("’", "'")
    for pattern, repl in PHRASES:
        t = re.sub(pattern, repl, t)
    return re.sub(r"(\w)n't", r"\1nt", t)


def score_text(text):
    """Return (positive_total, negative_total). Both are >= 0 and grow with how much was said."""
    tokens = TOKEN.findall(normalise(text))
    pos = neg = 0.0
    but_seen = False
    negate = 0
    boost = 1.0
    for tok in tokens:
        if tok == "but" or tok == "however" or tok == "although":
            but_seen = True
            negate = 0
            continue
        w = 1.0
        if tok in BOOST:
            boost = 1.5
            continue
        if tok in DAMP:
            boost = 0.6
            continue
        if tok in NEGATORS:
            negate = 3
            continue
        val = 0.0
        if tok == "strongpos":
            val = 3.0
        elif tok == "strongneg":
            val = -3.0
        elif tok == "mildneg":
            val = -1.5
        elif tok in POS or tok in NEG:
            base = 2.0 if tok in STRONG_POS | STRONG_NEG else (0.5 if tok in WEAK else 1.0)
            val = base if tok in POS else -base
            val *= boost
            if negate:
                val = -0.8 * val
        elif tok == "!":
            val = 0.0
        negate = max(0, negate - 1) if tok not in ("strongpos", "strongneg", "mildneg") else negate
        boost = 1.0
        if val:
            w = 1.3 if but_seen else 1.0
            if val > 0:
                pos += val * w
            else:
                neg += -val * w
    return pos, neg


class Params:
    """Decision thresholds; tuned on the development set only."""
    high = 0.6   # net score at or above this counts as positive
    low = 0.0    # net score at or below this counts as negative; in between is mixed


def classify(text, params=Params):
    """Return 0 (negative), 1 (mixed or neutral) or 2 (positive)."""
    title, _, body = text.partition(" - ")
    p1, n1 = score_text(title)
    p2, n2 = score_text(body or title)
    pos, neg = 2 * p1 + p2, 2 * n1 + n2
    total = pos + neg
    if total == 0:
        return 1
    net = (pos - neg) / total  # -1 .. +1
    if net >= params.high:
        return 2
    if net <= params.low:
        return 0
    return 1


def sentence_polarity(sentence):
    """Return 'positive', 'negative' or 'neutral' for one sentence."""
    p, n = score_text(sentence)
    if p == n:
        return "neutral"
    return "positive" if p > n else "negative"

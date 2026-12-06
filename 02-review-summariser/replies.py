"""Drafts polite replies from templates. A draft only names themes the reviewer actually raised, makes no promises,
and anything risky is marked for a manager instead of being answered with specifics."""
import re

FORBIDDEN = re.compile(r"\b(refund|compensat\w*|discount|free|voucher|guarantee\w*|promise\w*|we will fix|upgrade|reimburs\w*|at fault|our fault|admit)\b", re.I)


PHRASE = {"Cleanliness": "the cleanliness", "Staff and service": "the staff and service", "Room and bed": "the room",
          "Breakfast and food": "the food", "Location": "the location", "Noise": "the noise level",
          "Value for money": "the value for money", "Facilities": "the facilities"}
POSITIVE_PHRASE = {**PHRASE, "Noise": "the peace and quiet"}


def join(items, positive=False):
    names = [(POSITIVE_PHRASE if positive else PHRASE)[i] for i in items]
    return names[0] if len(names) == 1 else names[0] + " as well as " + names[1]


def draft_reply(label, themes, flags):
    """label: 0/1/2 from the sentiment scorer. themes: {name: polarity}. flags: risk names."""
    pos = [t for t, p in themes.items() if p == "positive"][:2]
    neg = [t for t, p in themes.items() if p == "negative"][:2]
    contact = "If you would like to tell us more, please contact the hotel's guest relations team."
    if flags:
        return ("Thank you for sharing this with us. We are sorry your stay did not go as you hoped, and we take concerns like "
                "this seriously. " + contact)
    if label == 2:
        if pos:
            return (f"Thank you for your kind review. We are delighted that you enjoyed {join(pos, True)}. "
                    "We look forward to welcoming you again.")
        return "Thank you for your kind review. We are delighted that you enjoyed your stay and look forward to welcoming you again."
    if label == 0:
        if neg:
            return (f"Thank you for your honest feedback. We are sorry that {join(neg)} did not meet your expectations. " + contact)
        return "Thank you for your honest feedback. We are sorry your stay did not meet your expectations. " + contact
    if pos and neg:
        return (f"Thank you for your balanced feedback. We are glad that {join(pos, True)} worked well for you, "
                f"and sorry that {join(neg)} fell short. " + contact)
    if neg:
        return f"Thank you for your feedback. We are sorry that {join(neg)} fell short of what you hoped for. " + contact
    if pos:
        return f"Thank you for your feedback. We are glad that {join(pos, True)} worked well for you, and we hope to welcome you again."
    return "Thank you for taking the time to review your stay. We appreciate your feedback."


def check_reply(text):
    """Safety checks that every reply must pass, whether it came from a template or an LLM. Returns a list of problems."""
    problems = []
    if FORBIDDEN.search(text):
        problems.append("promises or compensation")
    if re.search(r"\d", text):
        problems.append("contains digits")
    if re.search(r"https?://|www\.|@", text):
        problems.append("contains a link or email")
    if len(text.split()) >= 60:
        problems.append("too long")
    if not text.strip().lower().startswith("thank"):
        problems.append("does not start with thanks")
    return problems

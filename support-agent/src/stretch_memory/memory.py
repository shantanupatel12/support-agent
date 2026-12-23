"""Stretch: remember a customer's previous three tickets."""
import json, re
from src.common import config

FILE = config.DATA / "memory.json"
FOLLOW_UP = re.compile(r"\b(again|still|same (problem|issue)|as before|last time)\b", re.I)

def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {}

def remember(customer, message, article):
    m = load()
    m[customer] = (m.get(customer, []) + [{"message": message, "article": article}])[-3:]
    FILE.write_text(json.dumps(m, indent=1))

def expand_query(customer, message):
    """For follow-ups only, add the last ticket so vague messages retrieve correctly."""
    hist = load().get(customer, [])
    if hist and FOLLOW_UP.search(message):
        return f"{hist[-1]['message']} {message}", sum(h["article"] == hist[-1]["article"] for h in hist)
    return message, 0

def clear():
    FILE.unlink(missing_ok=True)

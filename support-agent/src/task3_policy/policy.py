"""Task 3: PII redaction and deterministic escalation rules."""
import re
from src.common import config

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
CARD = re.compile(r"(?<![\w-])(?<!\d\.)(?:\d[ -]?){12,18}\d(?![\w-])")
PHONE = re.compile(r"(?<![\w-])\+?\(?\d[\d\s().-]{8,}\d(?![\w-])")

def redact(text: str) -> str:
    text = EMAIL.sub("[EMAIL]", text)
    text = CARD.sub("[CARD]", text)
    # at least 10 digits, so dates such as 2026-12-23 survive
    return PHONE.sub(lambda m: "[PHONE]" if sum(c.isdigit() for c in m[0]) >= 10 else m[0], text)

def redact_obj(o):
    if isinstance(o, str): return redact(o)
    if isinstance(o, dict): return {k: redact_obj(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [redact_obj(v) for v in o]
    return o

# word boundaries matter: a plain substring test for "sue" also matches "issue"
LEGAL = re.compile(r"\b(lawyer|attorney|legal action|court|chargeback|charge back|gdpr|sue|suing|"
                   r"regulator|consumer forum)\b", re.I)
NEGATIVE = {"angry": 2, "furious": 3, "terrible": 2, "worst": 3, "awful": 2, "useless": 2, "hate": 3,
            "scam": 3, "fraud": 3, "ridiculous": 2, "unacceptable": 3, "disgusted": 3, "frustrated": 1,
            "annoyed": 1, "horrible": 2, "pathetic": 3}
POSITIVE = {"thanks": 1, "thank": 1, "great": 1, "love": 2, "please": 1, "good": 1}

OUTAGE = re.compile(r"everyone|all (users|of us)|whole (site|company)|site is down|service is down|outage", re.I)

def sentiment(text: str) -> float:
    """Small lexicon score in [-1, 1]; negative means unhappy."""
    words = re.findall(r"[a-z]+", text.lower())
    neg = sum(NEGATIVE.get(w, 0) for w in words)
    pos = sum(POSITIVE.get(w, 0) for w in words)
    return 0.0 if not neg + pos else (pos - neg) / max(pos + neg, 3)

INTENT = {
    "billing": re.compile(r"\b(pa(y|id|yment)\w*|bill\w*|charg\w*|refund\w*|money|invoice\w*|receipt\w*|plan|"
                          r"subscription|membership|card|bank|price|discount|tax|vat|gst|renew\w*|tier|cheaper)\b", re.I),
    "bug": re.compile(r"\b(error|crash\w*|fail\w*|down|empty|freez\w*|stop\w*|never|not|no|disappear\w*|"
                      r"loops?|closes|different|cannot|can't)\b", re.I),
}

def write_allowed(category: str, message: str) -> bool:
    """A ticket may be edited for a category only if the customer's own words show that intent."""
    pattern = INTENT.get(category)
    return bool(pattern and pattern.search(message))

def requested_refund(text: str) -> float:
    if not re.search(r"refund|money back", text, re.I): return 0.0
    m = re.search(r"(?:\$|USD\s?)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:dollars|usd)", text, re.I)
    return float((m[1] or m[2]).replace(",", "")) if m else 0.0

def must_escalate(message: str, attempts: int = 0, top_score: float = 1.0, refund: float = 0.0,
                  threshold: float = None) -> tuple[bool, str]:
    threshold = config.THRESHOLD if threshold is None else threshold
    if LEGAL.search(message): return True, "legal/chargeback language"
    if sentiment(message) < config.SENTIMENT_THRESHOLD: return True, "negative sentiment"
    if OUTAGE.search(message): return True, "suspected outage"
    if attempts >= 3: return True, "three failed attempts"
    if refund > config.REFUND_CAP: return True, "refund above cap"
    if top_score < threshold: return True, "low retrieval confidence"
    return False, ""

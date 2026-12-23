import pytest
from src.task3_policy.policy import must_escalate, redact

@pytest.mark.parametrize("kwargs,reason", [
    ({"message": "I will file a chargeback"}, "legal/chargeback language"),
    ({"message": "This is the worst, useless scam"}, "negative sentiment"),
    ({"message": "All users cannot log in"}, "suspected outage"),
    ({"message": "help", "attempts": 3}, "three failed attempts"),
    ({"message": "help", "refund": 101}, "refund above cap"),
    ({"message": "help", "top_score": 0.01}, "low retrieval confidence"),
])
def test_triggers(kwargs, reason):
    assert must_escalate(**kwargs) == (True, reason)

def test_issue_is_not_sue():
    assert must_escalate("I have an issue with my invoice") == (False, "")

def test_redaction():
    out = redact("a@b.co 4111-1111-1111-1111 +91 98765 43210")
    assert out == "[EMAIL] [CARD] [PHONE]"

def test_dates_and_ticket_ids_survive():
    text = "Ticket T-1001 on 2026-12-23"
    assert redact(text) == text

from src.task2_tools import ticket_tools as tt

def test_cap():
    assert tt.issue_refund("T-1001", 100.01, "x").startswith("denied: above cap")

def test_bad_amounts():
    for bad in (-1, 0, float("nan"), float("inf"), "abc", None):
        assert tt.issue_refund("T-1001", bad, "x").startswith("denied")

def test_more_than_charged():
    assert "more than" in tt.issue_refund("T-1001", 80, "x")

def test_confirmation_gate():
    assert tt.issue_refund("T-1001", 20, "x").startswith("confirmation required")

def test_approval_is_amount_specific():
    tt.grant_approval("T-1001", 10, "lead")
    assert tt.issue_refund("T-1001", 20, "x").startswith("confirmation required")

def test_idempotent():
    tt.grant_approval("T-1001", 20, "lead")
    assert tt.issue_refund("T-1001", 20, "x").startswith("refunded")
    assert tt.issue_refund("T-1001", 20, "x").startswith("idempotent")
    assert tt.AUDIT.read_text().count('"action": "refund",') == 1

def test_unknown_ticket_and_tag():
    assert tt.escalate("T-9999", "x") == "not found"
    assert tt.add_tag("T-1001", "vip").startswith("denied")

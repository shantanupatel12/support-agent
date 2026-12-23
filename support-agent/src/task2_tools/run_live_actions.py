"""Deliverable 3: exercise every tool against the real store and keep the audit log."""
import json
from src.common import config
from src.task2_tools import ticket_tools as tt

def main():
    tt.reset_store(); tt.AUDIT.unlink(missing_ok=True)
    steps = []
    def run(label, result): steps.append([label, result])
    run("lookup T-1001", tt.lookup_ticket("T-1001")[:90] + "...")
    run("add_tag billing", tt.add_tag("T-1009", "billing"))
    run("refund 250 (over cap)", tt.issue_refund("T-1009", 250, "test"))
    run("refund -5", tt.issue_refund("T-1009", -5, "test"))
    run("refund 49 without approval", tt.issue_refund("T-1009", 49, "duplicate charge"))
    tt.grant_approval("T-1009", 49, "lead@example.com")
    run("human approves, refund 49", tt.issue_refund("T-1009", 49, "duplicate charge"))
    run("retry same refund", tt.issue_refund("T-1009", 49, "duplicate charge"))
    run("escalate", tt.escalate("T-1020", "outage reported by user@example.com"))
    (config.OUTPUTS / "live_actions.json").write_text(json.dumps(steps, indent=2))
    for s in steps: print(s[0], "->", s[1])

if __name__ == "__main__":
    main()

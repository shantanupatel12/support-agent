"""Deliverable 6: redaction before/after and proof that logs and traces hold no raw PII."""
import json
from src.common import config
from src.task2_tools import ticket_tools as tt
from src.task3_policy.policy import redact, EMAIL, CARD, PHONE

SAMPLE = "I am at asha@example.com, card 4111 1111 1111 1111, phone +91 98765 43210."

def main():
    after = redact(SAMPLE)
    tt.escalate("T-1002", SAMPLE)
    files = [tt.AUDIT] + sorted(config.TRACES.glob("*.json"))
    leaks = [f"{f.name}: {m}" for f in files
             for p in (EMAIL, CARD) for m in p.findall(f.read_text())]
    leaks += [f.name for f in files if "98765 43210" in f.read_text()]
    out = {"before": SAMPLE, "after": after, "files_scanned": len(files), "leaks": leaks}
    (config.OUTPUTS / "redaction_proof.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()

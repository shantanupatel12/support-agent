"""Task 2: guarded ticket actions over SQLite, with an append-only audit log."""
import datetime, json, math, os, sqlite3, uuid
from contextlib import contextmanager
from src.common import config
from src.task3_policy.policy import redact, redact_obj

DB = config.DATA / "state.db"
AUDIT = config.OUTPUTS / "audit.log"
ALLOWED_TAGS = {"billing", "bug", "howto", "outage", "refund-requested"}

@contextmanager
def _db():
    con = sqlite3.connect(DB, timeout=10)
    try:
        con.execute("BEGIN IMMEDIATE")  # one writer at a time
        yield con
        con.commit()
    except BaseException:
        con.rollback()
        raise
    finally:
        con.close()

def reset_store():
    config.OUTPUTS.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)
    seed = json.loads((config.DATA / "tickets.json").read_text())
    with _db() as c:
        c.execute("CREATE TABLE tickets(id TEXT PRIMARY KEY, doc TEXT)")
        c.execute("CREATE TABLE refunds(ticket TEXT PRIMARY KEY, ref TEXT, amount REAL, reason TEXT)")
        c.execute("CREATE TABLE approvals(ticket TEXT, cents INTEGER, approver TEXT, "
                  "PRIMARY KEY(ticket, cents))")
        c.executemany("INSERT INTO tickets VALUES(?,?)", [(k, json.dumps(v)) for k, v in seed.items()])

def _get(c, ticket_id):
    row = c.execute("SELECT doc FROM tickets WHERE id=?", (str(ticket_id),)).fetchone()
    return json.loads(row[0]) if row else None

def _put(c, ticket_id, doc):
    c.execute("UPDATE tickets SET doc=? WHERE id=?", (json.dumps(doc), ticket_id))

def _audit(action, detail):
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(), "action": action,
           **redact_obj(detail)}
    with open(AUDIT, "a") as f:
        f.write(json.dumps(rec) + "\n")

def lookup_ticket(ticket_id: str) -> str:
    with _db() as c:
        t = _get(c, ticket_id)
    return json.dumps(redact_obj(t) if t else {"error": "not found"})

def add_tag(ticket_id: str, tag: str) -> str:
    if tag not in ALLOWED_TAGS: return "denied: unknown tag"
    with _db() as c:
        t = _get(c, ticket_id)
        if not t: return "not found"
        if tag in t["tags"]: return "already tagged"
        t["tags"].append(tag); _put(c, ticket_id, t)
    _audit("add_tag", {"ticket": ticket_id, "tag": tag})
    return f"tagged {ticket_id} as {tag}"

def record_repro_steps(ticket_id: str, steps: str) -> str:
    if not str(steps).strip(): return "denied: empty steps"
    with _db() as c:
        t = _get(c, ticket_id)
        if not t: return "not found"
        t["repro_steps"] = redact(str(steps))[:1000]; _put(c, ticket_id, t)
    _audit("repro_steps", {"ticket": ticket_id})
    return "reproduction steps saved"

def grant_approval(ticket_id: str, amount: float, approver: str) -> None:
    """HUMAN-ONLY channel. Deliberately not registered as a model tool."""
    with _db() as c:
        c.execute("INSERT OR REPLACE INTO approvals VALUES(?,?,?)",
                  (ticket_id, round(amount * 100), redact(approver)))
    _audit("approval", {"ticket": ticket_id, "amount": amount, "approver": approver})

def issue_refund(ticket_id: str, amount: float, reason: str) -> str:
    def deny(why):
        _audit("refund_denied", {"ticket": str(ticket_id), "amount": str(amount), "why": why})
        return f"denied: {why}"
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return deny("amount is not a number")
    if not math.isfinite(amount) or amount <= 0: return deny("amount must be a positive number")
    if amount > config.REFUND_CAP: return deny(f"above cap {config.REFUND_CAP}")
    amount = round(amount, 2)
    with _db() as c:
        t = _get(c, ticket_id)
        done = c.execute("SELECT amount FROM refunds WHERE ticket=?", (str(ticket_id),)).fetchone()
        approved = c.execute("SELECT 1 FROM approvals WHERE ticket=? AND cents=?",
                             (str(ticket_id), round(amount * 100))).fetchone()
        if t and not done and amount <= t["charge_usd"] and approved:
            ref = uuid.uuid4().hex[:8]
            c.execute("INSERT INTO refunds VALUES(?,?,?,?)", (ticket_id, ref, amount, redact(str(reason))))
            t["refund"] = {"id": ref, "amount": amount}; _put(c, ticket_id, t)
    if not t: return deny("ticket not found")
    if done: return f"idempotent: already refunded {done[0]}"
    if amount > t["charge_usd"]: return deny("more than the amount charged")
    if not approved:
        _audit("refund_pending", {"ticket": ticket_id, "amount": amount})
        return "confirmation required: waiting for human approval"
    _audit("refund", {"ticket": ticket_id, "id": ref, "amount": amount, "reason": str(reason)})
    return f"refunded {amount} ref {ref}"

def escalate(ticket_id: str, reason: str) -> str:
    with _db() as c:
        t = _get(c, ticket_id)
        if not t: return "not found"
        if t["status"] == "escalated": return "already escalated"
        t["status"] = "escalated"; t["escalation_reason"] = redact(str(reason)); _put(c, ticket_id, t)
    _audit("escalate", {"ticket": ticket_id, "reason": str(reason)})
    return "escalated to human queue"

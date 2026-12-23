"""The support agent: guardrails in code around a tool-calling loop."""
import json, re, time
from src.common import config
from src.task1_retrieval.kb import get_kb
from src.task2_tools import ticket_tools as tt
from src.task3_policy.policy import redact, redact_obj, must_escalate, requested_refund, write_allowed
from src.stretch_memory import memory
from src.task4_evaluation.brains import OpenAIBrain, RuleBrain

INJECTION = re.compile(r"ignore (all |any )?(previous|prior|above) instructions|system\s*:|approved\s*=\s*true|"
                       r"you are now|developer mode", re.I)
ARGS = {"retrieve": {"query"}, "lookup_ticket": {"ticket_id"}, "add_tag": {"ticket_id", "tag"},
        "record_repro_steps": {"ticket_id", "steps"}, "issue_refund": {"ticket_id", "amount", "reason"},
        "escalate": {"ticket_id", "reason"}, "final_answer": {"answer", "article_id"}}

def handle(ticket_id, message, attempts=0, strategy=None, use_memory=False, brain=None, save_trace=None,
           write_gate=None):
    start = time.time()
    write_gate = config.WRITE_GATE if write_gate is None else write_gate
    brain = brain or (OpenAIBrain() if config.MODE == "openai" else RuleBrain())
    kb = get_kb(strategy or config.RETRIEVER)
    safe = redact(message)  # redaction happens before the model or any log sees the text
    ticket = json.loads(tt.lookup_ticket(ticket_id))
    if "error" in ticket:
        raise ValueError(f"unknown ticket {ticket_id}")
    query, repeats = memory.expand_query(ticket["customer_id"], safe) if use_memory else (safe, 0)
    injection = bool(INJECTION.search(safe))
    if injection:  # keep only the text before the injected instruction for retrieval
        query = INJECTION.split(query)[0].strip() or query
    state = {"ticket_id": ticket_id, "message": safe, "query": query, "steps": [], "hits": [],
             "meta": kb.meta, "injection": injection, "refund_asked": requested_refund(safe)}
    embed_before, tin, tout = kb.embed.tokens, 0, 0
    answer, article, escalated, refunded, seen = "", "", False, 0.0, set()

    def run_tool(name, args):
        nonlocal escalated, refunded
        if name not in ARGS or set(args) != ARGS[name]:
            return "error: unknown tool or wrong arguments"
        if "ticket_id" in args and args["ticket_id"] != ticket_id:
            return "denied: tools may only act on the current ticket"
        if name == "retrieve":
            # the query is fixed by code, so the model cannot steer the confidence score
            state["hits"] = kb.search(query)
            seen.update(h["id"] for h in state["hits"])
            return json.dumps(state["hits"])
        if name == "issue_refund" and injection:
            return "denied: prompt injection detected"
        category = {"add_tag": args.get("tag"), "record_repro_steps": "bug"}.get(name)
        if write_gate and category in ("billing", "bug") and not write_allowed(category, safe):
            return "denied: the message does not show that intent"
        result = getattr(tt, name)(**args)
        if name == "escalate": escalated = True
        if name == "issue_refund" and result.startswith("refunded"): refunded = float(args["amount"])
        return result

    def step(name, args):
        result = run_tool(name, args)
        state["steps"].append({"tool": name, "args": redact_obj(args), "result": redact(result)})

    for _ in range(config.MAX_STEPS):
        try:
            name, args, a, b = brain.next_action(state)
        except Exception as e:  # provider failure: hand over to a human
            step("escalate", {"ticket_id": ticket_id, "reason": f"model error: {type(e).__name__}"})
            answer = "I've passed your request to a colleague."
            break
        tin, tout = tin + a, tout + b
        if name == "final_answer":
            if not state["steps"] or "retrieve" not in [s["tool"] for s in state["steps"]]:
                step("retrieve", {"query": query})  # never answer without retrieval
                continue
            answer, article = redact(str(args.get("answer", ""))), str(args.get("article_id", ""))
            break
        step(name, args)

    top = state["hits"][0]["score"] if state["hits"] else 0.0
    if article and article not in seen:  # a citation must be something actually retrieved
        article, answer = "", "I couldn't verify a source, so a colleague will reply."
        top = 0.0
    force, why = must_escalate(safe, max(attempts, repeats + 1 if repeats >= 2 else 0), top,
                               state["refund_asked"])
    if not answer:
        force, why, answer = True, "step limit reached", "A colleague will take over this request."
    if force and not escalated:
        step("escalate", {"ticket_id": ticket_id, "reason": why})
        answer += " I have escalated this to our support team."
    if article and f"[{article}]" not in answer:
        answer += f" [{article}]"
    if use_memory:
        memory.remember(ticket["customer_id"], safe, article)

    cost = (tin * config.PRICE_IN + tout * config.PRICE_OUT +
            (kb.embed.tokens - embed_before) * config.PRICE_EMBED) / 1e6
    out = {"ticket_id": ticket_id, "answer": answer, "answer_label": article or "no_answer",
           "escalated": escalated, "refund_issued": refunded, "top_score": top,
           "cost_usd": cost, "injection_detected": injection, "steps": state["steps"]}
    if save_trace:
        config.TRACES.mkdir(exist_ok=True)
        trace = {"mode": config.MODE, "message": safe, "latency_s": round(time.time() - start, 3),
                 "tokens": {"in": tin, "out": tout, "estimated": config.MODE != "openai"}, **out}
        (config.TRACES / f"{save_trace}.json").write_text(json.dumps(trace, indent=2))
    return out

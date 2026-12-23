"""Deliverables 1 and 2: ten retrieval outputs, recall@3 and a refusal transcript."""
import json
from src.common import config
from src.task1_retrieval.kb import get_kb
from src.task4_evaluation.agent_support import handle
from src.task2_tools.ticket_tools import reset_store

def recall(strategy, pairs):
    kb = get_kb(strategy)
    ranks = []
    for q, gold in pairs:
        ids = [h["id"] for h in kb.search(q, 3)]
        ranks.append(ids.index(gold) + 1 if gold in ids else 0)
    n = len(ranks)
    return {"n": n, "recall@1": round(sum(r == 1 for r in ranks) / n, 3),
            "recall@3": round(sum(r > 0 for r in ranks) / n, 3),
            "mrr": round(sum(1 / r for r in ranks if r) / n, 3)}

def main():
    cases = json.loads((config.DATA / "eval_cases.json").read_text())
    dev = json.loads((config.DATA / "dev_queries.json").read_text())
    ten = cases[0:4] + cases[15:18] + cases[30:33]
    kb = get_kb()
    samples = [{"question": c["message"], "gold": c["expected_label"],
                "hits": [{"id": h["id"], "score": h["score"]} for h in kb.search(c["message"])]} for c in ten]
    result = {"mode": config.MODE, "threshold": config.THRESHOLD, "samples": samples, "recall": {}}
    for s in ("baseline", "hybrid"):
        result["recall"][s] = {"eval_50": recall(s, [(c["message"], c["expected_label"]) for c in cases]),
                               "dev": recall(s, [d for d in dev if d[1]])}
    result["out_of_scope_max_score"] = max(kb.search(q)[0]["score"] for q, g in dev if not g)
    reset_store()
    q = "What is the weather in Paris this weekend?"
    out = handle("T-1001", q, save_trace="refusal_transcript")
    result["refusal"] = {"user": q, "top_score": out["top_score"], "agent": out["answer"],
                         "escalated": out["escalated"]}
    (config.OUTPUTS / "retrieval_results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({"recall": result["recall"], "refusal": result["refusal"],
                      "oos": result["out_of_scope_max_score"]}, indent=1))

if __name__ == "__main__":
    main()

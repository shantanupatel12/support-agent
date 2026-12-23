# Customer Support Agent (Topic 8)

Grounded answers, guarded ticket actions, policy escalation, PII redaction and a 50-case evaluation.

## Setup (Python 3.12+)
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py                # offline mode, no API key needed
```

## Live mode (OpenAI)
```bash
export OPENAI_API_KEY=...        # PowerShell: $env:OPENAI_API_KEY="..."
export AGENT_MODE=openai
python run_all.py
python report/generate_report.py
```
The offline mode replaces the LLM with deterministic rules and the embeddings with TF-IDF.
The committed results are **offline** results. The live path has been tested only with a fake client.
Recalibrate `RETRIEVAL_THRESHOLD` with `data/dev_queries.json` before trusting live numbers.

## Run one task
| Task | Command |
|---|---|
| 1 Retrieval | `python -m src.task1_retrieval.run_retrieval` |
| 2 Ticket actions | `python -m src.task2_tools.run_live_actions` |
| 3 Redaction proof | `python -m src.task3_policy.run_redaction` |
| 4 Evaluation | `python -m src.task4_evaluation.eval_support` |
| Tests | `python -m pytest tests -v` |
| Rebuild data | `python build_data.py` |
| Report | `python report/generate_report.py` |

## Layout
`src/common` settings and embeddings; `src/task1_retrieval` ... `src/task4_evaluation` one folder per task;
`src/stretch_memory`; `kb/` 24 articles; `data/` 50 tickets and 50 cases; `tests/`; `traces/`; `outputs/`.

All names, emails, phone and card numbers are synthetic test values.

## Reflection
The main lesson was that safety has to live in code, not in the prompt. The starter refund tool accepted an `approved` flag from the model, so the model could approve itself. I removed that argument: approval is now written by a separate human-only function and is tied to one ticket and one amount. The same idea applies elsewhere. Tools act only on the current ticket, amounts are checked for type, sign, cap and original charge, and a database key stops a second payment.

Testing exposed problems that reading the code had not. A plain substring check for "sue" would have fired on "issue". My first offline embedder scored a weather question above the refusal threshold, so the agent answered it with a login article. The card pattern flagged long decimals in traces as card numbers. An outage escalated only when retrieval happened to pick a bug article, so it became a policy rule.

The single measured improvement was an intent check before ticket edits. It removed the one harmful action (a billing tag on a how-to ticket) without changing correctness. Hybrid retrieval, which I expected to help, made no difference to the end-to-end scores.

Correctness is still only 72% in offline mode. Word-matching retrieval misses paraphrases such as "bring in my spreadsheet", and escalation precision is low because weak retrieval sends answerable questions to humans. The next step is to run with real embeddings, recalibrate the threshold, and have a second person write fresh test cases.

I would also report containment only next to correctness. A contained ticket with a wrong answer still counts against the customer, so correct containment, 68% here, is the figure I would defend. Cost per ticket in this run is an estimate and should be measured again with real token usage.

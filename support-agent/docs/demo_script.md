# Demo video script (about 5 minutes)

1. Show the folder layout (30 s).
2. `python run_all.py` and narrate each section (90 s).
3. Open `outputs/audit.log`: cap denial, pending approval, approved refund, idempotent retry (45 s).
4. Open `traces/adv-injection.json` and `traces/bug_outage.json` (45 s).
5. `pytest tests -v` (30 s).
6. Results: harmful actions 1 to 0, then the known failures (60 s).
State clearly which mode you are running (offline or openai).

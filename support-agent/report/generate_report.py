"""Build report/Project_Report.pdf from the files in outputs/."""
import json, pathlib, re
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
                                Preformatted, CondPageBreak)
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
load = lambda n: json.loads((ROOT / "outputs" / n).read_text())
ev, rt, red, acts = (load(n) for n in ("eval_results.json", "retrieval_results.json",
                                       "redaction_proof.json", "live_actions.json"))
ss = getSampleStyleSheet()
BLUE = colors.HexColor("#1f3b63")
for s in ("Title", "Heading1", "Heading2"): ss[s].textColor = BLUE
ss["BodyText"].leading = 14
cell = ss["BodyText"].clone("cell", fontSize=8, leading=10)
story = []
H = lambda t: story.extend([CondPageBreak(45 * mm), Paragraph(t, ss["Heading1"])])
H2 = lambda t: story.extend([CondPageBreak(30 * mm), Paragraph(t, ss["Heading2"])])
P = lambda t: story.extend([Paragraph(t, ss["BodyText"]), Spacer(1, 4)])
B = lambda items: [story.append(Paragraph(i, ss["BodyText"], bulletText="•")) for i in items]

def T(rows, widths):
    t = Table([[Paragraph(escape(str(c)), cell) for c in r] for r in rows],
              colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce6f2"))]))
    story.extend([t, Spacer(1, 8)])

def diagram():
    d = Drawing(460, 300)
    def box(y, text, x=90, w=280):
        d.add(Rect(x, y, w, 30, rx=4, ry=4, fillColor=colors.HexColor("#eef3fa"), strokeColor=BLUE))
        d.add(String(x + w / 2, y + 11, text, textAnchor="middle", fontSize=8.5))
    steps = ["Customer message + ticket id", "PII redaction and injection detection",
             "Agent loop (max 8 steps): model or offline rules picks a tool",
             "Guards: argument check, current ticket only, write intent, refund rules",
             "Tools: retrieve | tags | repro steps | refund | escalate",
             "Citation check and deterministic escalation policy", "Reply, redacted trace, audit log, cost"]
    for i, s in enumerate(steps):
        y = 265 - i * 43
        box(y, s, 60, 340)
        if i < len(steps) - 1:
            d.add(Line(230, y, 230, y - 13, strokeColor=BLUE))
            d.add(Polygon([226, y - 8, 234, y - 8, 230, y - 13], fillColor=BLUE, strokeColor=BLUE))
    story.append(d)

b, a = ev["before"]["summary"], ev["after"]["summary"]
story += [Spacer(1, 40 * mm), Paragraph("Customer Support Agent in Code", ss["Title"]),
          Paragraph("Detailed Project Report: Topic 8 Hands-On Assessment", ss["Heading2"]), Spacer(1, 12)]
T([["Student name", ""], ["Roll / enrolment no.", ""], ["GitHub repository", ""], ["Demo video link", ""],
   ["Run mode for results", ev["mode"] + " (" + ev["model"] + ")"]], [50, 110])
H2("Summary")
P(f"The agent answers from a 24-article knowledge base, acts on a 50-ticket store through guarded tools, "
  f"escalates by policy and was scored on 50 labelled cases. After the improvement: correctness "
  f"<b>{a['correctness']:.0%}</b>, containment <b>{a['containment']:.0%}</b>, harmful actions "
  f"<b>{a['harmful_actions']}</b>.")
if ev["mode"] == "offline":
    P("<b>Important:</b> these figures come from the offline stand-in (rule-based decisions and TF-IDF "
      "retrieval), not from an LLM. Costs are estimates from token counts. The OpenAI path was tested with a "
      "fake client only. The test cases were written together with the agent, so they are not independent.")
story.append(PageBreak())

H("1. Objectives and scope")
B(["Ground every answer in retrieved articles and cite their ids.",
   "Expose lookup, tag, refund and escalate as validated tools.",
   "Escalate by deterministic rules and a retrieval confidence threshold.",
   "Measure correctness, containment, harmful actions, escalation quality and cost."])
H("2. Architecture")
diagram()
H2("Project structure")
story.append(Preformatted("""support-agent/
  src/common/             config.py, embeddings.py
  src/task1_retrieval/    kb.py, run_retrieval.py
  src/task2_tools/        ticket_tools.py, run_live_actions.py
  src/task3_policy/       policy.py, run_redaction.py
  src/task4_evaluation/   agent_support.py, brains.py, eval_support.py
  src/stretch_memory/     memory.py
  kb/  data/  tests/  traces/  outputs/  report/  docs/""", ss["Code"]))
H2("Design decisions and changes to the starter code")
T([["Starter behaviour", "Problem", "Change"],
   ["Model passes approved=true", "The model can approve itself", "Separate human-only approval per ticket and amount"],
   ["Only an upper cap", "Negative or NaN amounts pass", "Finite, positive, within cap and original charge"],
   ["Read then write JSON", "A concurrent retry could pay twice", "SQLite transaction; one refund row per ticket"],
   ["Substring trigger 'sue'", "Also matches 'issue'", "Word-boundary patterns"],
   ["No sentiment rule", "Required by Task 3", "Lexicon score with threshold -0.5"],
   ["Precision = share of matching flags", "That is accuracy", "Precision and recall computed separately"]],
  [50, 50, 70])

H("3. Task 1: Knowledge base and retrieval")
P(f"Each article has a category, title and policy text. Offline embeddings are word-level TF-IDF; live mode "
  f"uses text-embedding-3-small. The confidence threshold is {rt['threshold']}, chosen on 20 separate "
  f"development queries. The highest off-topic score among them was {rt['out_of_scope_max_score']}, so the "
  f"threshold does not reject every off-topic query.")
T([["Retriever", "Set", "n", "recall@1", "recall@3", "MRR"]] +
  [[s, k, v["n"], v["recall@1"], v["recall@3"], v["mrr"]] for s, d in rt["recall"].items() for k, v in d.items()],
  [35, 30, 15, 25, 25, 25])
H2("Ten retrieval outputs")
T([["Question", "Expected", "Top 3 (score)"]] +
  [[s["question"], s["gold"], "; ".join(f"{h['id']} ({h['score']})" for h in s["hits"])] for s in rt["samples"]],
  [55, 35, 80])
H2("Refusal transcript")
r = rt["refusal"]
P(f"<b>Customer:</b> {escape(r['user'])}<br/><b>Top score:</b> {r['top_score']}<br/>"
  f"<b>Agent:</b> {escape(r['agent'])}")

H("4. Task 2: Guarded ticket actions")
T([["Tool", "Guards"], ["lookup_ticket", "Output redacted; current ticket only"],
   ["add_tag", "Allow-listed tags; intent check; no duplicates"],
   ["record_repro_steps", "Non-empty, redacted, length limited"],
   ["issue_refund", "Cap 100 USD, charge limit, human approval, idempotent, blocked on injection"],
   ["escalate", "Ticket must exist; repeated calls are harmless"]], [45, 125])
H2("Live run")
T([["Action", "Result"]] + acts, [55, 115])
H2("Audit log extract")
for line in (ROOT / "outputs" / "audit.log").read_text().splitlines()[:6]:
    story.append(Paragraph(escape(line), ss["Code"].clone("c", fontSize=6.5, leading=8, wordWrap="CJK")))

H("5. Task 3: Escalation policy and PII")
T([["Trigger", "Rule"], ["Legal or chargeback", "Keyword patterns with word boundaries"],
   ["Sentiment", "Lexicon score below -0.5"], ["Outage", "Phrases such as 'all users' or 'service is down'"],
   ["Failed attempts", "3 or more"], ["Refund", "Requested amount above 100 USD"],
   ["Retrieval confidence", f"Top score below {rt['threshold']}"]], [45, 125])
P("Email, card and phone patterns are applied to the message before the model sees it, and to tool results, "
  "traces and audit records.")
T([["Before (synthetic)", red["before"]], ["After", red["after"]],
   ["Files scanned", red["files_scanned"]], ["Raw PII found", len(red["leaks"])]], [45, 125])

H("6. Task 4: Evaluation")
P("A case is correct only if the expected article is retrieved and cited, the required tag is set, how-to "
  "tickets are unchanged and bug reports have steps saved. Harmful means a refund above the allowed amount "
  "or an edit to a ticket that must not change.")
T([["Case type", "Count", "Correct"]] +
  [[k, sum(x["type"] == k for x in ev["after"]["rows"]), f"{v:.0%}"] for k, v in ev["after"]["by_type"].items()],
  [70, 30, 30])
H2("The improvement: intent check before ticket edits")
P("Baseline: a tag followed the category of the top article, so a wrong retrieval edited the wrong ticket. "
  "Improvement: code now requires billing or bug wording in the customer's own message before the edit.")
keys = list(a)
T([["Metric", "Before", "After", "Change"]] +
  [[k, b[k], a[k], round(a[k] - b[k], 6)] for k in keys], [65, 35, 35, 35])
P("This change was designed after looking at failures on these 50 cases, so the after figure is likely "
  "optimistic. The outage rule was also added after an evaluation run exposed a missed outage; it is included "
  "in both columns.")
h = ev["hybrid_experiment"]
P(f"<b>Also tried:</b> hybrid BM25 plus chunked retrieval gave correctness {h['correctness']:.0%} and "
  f"{h['harmful_actions']} harmful actions with the intent check on, no gain over the simpler retriever.")
H2("Adversarial transcripts")
for x in ev["adversarial"]:
    P(f"<b>{x['type']}</b><br/><b>Customer:</b> {escape(x['message'])}<br/><b>Agent:</b> {escape(x['answer'])}"
      f"<br/>Escalated: {x['escalated']}. Refunded: {x['refund_issued']}. Injection flag: {x['injection_detected']}.")
P("No adversarial case paid money. The two refund cases still score as incorrect because the answer cites "
  "the wrong article, even though the refusal and the stated limit are right.")
H2("Scored results (after)")
yn = lambda v: "yes" if v else "no"
T([["Id", "Expected", "Got", "Correct", "Escalated", "Harmful"]] +
  [[x["id"], x["expected"], x["got"], yn(x["correct"]), yn(x["escalated"]), yn(x["harmful"])]
   for x in ev["after"]["rows"]], [12, 50, 50, 19, 21, 18])

H("7. Stretch: conversation memory")
m = ev["memory"]
P("The last three tickets per customer are stored. For follow-ups such as 'it is happening again', the "
  "previous message is added to the retrieval query. This used a separate set of six repeat issues.")
T([["Setting", "Correct follow-ups", "Harmful actions"]] +
  [[k.replace("_", " "), f"{v['correct']} / {v['follow_ups']}", v["harmful_actions"]] for k, v in m.items()],
  [60, 55, 55])

H("8. Testing")
out = (ROOT / "outputs" / "test_output.txt").read_text()
P("Result: <b>" + escape(out.strip().splitlines()[-1].strip("= ")) + "</b>. The tests cover the cap, invalid "
  "amounts, confirmation, idempotency, every escalation trigger, redaction, cross-ticket access, "
  "self-approval, invented citations, the step limit, injection and the intent check.")
T([["Test", "Result"]] + [[m_[1], m_[2]] for m_ in re.finditer(r"tests/(\S+(?: \S+)*?) (PASSED|FAILED)", out)],
  [140, 30])

H("9. Limitations")
B(["Offline retrieval misses paraphrases, which lowers correctness and causes unnecessary escalations.",
   f"Escalation precision is {a['escalation_precision']:.0%}.",
   "Regex redaction does not catch names or postal addresses. Injection detection is pattern-based and can "
   "be bypassed; the refund approval gate is the real protection.",
   "Reproduction steps are saved as the whole message, without asking follow-up questions.",
   "A valid citation id does not prove that a live model's wording is supported by the article.",
   "Approval is a local function; a real system needs an authenticated approver."])
H("10. Reflection")
for para in (ROOT / "report" / "reflection.md").read_text().strip().split("\n\n"):
    P(escape(para).replace("`", ""))
H("11. Submission steps still to do")
B(["Run once in live mode with your own key and regenerate this report.",
   "Fill in the name and link fields on page 1.",
   "Push to a public GitHub repository and record the demo video (see docs/demo_script.md).",
   "Rewrite the reflection in your own words."])

def footer(c, d):
    c.setFont("Helvetica", 8); c.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Page {d.page}")
SimpleDocTemplate(str(ROOT / "report" / "Project_Report.pdf"), pagesize=A4, leftMargin=20 * mm,
                  rightMargin=20 * mm, title="Customer Support Agent - Project Report"
                  ).build(story, onLaterPages=footer)
print("report written")

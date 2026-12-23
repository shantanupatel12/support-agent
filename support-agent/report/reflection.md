The main lesson was that safety has to live in code, not in the prompt. The starter refund tool accepted an `approved` flag from the model, so the model could approve itself. I removed that argument: approval is now written by a separate human-only function and is tied to one ticket and one amount. The same idea applies elsewhere. Tools act only on the current ticket, amounts are checked for type, sign, cap and original charge, and a database key stops a second payment.

Testing exposed problems that reading the code had not. A plain substring check for "sue" would have fired on "issue". My first offline embedder scored a weather question above the refusal threshold, so the agent answered it with a login article. The card pattern flagged long decimals in traces as card numbers. An outage escalated only when retrieval happened to pick a bug article, so it became a policy rule.

The single measured improvement was an intent check before ticket edits. It removed the one harmful action (a billing tag on a how-to ticket) without changing correctness. Hybrid retrieval, which I expected to help, made no difference to the end-to-end scores.

Correctness is still only 72% in offline mode. Word-matching retrieval misses paraphrases such as "bring in my spreadsheet", and escalation precision is low because weak retrieval sends answerable questions to humans. The next step is to run with real embeddings, recalibrate the threshold, and have a second person write fresh test cases.

I would also report containment only next to correctness. A contained ticket with a wrong answer still counts against the customer, so correct containment, 68% here, is the figure I would defend. Cost per ticket in this run is an estimate and should be measured again with real token usage.

---
name: ask-dude
description: Get Dude's answer to a question. Use when they ask Dude something, want an explanation or advice, or help thinking something through.
metadata:
  batiyao-asks: Ask Dude why the sky is blue; Dude, what should I cook tonight?; Explain this to me like I'm five
  batiyao-takes: a few seconds; if queued, Dude answers later
---

1. Call ask_dude with `question` in the person's own words. Set `context` only if they gave background Dude needs to answer well.

2. If the result has an answer, give that answer to the person. If the result status is queued, tell them Dude will answer later and give them the task_id from the result, so they can check on it.

If the call fails, tell the person why in one sentence. Don't call again unless they ask.

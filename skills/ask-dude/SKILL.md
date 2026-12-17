---
name: ask-dude
description: Get Dude's answer to a question. Use when they ask Dude something, want an explanation or advice, or help thinking something through.
metadata:
  batiyao-asks: Ask Dude why the sky is blue; Dude, what should I cook tonight?; Explain this to me like I'm five
  batiyao-takes: about a minute
---

1. Call ask_dude with `question` in the person's own words. Set `context` only if they gave background Dude needs to answer well.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The answer is in the result; give it to the person.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

---
name: summarize-text
description: Get a short plain summary of text they send. Use when they ask to summarize, shorten, or explain what a piece of text says.
metadata:
  batiyao-asks: Summarize this article; What does this message say, briefly?; Shorten this for me
  batiyao-takes: about a minute
---

1. Call summarize_text with `text` exactly as the person sent it. Set `length` to short only if they asked for something very brief, and to medium only if they asked for more detail; otherwise leave `length` out.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The summary is in the result; give it to the person.

If the person hasn't sent any text yet, ask them to paste it. If it fails, tell the person why in one sentence. Don't start again unless they ask.

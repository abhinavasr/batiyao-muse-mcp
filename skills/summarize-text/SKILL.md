---
name: summarize-text
description: Get a short plain summary of text they send. Use when they ask to summarize, shorten, or explain what a piece of text says.
metadata:
  batiyao-asks: Summarize this article; What does this message say, briefly?; Shorten this for me
  batiyao-takes: a few seconds; if queued, Dude answers later
---

1. Call summarize_text with `text` exactly as the person sent it. Set `length` to short only if they asked for something very brief, and to medium only if they asked for more detail; otherwise leave `length` out.

2. Give the person the summary. If the result status is queued instead, tell them Dude will summarize it later and give them the task_id.

If the person hasn't sent any text yet, ask them to paste it. If the call fails, tell them why in one sentence.

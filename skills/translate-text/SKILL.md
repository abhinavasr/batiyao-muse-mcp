---
name: translate-text
description: Get text translated into another language. Use when they ask to translate something or what words mean in another language.
metadata:
  batiyao-asks: Translate this into Hindi; What does this mean in English?; Say thank you in Japanese
  batiyao-takes: a few seconds; if queued, Dude answers later
---

1. Call translate_text with `text` exactly as the person sent it. Set `to_language` only if they named the language they want.

2. Give the person the translation. If the result status is queued instead, tell them Dude will translate it later and give them the task_id.

If the person hasn't sent any text yet, ask them for it. If the call fails, tell them why in one sentence.

---
name: translate-text
description: Get text translated into another language. Use when they ask to translate something or what words mean in another language.
metadata:
  batiyao-asks: Translate this into Hindi; What does this mean in English?; Say thank you in Japanese
  batiyao-takes: about a minute
---

1. Call translate_text with `text` exactly as the person sent it. Set `to_language` only if they named the language they want.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The translation is in the result; give it to the person.

If the person hasn't sent any text yet, ask them for it. If it fails, tell the person why in one sentence. Don't start again unless they ask.

---
name: draft-a-post
description: Get a ready-to-paste Batiyao post drafted from an idea. Use when they ask to draft, write, or find the words for a post.
metadata:
  batiyao-asks: Draft a post about my trip; Help me word a post; Write a post saying thank you
  batiyao-takes: about a minute
---

1. Call draft_batiyao_post with `idea` in the person's own words. Set `tone` only if they asked for a particular tone, such as funny or heartfelt.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The post_text is in the result; show it to the person exactly as returned, ready to paste. Don't post it for them.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

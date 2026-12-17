---
name: draft-a-post
description: Get a ready-to-paste Batiyao post drafted from an idea. Use when they ask to draft, write, or find the words for a post.
metadata:
  batiyao-asks: Draft a post about my trip; Help me word a post; Write a post saying thank you
  batiyao-takes: a few seconds; if queued, Dude answers later
---

1. Call draft_batiyao_post with `idea` in the person's own words. Set `tone` only if they asked for a particular tone, such as funny or heartfelt.

2. Show the person the post_text exactly as returned, ready to paste. The draft is at most 500 characters with no hashtags, as Batiyao requires. If the result status is queued instead, tell them Dude will draft it later and give them the task_id.

Don't post it for them. If the call fails, tell the person why in one sentence.

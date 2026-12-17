---
name: leave-dude-a-task
description: Leave a task or note for Dude to pick up later, with a task_id to check on it. Use when they ask to remind Dude, note something down, or queue a job for later.
metadata:
  batiyao-asks: Remind Dude to check the fares; Leave Dude a note; Ask Dude to look into this later
  batiyao-takes: a few seconds
---

1. Call leave_task_for_dude with `task` in the person's own words, complete enough that Dude can act on it without asking what they meant.

2. It returns at once with a task_id. Confirm to the person that it's queued for Dude, and give them the task_id so they can check on it later.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

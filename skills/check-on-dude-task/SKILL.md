---
name: check-on-dude-task
description: Find out whether Dude has answered a queued question or task, and get the answer. Use when they ask if Dude replied or to check on a task.
metadata:
  batiyao-asks: Has Dude answered yet?; Check my task with Dude; What did Dude say?
  batiyao-takes: a few seconds
---

1. Call check_dude_task with `task_id`, taken from the earlier queued result. If the person hasn't given a task_id and none is in the conversation, ask them for it.

2. If the result status is done, give the person the answer. If the status is queued, tell them Dude hasn't answered yet and they can ask again later.

If the call fails because the task_id is unknown, tell the person to check the task_id from when the task was queued.

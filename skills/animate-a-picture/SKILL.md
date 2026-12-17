---
name: animate-a-picture
description: Turn a picture they send into a short video that moves. Use when they ask to animate a picture, bring it to life or make it move.
metadata:
  batiyao-asks: Animate this photo; Bring this picture to life; Make her wave
  batiyao-takes: a few minutes
---

1. Call image_to_video with the person's picture and a `prompt`: what should move, in their words. If they mean a picture Dude made earlier, send its `image_id` from that result instead of the file. Set `seconds` only if they gave a length.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The video_id and url are in the result; show the person the video from the url.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

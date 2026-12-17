---
name: change-my-picture
description: Change a picture they send into a new picture, the way they describe. Use when they ask to change, edit or restyle a photo or picture.
metadata:
  batiyao-asks: Make this photo look like a painting; Change my picture to night time; Put a hat on the cat in this photo
  batiyao-takes: about a minute
---

1. Call image_to_image with the person's picture and a `prompt`: what to change, in their words. If they mean a picture Dude made earlier, send its `image_id` from that result instead of the file.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The image_id and url are in the result; show the person the new picture from the url.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

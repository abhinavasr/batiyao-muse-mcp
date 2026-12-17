---
name: make-a-picture
description: Make a new picture from words, to keep or share. Use when they ask to make, draw or generate a picture or image of something.
metadata:
  batiyao-asks: Make a picture of a lighthouse at sunset; Draw me a cat in a hat; Generate an image of mountains
  batiyao-takes: about a minute
---

1. Call generate_image with a `prompt`: what the picture should show, in the person's words. Set `orientation` only if they asked for a shape, such as square, portrait or landscape.

2. It returns at once with a task_id. Call check_dude_task with that task_id until status is succeeded. The image_id and url are in the result; show the person the picture from the url.

If it fails, tell the person why in one sentence. Don't start again unless they ask.

---
name: clip-cutter
description: Cut a picked moment into a finished 1080x1920 vertical clip with word-by-word captions, and a hook box. Use after moment-finder, or when the user says "cut it", "make the clip", "make it vertical".
---

# Clip cutter

Run:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/cut.py" jobs/<id> --pick <n> --layout fill|blur|facecam --hook "TEXT"`

- `fill`: crop the game video to fill the frame. Default for gameplay.
- `blur`: full video centered over a blurred copy. Use when cropping would cut off the action.
- `facecam`: gameplay with the streamer's camera shown. Use for reactions.

For tips and "what happens if" Shorts (several moments, our own text, red arrows, no streamer face), write a spec and run `python "${CLAUDE_PLUGIN_ROOT}/scripts/montage.py" spec.json out.mp4` (format in the script's docstring). Every caption must describe what the footage shows; take the facts from the game's own UI or from footage of the same action in several sources. It renders muted: the human adds a licensed trending sound in the app. Layouts per segment: `fill` (full-screen 9:16, the default choice with clean no-commentary walkthroughs, which is what the winning tips pages do), `window` (4:5 window over a blurred copy, when the source has a streamer cam or overlays to keep out), `stack` (GTA 5 on top, GTA 6 below, for comparisons). Find GTA 6 moments in walkthroughs by contact sheets (a frame every 15 s), read the game's own help boxes, and cross-check facts with written guides.

Before running:

1. Get 3 hook options from the `hook-writer` skill and use the best one.

After running:

1. Output is an mp4 in `media/edits`. Check it is 1080x1920, the hook shows in the first 2 seconds, captions are readable. No credit text is burned into the video; the poster credits the creator in the post.
2. Run `rule-check` on it. Fix and re-cut until it passes.
3. Length: 35 to 45 seconds by default (`--start`/`--end` to adjust), which is what campaigns reward and often require. A campaign's own `min_seconds`/`max_seconds` in `campaigns.md` wins. Go shorter (15 to 30 s) only for a single quick gag on the human's own page. Open on action or speech, never dead air, and end on the payoff.
4. Show the human the file, and the caption text, and ask for "yes". Do not upload anything.
5. Tell the human to post the same clip on every platform the campaign accepts (or every platform the page uses), each with that platform's caption, and to submit every post link to the campaign.

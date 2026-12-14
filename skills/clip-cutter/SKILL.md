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

For tips and "what happens if" Shorts (several moments, our own text, red arrows, no streamer face), write a spec and run `python "${CLAUDE_PLUGIN_ROOT}/scripts/montage.py" spec.json out.mp4` (format in the script's docstring). Every caption must describe what the footage shows; take the facts from the game's own UI or from footage of the same action in several sources. Sound: silent unless the spec adds a stock voiceover (`voice`), a music bed (`music`, free library only, e.g. NCS) or the clips' own sound (`source_audio`). Layouts per segment: `fill` (full-screen 9:16, the default choice with clean no-commentary walkthroughs, which is what the winning tips pages do), `window` (4:5 window over a blurred copy, when the source has a streamer cam or overlays to keep out), `stack` (GTA 5 on top, GTA 6 below, for comparisons). Stat comparisons (sales, copies, cost, awards): layout `duel` (full-screen official cinematics, game A then game B, each number pops in huge with its own clip, mirrored around the centre; see the docstring). Keep Shorts at 60 s or less (a Content ID claim blocks longer Shorts on YouTube). For a natural voice use edge-tts (`edge-tts --voice es-MX-JorgeNeural --rate=+10%`), one line per game placed when that game's clip starts. Find GTA 6 moments in walkthroughs by contact sheets (a frame every 15 s), read the game's own help boxes, and cross-check facts with written guides.

Rankings and compilations ("top 5 fails de streamers", "top 5 bugs"): `fit` layout, one whole moment per clip (set-up, the fail, the reaction; never start after it happened), a big `#5` number on top (`head_big`), and under the clip either the streamer's exact words or the game logo. Write the words from `python "${CLAUDE_PLUGIN_ROOT}/scripts/final_words.py" <render>` (times from the final audio; checking names by ear), wipe burned-in stream captions with `erase`, level with `norm` + `level`. For bugs prefer the original post (X, the player's own Short) over compilations, and say when the original could not be found. Comparisons and evolutions end on a "¿CUÁL PREFIERES?" outro card with the games' logos. All keys are in the montage.py docstring.

Before running:

1. Get 3 hook options from the `hook-writer` skill and use the best one.

After running:

1. Output is an mp4 in `media/edits/<sin-streamers|con-streamers|archivo>/AAAA.MM.DD.HHMM-palabras_clave.mp4` (render date and time, then keywords; `con-streamers` when a streamer's face or voice is in it, `archivo` for replaced or old versions). Check it is 1080x1920, the hook shows in the first 2 seconds, captions are readable. No credit text is burned into the video; the poster credits the creator in the post.
2. Run `rule-check` on it (with `--rights`). Fix and re-cut until it passes. Then log it with `ledger.py piece` (see `learning-loop`), including the rights basis and the human minutes if they were timed.
3. Length: 35 to 45 seconds by default (`--start`/`--end` to adjust), which is what campaigns reward and often require. A campaign's own `min_seconds`/`max_seconds` in `campaigns.md` wins. Go shorter (15 to 30 s) only for a single quick gag on the human's own page. Open on action or speech, never dead air, and end on the payoff. Rankings with whole moments can run 60-90 s on the page's own account (Shorts, Reels and TikTok take up to 3 min); past 60 s use only free music, since a claimed YouTube Short over a minute is blocked.
4. Show the human the file, and the caption text, and ask for "yes". Do not upload anything without that yes.
   Captions per platform: study this week's competitors first (titles with the key words in CAPS + 1-2 emoji, about 4-5 hashtags: `#gta6 #gtavi` plus the topic, `#shorts` on YouTube, `#fyp` on TikTok), credits at the end as plain names (no @, so nobody gets tagged by mistake), no music credit line for free-library tracks.
   If the human asks you to upload: hidden first (YouTube "Oculto"/unlisted, TikTok "Solo tú", X saved as a draft), through Claude in Chrome with their own sign-ins. The extension only attaches files under 10 MB: make a copy with `python "${CLAUDE_PLUGIN_ROOT}/scripts/upload_copy.py" <clip>` (writes `media/edits/subida/`). Publish only on a second, explicit yes.
5. Tell the human to post the same clip on every platform the campaign accepts (or every platform the page uses), each with that platform's caption, and to submit every post link to the campaign.

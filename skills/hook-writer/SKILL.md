---
name: hook-writer
description: Write on-screen hooks for GTA 6 clips. Use whenever a clip needs a hook, a title or a caption opener, or when the user asks for hook options.
---

# Hook writer

Write 3 options per clip. Sentence case. Short: 3 to 9 words fit the hook box.

## Study the winners first

Before writing, look at 3 to 5 of the best-performing clips of the same creator or campaign: the campaign's top-clipper list (the human can paste it or a screenshot once joined), or `python "${CLAUDE_PLUGIN_ROOT}/scripts/competitors.py" "<creator> gta 6" --creator "<creator>" --out research/<date>_<creator>` (finds the clip channels, ranks their Shorts and saves the first 3 seconds of the top ones as frame strips; look at them). Note for each: what the first 3 seconds show and say, the hook text, the length. Reuse the patterns, never the exact words. Save new patterns to `learning.md`.

## Voice: talk like the audience, not like a headline

Streamer-clip viewers are mostly Gen Z. A literal headline ("Kai Cenat throws an NPC into the ocean in GTA 6") reads like a news ticker; write it the way chat would say it.

- Lean on the streamer's own words: a real line from the clip in quotes beats any description ("Kai said 'we'll put you in the ocean' and MEANT IT 😭"). Only quote what they actually said; check the transcript.
- Current slang, used lightly and only where it fits: "he's HIM", "crashed out", "fumbled", "cooked", "ate", "no shot", "W / L", "bro", "chat". 😭 and 💀 are the go-to emojis for funny clips.
- Lowercase or sentence case reads more native than Title Case. Keep CAPS for 1 or 2 words that carry the joke.
- Slang ages fast: check what the top clips of this creator say this week (see "Study the winners first") and drop words nobody uses anymore. Never force slang into a news, tip or tutorial post.

## The first 3 seconds

The hook text is on screen from the first frame, and the clip opens on action or a line worth hearing, not on a menu, a loading screen or silence. If the strongest moment comes late, start the clip closer to it.

## What works

- Number promise: "3 things you missed in this trailer"
- Shock fact: "This car is hidden in plain sight"
- Situation: "When the cops chase the wrong player"
- Negation: "You can't do this in GTA 5"
- Question: "Would you survive this chase?"
- Naming the streamer or creator when they are known: "Even [name] didn't see this coming"

## Reaction titles (twitch-reaction layout)

For a streamer's reaction clip the title sits on the seam between face and game for the whole clip. Formula: streamer name + reaction verb + what they reacted to, with CAPS on 2 or 3 key words.

- "Speed REALIZED why GTA 6 took ROCKSTAR 13 YEARS"
- "Kai LOST IT when the cops showed up in GTA 6"
- "Fighting Cops in GTA 6" (outlined style: short, 3 to 6 words)

Describe what happens on screen. Never put words in the streamer's mouth: no quotes they did not say, no made-up opinions. Emojis are optional, at most 2.

## What does not work

- Bare labels: "GTA 6 clip", "Funny moment"
- "Wait for it", "You won't believe this", "Watch till the end"
- Fake urgency or CAPS everywhere

## Rules

1. The clip must deliver the hook. If the hook says 3 things, show 3. No clickbait.
2. No spoilers for story moments in launch week. Label such clips SPOILER in the caption, not in the hook.
3. Never imply the page is Rockstar. Never write "official" for fan content.
4. Use "GTA 6". One emoji at most.
5. Do not reuse the same hook within a week. Check `log.md`.
6. Facts in the hook must be true and verified. Numbers must match the clip.

Return the 3 options and mark your pick.

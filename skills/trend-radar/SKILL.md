---
name: trend-radar
description: Rank recent GTA 6 videos by views per hour to see what is trending now. Use when the user asks what is hot, what to clip today, or wants fresh source videos.
---

# Trend radar

Run:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/trends.py" --query "gta 6" --hours 24 --limit 30`

Change `--query` for other angles ("gta 6 map", "gta 6 trailer", a streamer name). Change `--hours` for a wider window.

Then:

1. Show the top 10 as a short table: title, channel, views, views per hour, age, link.
2. Pick 3 that fit the page's niche angle. Prefer official sources and creators who allow sharing.
3. Clip tolerance check on the picks' creators: `python "${CLAUDE_PLUGIN_ROOT}/scripts/tolerance.py" "<creator>" "<creator>"`. Prefer `high` (many non-official channels already post their clips and stay up), accept `medium`, swap out `low` unless the creator runs a campaign or gave permission. Skim the listed channels for name collisions (a movie or another person with the same name). Say in one line that this is tolerance, not permission: the creator still owns the copyright.
4. Flag any that look like leaks or "play early": drop them and say so.
5. Offer the next step for the picks: `moment-finder <url> --top 8`.

If the script errors, show the last error line and fix the cause (missing yt-dlp, network). Do not invent a list.

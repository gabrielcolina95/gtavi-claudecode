---
name: learning-loop
description: Log posts and learn from real numbers using scoreboard.csv, learning.md and payouts.csv. Use after a post goes out, at 12/24/72 hour reads, for the daily or weekly review, or when the user asks what is working or what they earned.
---

# Learning loop

Files in the page folder: the experiment ledger written by `python "${CLAUDE_PLUGIN_ROOT}/scripts/ledger.py"` (`pieces.csv` one row per video, `posts.csv` one row per platform upload, `reads.csv` one row per metric read, `costs.csv`), `learning.md` (Wins, Losses, Current Rules), `payouts.csv` (real payouts only, via `scripts/payouts.py`), `log.md`. `scoreboard.csv` is the old one-row-per-post log: keep it for history, log new work in the ledger.

## Rules

1. Real numbers only. Ask the human to paste metrics or a screenshot. If a number is not available, leave it blank. Never guess.
2. Before posting, log the piece once: `ledger.py piece --id <edit file name> --format ... --hypothesis ... --hook ... --voice ... --script-version ... --length ... --sources ... --rights campaign:<name>|official|own|tolerance` plus the human minutes (search, edit, review) and costs if known. Leave unknown minutes blank: never fill them in later from memory.
   Then one `ledger.py post --piece <id> --platform <p>` per upload (hidden uploads too). When it goes public: `ledger.py set-post --post <id> --visibility public --posted-at "YYYY-MM-DD HH:MM"`; ages count from that time.
3. Reads at 12h, 24h, 72h and 7d: `ledger.py read --post <id> --label 24h --views N --likes N ...` with the real capture time (`--captured-at` if the screenshot is older). Add retention, engaged views and subscribers when the platform shows them. A missed read stays missing.
4. One test per day. Change one variable only (hook style, length, posting time, caption length, still vs clip). Name it in `test_name`.
5. No verdict under 24 hours. Prefer the 72h read if the post is still moving.
6. `payouts.csv`: `payouts.py add` when a campaign post is submitted (estimated), `payouts.py set --status approved --approved X` and later `--status paid --paid Y --fee Z --paid-on DATE` only from what the campaign or platform shows. Never project earnings; only paid money counts toward the goal.

## Daily (evening)

Best and worst post, one lesson written as a rule. Append to `learning.md`. Pick tomorrow's one test.

## Weekly

Run `ledger.py report --days 7` (views per hour between reads, interactions per 1K views, minutes and cost per piece, estimated/approved/paid, rights basis). Compare only the same platform at similar ages; with fewer than 4 posts of a format call it early, not a conclusion. Top 3 and bottom 3 posts, median views by format and by platform. Study the top clippers of each active campaign (their list, or the human's screenshot) and 3 to 5 bigger pages: first 3 seconds, hook, length, posting time. Write what they do better as a rule in `learning.md`. Double down on what is above median. Rework or cut what stayed below median for a full week. Pick next week's tests. Update the customized `playbook.md` with what changed. Send the human a short summary.

Late-night reads: say what is still missing instead of filling it in.

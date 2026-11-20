"""Clip tolerance check: are many non-official channels already posting this creator's clips?

Searches YouTube for "<creator> clips / funny moments / momentos", keeps videos whose title names the
creator, drops the creator's own channel, and counts the other channels and their views.
Many fan channels with big views that stay up = the creator tolerates clips. It is a signal, not permission.

usage: python tolerance.py "VEGETTA777" "Kai Cenat" [--official "Kai Cenat Live"] [--per-query 30]
"""
import argparse, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import run, ytdlp_base

QUERIES = ["{} clips", "{} funny moments", "{} momentos graciosos"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def search(q, n):
    url = "https://www.youtube.com/results?search_query=" + q.replace(" ", "+")
    r = run(ytdlp_base() + ["-J", "--flat-playlist", "--playlist-end", str(n), url], check=False, capture=True)
    try:
        return json.loads(r.stdout).get("entries") or []
    except (json.JSONDecodeError, AttributeError):
        return []


def check(name, official, n):
    token = norm(name)
    short = re.sub(r"\d+$", "", token)
    keys = {token} | ({short} if len(short) >= 4 else set())
    own = keys | {norm(o) for o in official}
    vids, alike, failed = {}, set(), 0
    for q in QUERIES:
        entries = search(q.format(name), n)
        failed += not entries
        for e in entries:
            ch, title = e.get("channel") or e.get("uploader"), e.get("title") or ""
            if not ch or "watch?v=" not in (e.get("url") or "") or norm(ch) in own:
                continue
            if any(k in norm(title) for k in keys):
                if any(k in norm(ch) for k in keys):  # "Kai Cenat Live", "KestoLIVE": likely the creator's own extra channel
                    alike.add(ch)
                    continue
                vids[e["id"]] = (ch, e.get("view_count") or 0, title, e["url"])
    chans = {}
    for ch, views, title, url in vids.values():
        c = chans.setdefault(ch, {"videos": 0, "views": 0, "top": (0, "", "")})
        c["videos"] += 1
        c["views"] += views
        c["top"] = max(c["top"], (views, title, url))
    total = sum(c["views"] for c in chans.values())
    verdict = "high" if len(chans) >= 5 and total >= 1_000_000 else "medium" if len(chans) >= 2 else "low"
    return {"name": name, "channels": chans, "total": total, "verdict": verdict, "failed": failed, "alike": sorted(alike)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--official", action="append", default=[], help="extra channel name owned by the creator")
    ap.add_argument("--per-query", type=int, default=30)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    print("# Clip tolerance\n")
    print("| creator | verdict | fan channels | fan clip views |")
    print("|---|---|---|---|")
    results = [check(n, a.official, a.per_query) for n in a.names]
    for r in results:
        print(f"| {r['name']} | {r['verdict']} | {len(r['channels'])} | {r['total']:,} |")
    for r in results:
        print(f"\n## {r['name']}: {r['verdict']}")
        if r["failed"] == len(QUERIES):
            print("search returned nothing (network or yt-dlp problem), verdict not reliable")
        top = sorted(r["channels"].items(), key=lambda kv: -kv[1]["views"])[:8]
        for ch, c in top:
            v, title, url = c["top"]
            print(f"- {ch}: {c['videos']} clip(s), {c['views']:,} views. Top: [{title[:70]}]({url})")
        if r["alike"]:
            print(f"- not counted, name contains the creator's (likely their own channel): {', '.join(r['alike'])}")
    print("\nA signal, not permission. Campaigns and written permission beat tolerance.")


if __name__ == "__main__":
    main()

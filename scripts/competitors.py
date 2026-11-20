"""Competitor study: who is posting Shorts of a creator right now, and what do their best ones look like?

Finds clip channels through YouTube search (this week's uploads), reads each channel's Shorts tab, keeps
Shorts whose title names the creator, then pulls full stats and a first-3-seconds frame strip for the top ones.
Writes <out>/report.md, <out>/data.json and <out>/frames/<id>.jpg (frames at 0.3 s, 1.5 s, 3.0 s).
Audio column: the sound the Shorts player credits ("Original Sound" or a library song), the song YouTube recognised, and description lines about music.
Requests are spaced (--sleep-requests) so YouTube does not answer 429.

usage: python competitors.py "kai cenat gta 6" --creator "Kai Cenat" --out research/2026-11-19_kai-gta6 [--top 12]
"""
import argparse, json, re, statistics, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import run, save_json, tool, ytdlp_base

WEEK = "&sp=EgIIAw%253D%253D"  # YouTube search filter: uploaded this week
SLOW = ["--sleep-requests", "1.5"]  # space requests out: parallel or rapid calls get HTTP 429
MUSIC = re.compile(r"(?i)music|song|sound|audio|canci[oó]n|m[uú]sica|♪|🎵|🎶")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def flat(url, n):
    r = run(ytdlp_base() + SLOW + ["-J", "--flat-playlist", "--playlist-end", str(n), url], check=False, capture=True)
    try:
        return json.loads(r.stdout).get("entries") or []
    except (json.JSONDecodeError, AttributeError):
        return []


def full(url):
    r = run(ytdlp_base() + SLOW + ["-J", "--skip-download", url], check=False, capture=True)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}


def sound(vid):
    """The sound the Shorts player credits ("Original Sound" or a library song), read from the Short's page."""
    import time, urllib.request
    time.sleep(1.5)
    req = urllib.request.Request(f"https://www.youtube.com/shorts/{vid}",
                                 headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US"})
    try:
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    except OSError:
        return None
    m = re.search(r'"soundAttributionTitle":\{"content":"((?:[^"\\]|\\.)*)"', html)
    return json.loads(f'"{m.group(1)}"') if m else None


def audio(d, vid=None):
    """What the Short sounds like: the player's sound credit, YouTube's recognised song, description lines about music."""
    song = " - ".join(x for x in (d.get("artist"), d.get("track")) if x)
    lines = [l.strip() for l in (d.get("description") or "").splitlines() if MUSIC.search(l)]
    credit = sound(vid) if vid else None
    return "; ".join(([f"sound: {credit}"] if credit else []) + ([song] if song else []) + lines[:2])[:140] or None


def first_seconds(vid, frames):
    clip = frames / f"{vid}.mp4"
    run(ytdlp_base() + ["-f", "bv*[height<=720][vcodec^=avc1]/bv*[height<=720]/bv*/b", "--download-sections", "*0-3.5", "--force-overwrites",
                        "-o", str(clip), f"https://www.youtube.com/shorts/{vid}"], check=False, capture=True)
    if not clip.exists():
        return None
    out = frames / f"{vid}.jpg"
    run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(clip), "-vf",
         "select='eq(n\\,9)+eq(n\\,45)+eq(n\\,90)',scale=240:-2,tile=3x1", "-frames:v", "1", "-vsync", "0", str(out)],
        check=False)
    clip.unlink(missing_ok=True)
    return out.name if out.exists() else None


def mid_frame(vid, at, frames):
    """One frame from the middle of the Short: shows the caption style once the hook is gone."""
    clip = frames / f"{vid}_mid.mp4"
    run(ytdlp_base() + ["-f", "bv*[height<=720][vcodec^=avc1]/bv*[height<=720]/bv*/b", "--download-sections", f"*{at:.1f}-{at + 1:.1f}",
                        "--force-overwrites", "-o", str(clip), f"https://www.youtube.com/shorts/{vid}"], check=False, capture=True)
    out = frames / f"{vid}_mid.jpg"
    if clip.exists():
        run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(clip), "-frames:v", "1", "-vf", "scale=240:-2", str(out)], check=False)
        clip.unlink(missing_ok=True)
    return out.name if out.exists() else None


def thumbnail(url, vid, frames):
    if not url:
        return None
    try:
        import requests
        r = requests.get(url, timeout=15); r.raise_for_status()
        raw = frames / f"{vid}_thumb_raw"; raw.write_bytes(r.content)
        out = frames / f"{vid}_thumb.jpg"
        run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(raw), "-vf", "scale=240:-2", str(out)], check=False)
        raw.unlink(missing_ok=True)
        return out.name if out.exists() else None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--creator", default="", help="name the Shorts titles must contain (leave out with --channel to take all its Shorts)")
    ap.add_argument("--official", action="append", default=[], help="the creator's own channel names to skip")
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--per-channel", type=int, default=30)
    ap.add_argument("--max-age-h", type=float, default=168, help="skip Shorts older than this (default: one week)")
    ap.add_argument("--channel", action="append", default=[], help="study this channel URL (e.g. https://www.youtube.com/@MatiClipss) instead of searching")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(a.out); frames = out / "frames"; frames.mkdir(parents=True, exist_ok=True)
    keys = {norm(a.creator)} | {norm(w) for w in a.creator.split() if len(w) >= 4}
    own = ({norm(a.creator)} if a.creator else set()) | {norm(o) for o in a.official}

    # 1. channels posting about the creator this week
    chans = {u.rstrip("/").split("/")[-1]: u.rstrip("/") for u in a.channel}
    for q in (() if a.channel else (a.query, a.query + " shorts", a.query + " clips")):
        for e in flat("https://www.youtube.com/results?search_query=" + q.replace(" ", "+") + WEEK, 40):
            ch, url = e.get("channel") or e.get("uploader"), e.get("channel_url") or e.get("url") or ""
            if not ch or norm(ch) in own or (a.creator and norm(ch).startswith(norm(a.creator))):
                continue
            if "/channel/" in url or "/@" in url:
                chans.setdefault(ch, url.split("?")[0])
    print(f"{len(chans)} candidate channels")

    # 2. each channel's Shorts that name the creator
    rows, shorts = [], []
    for ch, url in chans.items():
        es = [e for e in flat(url.rstrip("/") + "/shorts", a.per_channel) if any(k in norm(e.get("title")) for k in keys)]
        if not es:
            continue
        views = [e.get("view_count") or 0 for e in es]
        rows.append({"channel": ch, "url": url, "matching_shorts": len(es), "median_views": int(statistics.median(views)),
                     "max_views": max(views), "total_views": sum(views)})
        shorts += [{"id": e["id"], "channel": ch, "title": e.get("title"), "views": e.get("view_count") or 0} for e in es]
    rows.sort(key=lambda r: -r["total_views"])
    shorts.sort(key=lambda s: -s["views"])
    print(f"{len(rows)} channels with matching Shorts, {len(shorts)} Shorts")

    # 3. details + first 3 seconds of the top Shorts
    now = datetime.now(timezone.utc)
    top, old = [], 0
    for s in shorts:
        if len(top) >= a.top:
            break
        d = full(f"https://www.youtube.com/shorts/{s['id']}")
        ts = d.get("timestamp")
        age_h = round((now.timestamp() - ts) / 3600, 1) if ts else None
        if age_h is not None and age_h > a.max_age_h:
            old += 1
            continue
        s.update({"duration": d.get("duration"), "likes": d.get("like_count"), "comments": d.get("comment_count"),
                  "uploaded": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ts else d.get("upload_date"),
                  "age_h": age_h, "views_per_h": round(s["views"] / age_h) if age_h else None,
                  "followers": d.get("channel_follower_count"), "hashtags": sorted(set(re.findall(r"#\w+", (d.get("description") or "") + " " + (d.get("title") or "")))),
                  "description": (d.get("description") or "")[:300], "audio": audio(d, s["id"]), "frames": first_seconds(s["id"], frames),
                  "mid": mid_frame(s["id"], (d.get("duration") or 20) / 2, frames),
                  "thumb": thumbnail(d.get("thumbnail"), s["id"], frames)})
        for r in rows:
            if r["channel"] == s["channel"] and s["followers"]:
                r["followers"] = s["followers"]
        top.append(s)
        print(f"  {s['views']:>10,}  {s['channel'][:24]:24} {s['title'][:60]}")

    print(f"skipped {old} Shorts older than {a.max_age_h:g} h")
    save_json(out / "data.json", {"query": a.query, "creator": a.creator, "run_at": now.isoformat(), "max_age_h": a.max_age_h,
                                  "skipped_old": old, "channels": rows, "top_shorts": top})
    L = [f"# Competitors: {a.creator or a.query} ({a.query})", "", f"Run {now:%Y-%m-%d %H:%M} UTC. YouTube only; TikTok and Instagram not covered. "
         f"Top Shorts limited to the last {a.max_age_h:g} h ({old} older ones skipped); the channel table counts all their matching Shorts.", "",
         "## Channels", "", "| channel | followers | matching Shorts | median views | max views | total views |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| [{r['channel']}]({r['url']}) | {r.get('followers') or '?':,} | {r['matching_shorts']} | {r['median_views']:,} | {r['max_views']:,} | {r['total_views']:,} |"
                 if isinstance(r.get("followers"), int) else
                 f"| [{r['channel']}]({r['url']}) | ? | {r['matching_shorts']} | {r['median_views']:,} | {r['max_views']:,} | {r['total_views']:,} |")
    img = lambda f: f"![](frames/{f})" if f else "-"
    L += ["", "## Top Shorts", "", "| views | views/h | length | age h | channel | title | hashtags | audio | thumbnail | first 3 s | middle |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in top:
        L.append(f"| {s['views']:,} | {s['views_per_h'] or '?'} | {s['duration'] or '?'} s | {s['age_h'] or '?'} | {s['channel']} | "
                 f"[{s['title']}](https://www.youtube.com/shorts/{s['id']}) | {' '.join(s['hashtags'][:6])} | {(s.get('audio') or '-').replace('|', '/')} | "
                 f"{img(s.get('thumb'))} | {img(s['frames'])} | {img(s.get('mid'))} |")
    report = out / "report.md"
    old = report.read_text(encoding="utf-8") if report.exists() else ""
    kept = old[old.index("## Findings"):] if "## Findings" in old else None
    L += [""] + ([kept] if kept else [
        "## Findings", "",
        "Look at every thumbnail, first-3-s strip and middle frame, then write:", "",
        "- Titles: the post title vs the text burned into the video; wording, slang, caps, emoji.",
        "- On-video text style: box or outline, font weight, colors, highlight color, position (top, seam, middle), lines, emoji or not.",
        "- Captions: word-by-word or phrases, color of the active word, position, size, how swears are handled.",
        "- Thumbnail: the frame or custom cover, text on it.",
        "- Hook in the first 3 s, layout, length, credit/watermark, posting pattern.", ""])
    report.write_text("\n".join(L), encoding="utf-8")
    print(f"-> {out / 'report.md'}")


if __name__ == "__main__":
    main()

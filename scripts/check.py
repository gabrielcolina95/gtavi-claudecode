"""Pre-post check of a finished clip.

usage: python check.py <clip.mp4> [--campaign campaigns.md] [--name "Kai Cenat"] [--caption "text"] [--rights tolerance]
--rights is required (FAIL without it) unless --name is given, which means campaign:<name>.
Reads clip_<n>.json (written by cut.py) next to the clip if present. Exit code 1 on any FAIL.
Without a campaign the length rule is 7-180 s (Shorts/Reels/TikTok limit), with a note past 60 s.
campaigns.md lines understood: min_seconds: 15 / max_seconds: 60 / required_hashtags: #a #b / required_mention: @x
--name reads those lines only from that campaign's section (a heading containing the name, up to the next
heading of the same or higher level), so one campaign's rules never leak into another's.
"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ffprobe, load_json

BANNED = ["leak", "leaked build", "play early", "early access download", "free download", "crack", "piracy",
          "mod menu", "money glitch", "afk bot"]


def campaign_section(txt, name):
    lines = txt.splitlines()
    for i, ln in enumerate(lines):
        h = re.match(r"(#+)\s", ln)
        if h and name.lower() in ln.lower():
            end = next((j for j in range(i + 1, len(lines))
                        if (m := re.match(r"(#+)\s", lines[j])) and len(m.group(1)) <= len(h.group(1))), len(lines))
            return "\n".join(lines[i:end])
    sys.exit(f"no heading containing '{name}' in the campaigns file: add a '## {name}' section with its rule lines")


def parse_campaign(path, name=None):
    rules = {"min": 7.0, "max": 180.0, "tags": [], "mention": None}   # Shorts, Reels and TikTok all take up to 3 min
    if not path or not Path(path).exists():
        return rules, False
    txt = Path(path).read_text(encoding="utf-8", errors="replace")
    if name:
        txt = campaign_section(txt, name)
    m = re.search(r"min_seconds:\s*(\d+(?:\.\d+)?)", txt, re.I)
    if m: rules["min"] = float(m.group(1))
    m = re.search(r"max_seconds:\s*(\d+(?:\.\d+)?)", txt, re.I)
    if m: rules["max"] = float(m.group(1))
    m = re.search(r"required_hashtags:\s*(.+)", txt, re.I)
    if m: rules["tags"] = re.findall(r"#\w+", m.group(1))
    m = re.search(r"required_mention:\s*(@\w+)", txt, re.I)
    if m: rules["mention"] = m.group(1)
    return rules, True


def fps_of(s):
    try:
        a, b = s.split("/"); return float(a) / float(b)
    except Exception:
        return 0.0


def banned_in(text):
    low = text.lower()
    return [b for b in BANNED if b in low]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("--campaign"); ap.add_argument("--name"); ap.add_argument("--caption", default="")
    ap.add_argument("--rights", help="what allows using the footage: campaign:<name> | official | own | tolerance")
    a = ap.parse_args()
    clip = Path(a.clip)
    res = []  # (name, ok, detail)

    def add(name, ok, detail=""):
        res.append((name, ok, detail))

    if not clip.exists():
        sys.exit(f"FAIL file not found: {clip}")
    side = clip.with_suffix(".json")
    meta = load_json(side) if side.exists() else {}
    rules, have_campaign = parse_campaign(a.campaign, a.name)
    p = ffprobe(clip)
    streams = p.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    au = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = float(p.get("format", {}).get("duration", 0) or 0)

    add("resolution 1080x1920", bool(v) and (v.get("width"), v.get("height")) == (1080, 1920),
        f"{v.get('width')}x{v.get('height')}" if v else "no video")
    f = fps_of(v.get("r_frame_rate", "0/1")) if v else 0
    add("fps about 30", 29 <= f <= 31, f"{f:.2f}")
    add("has audio", au is not None)
    if v and au:   # a dropped-frame render shows up as a picture shorter than its sound (cuts and text drift early)
        vd, ad = float(v.get("duration", 0) or 0), float(au.get("duration", 0) or 0)
        add("picture and sound same length", abs(vd - ad) < 0.25, f"video {vd:.2f}s, audio {ad:.2f}s")
    add(f"duration {rules['min']:g}-{rules['max']:g}s" + ("" if have_campaign else " (default)"),
        rules["min"] <= dur <= rules["max"], f"{dur:.1f}s")
    hook = meta.get("hook", "")
    hits = banned_in(hook + " " + a.caption)
    add("no banned terms in caption/hook", not hits, ", ".join(hits))
    if rules["tags"]:
        miss = [t for t in rules["tags"] if t.lower() not in a.caption.lower()]
        add("required hashtags", not miss, ("missing " + " ".join(miss)) if miss else " ".join(rules["tags"]))
    if rules["mention"]:
        ok = rules["mention"].lower() in a.caption.lower()
        add("required mention", ok, rules["mention"])
    rights = a.rights or (f"campaign:{a.name}" if a.name else None)   # a campaign clip is covered by that campaign's rules
    kind = (rights or "").split(":")[0]
    add("rights basis given", kind in ("campaign", "official", "own", "tolerance"),
        rights or "missing: pass --rights campaign:<name>|official|own|tolerance")
    if kind == "tolerance":
        print("NOTE  rights = tolerance: credited but NOT authorised; the creator can claim or take it down")
    if not have_campaign:
        add("campaign rules file", True, "none given, defaults used (NOT a rules check)")
        if dur > 60:
            print("NOTE  over 60 s: a YouTube Short longer than 1 minute with a Content ID claim is blocked worldwide,"
                  " so use only free music (e.g. NCS) and footage nobody claims")

    for n, ok, d in res:
        print(f"{'PASS' if ok else 'FAIL'}  {n}" + (f"  [{d}]" if d else ""))
    bad = [r for r in res if not r[1]]
    print("RESULT: " + ("FAIL" if bad else "PASS"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

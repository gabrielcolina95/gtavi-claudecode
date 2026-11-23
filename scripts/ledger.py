"""Experiment ledger: pieces, their posts per platform, metric reads, costs. Only numbers the human gives; blanks stay blank.

Files in the page folder (--dir, default: current folder): pieces.csv, posts.csv, reads.csv, costs.csv.
A piece is one video (piece_id = the edit's file name without .mp4). Each platform upload is a post
(post_id = <piece_id>-<platform>[-<variant>]). Reads are taken at 12h/24h/72h/7d with the real capture time.

usage:
  python ledger.py init
  python ledger.py piece --id 2026.11.22.0454-top5_bugs --format ranking --hypothesis "..." --hook "..." --voice none
                         [--script-version v1] [--length 63] [--expected "..."] [--sources "..."] [--rights tolerance]
                         [--min-search 20] [--min-edit 0] [--min-review 15] [--cost 0]
  python ledger.py post --piece <piece_id> --platform youtube [--account mypage] [--url URL] [--visibility hidden]
                        [--posted-at "2026-11-22 18:30"] [--variant a] [--caption-version v1]
  python ledger.py set-post --post <post_id> [--visibility public] [--posted-at ...] [--url ...]
  python ledger.py read --post <post_id> --label 24h [--captured-at "..."] [--views N] [--likes N] [--comments N]
                        [--shares N] [--saves N] [--retention 0.62] [--engaged N] [--subs N] [--source manual|screenshot]
  python ledger.py cost --item "NCS licence" --amount 0 [--currency USD]
  python ledger.py report [--days 7]
Times are local "YYYY-MM-DD HH:MM". posted_at is when the post became PUBLIC: ages count from it, hidden posts have none.
rights: campaign:<name> (the campaign's rules allow the source) | official | own | tolerance (credited, not authorised).
"""
import argparse, csv, statistics, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

FILES = {
    "pieces": ["piece_id", "created", "format", "hypothesis", "hook", "voice", "script_version", "length_s", "expected",
               "sources", "rights", "min_search", "min_edit", "min_review", "cost"],
    "posts": ["post_id", "piece_id", "variant", "platform", "account", "url", "visibility", "posted_at", "caption_version"],
    "reads": ["post_id", "label", "captured_at", "age_h", "views", "likes", "comments", "shares", "saves", "retention",
              "engaged_views", "subs", "source"],
    "costs": ["date", "item", "amount", "currency"],
}
FMT = "%Y-%m-%d %H:%M"


def path(d, name):
    return Path(d) / f"{name}.csv"


def rows(d, name):
    p = path(d, name)
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(d, name, data):
    with open(path(d, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FILES[name], extrasaction="ignore")
        w.writeheader()
        w.writerows(data)


def append(d, name, row):
    data = rows(d, name)
    data.append({k: ("" if row.get(k) is None else row[k]) for k in FILES[name]})
    write(d, name, data)


def now():
    return datetime.now().strftime(FMT)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def report(d, days):
    pieces = {p["piece_id"]: p for p in rows(d, "pieces")}
    posts = rows(d, "posts")
    reads = defaultdict(list)
    for r in rows(d, "reads"):
        reads[r["post_id"]].append(r)
    since = datetime.now() - timedelta(days=days)
    out = [f"# Weekly report ({datetime.now():%Y-%m-%d}, last {days} days)", ""]
    by_fmt = defaultdict(list)
    lines = ["| post | format | platform | public since | last read | views | views/h between reads | interactions per 1K |",
             "|---|---|---|---|---|---|---|---|"]
    for p in posts:
        pc = pieces.get(p["piece_id"], {})
        rs = sorted(reads.get(p["post_id"], []), key=lambda r: r["captured_at"])
        if not p["posted_at"]:
            lines.append(f"| {p['post_id']} | {pc.get('format', '')} | {p['platform']} | not public ({p['visibility']}) | - | - | - | - |")
            continue
        if datetime.strptime(p["posted_at"], FMT) < since and not any(datetime.strptime(r["captured_at"], FMT) >= since for r in rs):
            continue
        rate, per1k, last = "", "", rs[-1] if rs else None
        withv = [r for r in rs if num(r["views"]) is not None and num(r["age_h"]) is not None]
        if len(withv) >= 2:   # incremental views per hour between the last two reads
            a, b = withv[-2], withv[-1]
            dt = num(b["age_h"]) - num(a["age_h"])
            if dt > 0:
                rate = f"{(num(b['views']) - num(a['views'])) / dt:,.0f} ({a['label']}->{b['label']})"
        if last and num(last["views"]):
            inter = [num(last[k]) for k in ("likes", "comments", "shares", "saves") if num(last[k]) is not None]
            if inter:
                per1k = f"{sum(inter) / num(last['views']) * 1000:.1f}"
        if withv:
            by_fmt[(pc.get("format", "?"), p["platform"])].append(num(withv[-1]["views"]))
        lines.append(f"| {p['post_id']} | {pc.get('format', '')} | {p['platform']} | {p['posted_at']} | "
                     f"{last['label'] + ' ' + last['captured_at'] if last else 'none yet'} | {last['views'] if last else ''} | {rate} | {per1k} |")
    out += ["## Posts", ""] + lines + ["", "## By format and platform (latest views; same platform only)", "",
                                       "| format | platform | posts with reads | median views | note |", "|---|---|---|---|---|"]
    for (f, pl), vs in sorted(by_fmt.items()):
        out.append(f"| {f} | {pl} | {len(vs)} | {statistics.median(vs):,.0f} | {'early: fewer than 4 posts' if len(vs) < 4 else ''} |")
    mins = [sum(num(pc[k]) for k in ("min_search", "min_edit", "min_review") if num(pc[k]) is not None)
            for pc in pieces.values() if any(num(pc[k]) is not None for k in ("min_search", "min_edit", "min_review"))]
    costs = sum(num(c["amount"]) or 0 for c in rows(d, "costs")) + sum(num(pc["cost"]) or 0 for pc in pieces.values())
    out += ["", "## Time and cost", "",
            f"- pieces: {len(pieces)}; with human minutes logged: {len(mins)}"
            + (f"; median {statistics.median(mins):.0f} min per piece" if mins else ""),
            f"- costs logged: {costs:.2f}"]
    pays = rows(d, "payouts")
    if pays:
        tot = defaultdict(float)
        for r in pays:
            for k in ("est_payout", "amount_approved", "amount_paid", "fee"):
                tot[k] += num(r.get(k)) or 0
        out.append(f"- payouts: estimated {tot['est_payout']:.2f}, approved {tot['amount_approved']:.2f}, "
                   f"paid {tot['amount_paid']:.2f} (received, after fees {tot['fee']:.2f}); paid minus costs {tot['amount_paid'] - costs:.2f}")
    rights = defaultdict(int)
    for pc in pieces.values():
        rights[(pc.get("rights") or "unknown").split(":")[0]] += 1
    out += [f"- rights basis: " + ", ".join(f"{k} {v}" for k, v in sorted(rights.items())), "",
            "## Next tests", "", "(one variable per test; write them here)"]
    return "\n".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("piece")
    for k in ("id", "format", "hypothesis", "hook", "voice", "script-version", "expected", "sources", "rights"):
        p.add_argument(f"--{k}", required=k in ("id", "format"))
    for k in ("length", "min-search", "min-edit", "min-review", "cost"):
        p.add_argument(f"--{k}", type=float)
    p = sub.add_parser("post")
    for k in ("piece", "platform", "account", "url", "visibility", "posted-at", "variant", "caption-version"):
        p.add_argument(f"--{k}", required=k in ("piece", "platform"))
    p = sub.add_parser("set-post")
    for k in ("post", "visibility", "posted-at", "url"):
        p.add_argument(f"--{k}", required=k == "post")
    p = sub.add_parser("read")
    for k in ("post", "label", "captured-at", "source"):
        p.add_argument(f"--{k}", required=k in ("post", "label"))
    for k in ("views", "likes", "comments", "shares", "saves", "engaged", "subs"):
        p.add_argument(f"--{k}", type=int)
    p.add_argument("--retention", type=float)
    p = sub.add_parser("cost")
    p.add_argument("--item", required=True); p.add_argument("--amount", type=float, required=True)
    p.add_argument("--currency", default="USD")
    p = sub.add_parser("report")
    p.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    d = a.dir

    if a.cmd == "init":
        for name in FILES:
            if not path(d, name).exists():
                write(d, name, [])
                print(f"created {path(d, name)}")
        return
    if a.cmd == "piece":
        if any(r["piece_id"] == a.id for r in rows(d, "pieces")):
            sys.exit(f"piece {a.id} already logged")
        append(d, "pieces", {"piece_id": a.id, "created": now(), "format": a.format, "hypothesis": a.hypothesis, "hook": a.hook,
                             "voice": a.voice, "script_version": a.script_version, "length_s": a.length, "expected": a.expected,
                             "sources": a.sources, "rights": a.rights, "min_search": a.min_search, "min_edit": a.min_edit,
                             "min_review": a.min_review, "cost": a.cost})
        print(f"piece {a.id}")
    elif a.cmd == "post":
        if not any(r["piece_id"] == a.piece for r in rows(d, "pieces")):
            sys.exit(f"unknown piece {a.piece}: log it with 'piece' first")
        pid = "-".join(x for x in (a.piece, a.platform, a.variant) if x)
        if any(r["post_id"] == pid for r in rows(d, "posts")):
            sys.exit(f"post {pid} already logged (use set-post)")
        append(d, "posts", {"post_id": pid, "piece_id": a.piece, "variant": a.variant, "platform": a.platform, "account": a.account,
                            "url": a.url, "visibility": a.visibility or ("public" if a.posted_at else "hidden"),
                            "posted_at": a.posted_at, "caption_version": a.caption_version})
        print(f"post {pid}")
    elif a.cmd == "set-post":
        data = rows(d, "posts")
        hit = [r for r in data if r["post_id"] == a.post]
        if not hit:
            sys.exit(f"unknown post {a.post}")
        for k, v in (("visibility", a.visibility), ("posted_at", a.posted_at), ("url", a.url)):
            if v is not None:
                hit[0][k] = v
        write(d, "posts", data)
        print(f"updated {a.post}")
    elif a.cmd == "read":
        post = next((r for r in rows(d, "posts") if r["post_id"] == a.post), None)
        if not post:
            sys.exit(f"unknown post {a.post}")
        if not post["posted_at"]:
            sys.exit(f"{a.post} is not public yet (set-post --posted-at when it goes public)")
        cap = a.captured_at or now()
        age = (datetime.strptime(cap, FMT) - datetime.strptime(post["posted_at"], FMT)).total_seconds() / 3600
        append(d, "reads", {"post_id": a.post, "label": a.label, "captured_at": cap, "age_h": f"{age:.1f}", "views": a.views,
                            "likes": a.likes, "comments": a.comments, "shares": a.shares, "saves": a.saves,
                            "retention": a.retention, "engaged_views": a.engaged, "subs": a.subs, "source": a.source or "manual"})
        print(f"read {a.post} {a.label} at {age:.1f} h")
    elif a.cmd == "cost":
        append(d, "costs", {"date": now()[:10], "item": a.item, "amount": a.amount, "currency": a.currency})
        print(f"cost {a.item} {a.amount} {a.currency}")
    elif a.cmd == "report":
        print(report(d, a.days))


if __name__ == "__main__":
    main()

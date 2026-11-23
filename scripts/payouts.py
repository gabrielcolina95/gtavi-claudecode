"""Payout log. Only numbers the human typed or the campaign/platform shows; rates are never invented.

Each row moves estimated -> approved -> paid. est_payout is views/1000 x the typed rate (an estimate);
amount_approved and amount_paid are what the campaign or platform actually shows (amount_paid = money received,
already after the fee); fee is what the platform kept, for the record.

usage: python payouts.py add --platform tiktok --post-url URL --views 12000 --rate-per-1k 0.5 --campaign NAME [--post-id ID]
       python payouts.py set --post-url URL [--status approved|paid|rejected] [--approved 9.80] [--paid 8.82] [--fee 0.98] [--paid-on 2026-12-20]
       python payouts.py report
File: payouts.csv in the current folder (override with --file). Old files are upgraded to the new columns on write.
"""
import argparse, csv, sys
from collections import defaultdict
from datetime import date
from pathlib import Path

FIELDS = ["date", "campaign", "platform", "post_url", "views", "rate_per_1k", "est_payout", "status",
          "post_id", "amount_approved", "amount_paid", "fee", "paid_on"]


def read(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: r.get(k, "") or "" for k in FIELDS} for r in rows)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="payouts.csv")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a_ = sub.add_parser("add")
    a_.add_argument("--platform", required=True); a_.add_argument("--post-url", required=True)
    a_.add_argument("--views", type=int, required=True); a_.add_argument("--rate-per-1k", type=float, required=True)
    a_.add_argument("--campaign", required=True); a_.add_argument("--status", default="estimated")
    a_.add_argument("--post-id", default="")
    s_ = sub.add_parser("set")
    s_.add_argument("--post-url", required=True); s_.add_argument("--status")
    s_.add_argument("--approved", type=float); s_.add_argument("--paid", type=float)
    s_.add_argument("--fee", type=float); s_.add_argument("--paid-on")
    sub.add_parser("report")
    a = ap.parse_args()
    rows = read(a.file)

    if a.cmd == "add":
        est = round(a.views / 1000 * a.rate_per_1k, 2)
        rows.append({"date": date.today().isoformat(), "campaign": a.campaign, "platform": a.platform, "post_url": a.post_url,
                     "views": a.views, "rate_per_1k": a.rate_per_1k, "est_payout": f"{est:.2f}", "status": a.status,
                     "post_id": a.post_id})
        write(a.file, rows)
        print(f"added: {a.campaign} / {a.platform} {a.views} views x {a.rate_per_1k}/1k = {est:.2f} ({a.status})")
        return
    if a.cmd == "set":
        hit = [r for r in rows if r["post_url"] == a.post_url]
        if not hit:
            sys.exit(f"no row with post_url {a.post_url}")
        r = hit[-1]
        for k, v in (("status", a.status), ("amount_approved", a.approved), ("amount_paid", a.paid), ("fee", a.fee), ("paid_on", a.paid_on)):
            if v is not None:
                r[k] = f"{v:.2f}" if isinstance(v, float) else v
        write(a.file, rows)
        print(f"updated: {a.post_url} -> {r.get('status')}")
        return

    if not rows:
        print("no payouts logged yet"); return
    tot = defaultdict(lambda: [0, 0, 0.0, 0.0, 0.0, 0.0])
    for r in rows:
        t = tot[r["campaign"]]
        t[0] += 1; t[1] += int(num(r["views"])); t[2] += num(r["est_payout"])
        t[3] += num(r.get("amount_approved")); t[4] += num(r.get("amount_paid")); t[5] += num(r.get("fee"))
    print(f"{'campaign':24} {'posts':>5} {'views':>9} {'estimated':>10} {'approved':>9} {'paid':>8} {'fees':>7}")
    for c, (n, v, e, ap_, p, f) in sorted(tot.items()):
        print(f"{c[:24]:24} {n:>5} {v:>9} {e:>10.2f} {ap_:>9.2f} {p:>8.2f} {f:>7.2f}")
    T = [sum(t[i] for t in tot.values()) for i in range(6)]
    print(f"{'TOTAL':24} {T[0]:>5} {int(T[1]):>9} {T[2]:>10.2f} {T[3]:>9.2f} {T[4]:>8.2f} {T[5]:>7.2f}")
    print("estimated = views/1000 x the rate you typed (not earnings). Only 'paid' minus fees is money received.")


if __name__ == "__main__":
    main()

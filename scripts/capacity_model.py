#!/usr/bin/env python3
"""Capacity model per pod, in engineer-weeks for a planning period.
Available = (headcount - 0.5 x new hires) x weeks x (1 - leave - on-call - interviewing).
Roadmap capacity = Available x (1 - debt reserve). Gap = Roadmap capacity - committed.
Usage: python3 capacity_model.py capacity.csv [--weeks 13] [--debt 20] [--json]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, num, load_config


def model(rows, weeks=13, debt=20):
    out = []
    for r in rows:
        hc, nh = num(r.get("headcount")), num(r.get("new_hires"))
        loss = (num(r.get("leave_pct")) + num(r.get("oncall_pct")) + num(r.get("interview_pct"))) / 100
        avail = max(hc - 0.5 * nh, 0) * weeks * max(1 - loss, 0)
        roadmap = avail * (1 - debt / 100)
        committed = num(r.get("committed_weeks"))
        gap = roadmap - committed
        pct = gap / roadmap if roadmap else 0
        status = "RED" if pct < -0.10 else "YELLOW" if gap < 0 else "SLACK" if pct > 0.25 else "GREEN"
        out.append({"pod": r["pod"], "available": round(avail, 1), "roadmap": round(roadmap, 1),
                    "committed": committed, "gap": round(gap, 1), "status": status})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--weeks", type=float, default=None)
    ap.add_argument("--config", help="path to your config.json (planning defaults)")
    ap.add_argument("--debt", type=float, default=None, help="percent reserved for tech debt/reliability")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    a.weeks = a.weeks if a.weeks is not None else cfg["planning"]["weeks"]
    a.debt = a.debt if a.debt is not None else cfg["planning"]["debt_reserve_pct"]
    res = model(load(a.csv, "capacity"), a.weeks, a.debt)
    if a.json:
        print(json.dumps(res, indent=2)); return
    print(f"{a.weeks:g} weeks, {a.debt:g}% reserved for debt/reliability\n")
    print(f"{cfg['terms']['team'].capitalize():<24}{'Available':>10}{'Roadmap':>9}{'Committed':>10}{'Gap':>8}  Status")
    for r in res:
        print(f"{r['pod']:<24}{r['available']:>10}{r['roadmap']:>9}{r['committed']:>10g}{r['gap']:>+8}  {r['status']}")
    tot = lambda k: sum(r[k] for r in res)
    print(f"{'TOTAL':<24}{tot('available'):>10.1f}{tot('roadmap'):>9.1f}{tot('committed'):>10g}{tot('gap'):>+8.1f}")


if __name__ == "__main__":
    main()

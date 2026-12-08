#!/usr/bin/env python3
"""DORA metrics per pod from a deployment log CSV (one row per production deployment).
Columns: pod, date (YYYY-MM-DD), lead_time_hours, failed (0/1), restore_hours (for failed rows).
Usage: python3 dora_from_csv.py deployments.csv [--json]"""
import argparse, json, os, statistics as st, sys
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, num, dora_tier


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pods = {}
    for r in load(a.csv, "dora"):
        pods.setdefault(r["pod"], []).append(r)
    res = []
    for pod, rs in sorted(pods.items()):
        ds = []
        for r in rs:
            try: ds.append(date.fromisoformat(r.get("date", "")[:10]))
            except ValueError: pass
        weeks = max(((max(ds) - min(ds)).days + 1) / 7, 1) if ds else 1
        fails = [r for r in rs if str(r.get("failed", "0")).strip().lower() in ("1", "true", "yes", "y")]
        lts = [num(r.get("lead_time_hours")) for r in rs if r.get("lead_time_hours", "") != ""]
        rest = [num(r.get("restore_hours")) for r in fails if r.get("restore_hours", "") != ""]
        d = {"pod": pod, "deploys": len(rs), "deploys_per_week": round(len(rs) / weeks, 2),
             "lead_time_days": round(st.median(lts) / 24, 2) if lts else 0,
             "cfr": round(100 * len(fails) / len(rs), 1),
             "mttr_hours": round(st.median(rest), 1) if rest else 0}
        d["tier"] = dora_tier(d["deploys_per_week"], d["lead_time_days"], d["cfr"], d["mttr_hours"])
        res.append(d)
    if a.json:
        print(json.dumps(res, indent=2)); return
    print(f"{'Pod':<24}{'Deploys':>8}{'/wk':>7}{'Lead(d)':>9}{'CFR %':>7}{'MTTR h':>8}  Tier")
    for d in res:
        print(f"{d['pod']:<24}{d['deploys']:>8}{d['deploys_per_week']:>7}{d['lead_time_days']:>9}{d['cfr']:>7}{d['mttr_hours']:>8}  {d['tier']}")
    print("\nPaste deploys_per_week, lead_time_days, cfr, mttr_hours into pods.csv / the dashboard.")


if __name__ == "__main__":
    main()

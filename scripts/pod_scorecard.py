#!/usr/bin/env python3
"""Pod scorecard: green/yellow/red per pod from a pods CSV.
Usage: python3 pod_scorecard.py pods.csv [--json | --md]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, evaluate_pod, load_config


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--md", action="store_true", help="Markdown table")
    ap.add_argument("--config", help="path to your config.json (terms, thresholds, weights)")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rows = load(a.csv, "pods")
    out = []
    for p in rows:
        e = evaluate_pod(p, cfg)
        out.append({"pod": p["pod"], "site": p.get("site", ""), "business_line": p.get("business_line", ""), **e})
    order = {"RED": 0, "YELLOW": 1, "GREEN": 2, "N/A": 3}
    out.sort(key=lambda r: (order[r["status"]], r["score"] if r["score"] is not None else 101))
    if a.json:
        print(json.dumps(out, indent=2)); return
    counts = {s: sum(r["status"] == s for r in out) for s in order}
    T = cfg["terms"]["teams"].capitalize()
    print(f"{T}: {len(out)}   RED {counts['RED']}  YELLOW {counts['YELLOW']}  GREEN {counts['GREEN']}")
    by_site = {}
    for r in out:
        if r["site"] and r["score"] is not None:
            by_site.setdefault(r["site"], []).append(r["score"])
    if by_site:
        print("Avg health score by site: " + ", ".join(f"{k} {sum(v)/len(v):.0f}" for k, v in sorted(by_site.items())))
    print()
    hdr = [cfg["terms"]["team"].capitalize(), "Site", "Status", "Score", "Delivery", "DORA", "Flags"]
    table = [[r["pod"], r["site"], r["status"], "-" if r["score"] is None else str(r["score"]),
              "-" if r["delivery"] is None else f"{r['delivery']*100:.0f}%", r["dora"], "; ".join(r["flags"]) or "none"] for r in out]
    if a.md:
        print("| " + " | ".join(hdr) + " |"); print("|" + "---|" * len(hdr))
        for t in table: print("| " + " | ".join(t) + " |")
    else:
        w = [max(len(x[i]) for x in [hdr] + table) for i in range(len(hdr) - 1)]
        for t in [hdr] + table:
            print("  ".join(t[i].ljust(w[i]) for i in range(len(w))) + "  " + t[-1])


if __name__ == "__main__":
    main()

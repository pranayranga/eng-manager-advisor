"""Shared helpers: CSV loading with column aliases, thresholds, pod evaluation.
Thresholds mirror assets/dashboard.html. Edit both if you change them."""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "..", "assets", "config.default.json")


def load_config(path=None):
    """Default config merged with an optional user config.json (same shape)."""
    with open(DEFAULT_CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    if path:
        with open(path, encoding="utf-8") as f:
            user = json.load(f)
        for k, v in user.items():
            if k == "metrics":
                for m, mv in v.items():
                    cfg["metrics"].setdefault(m, {}).update(mv)
            elif isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


ALIASES = {
    "pods": {
        "pod": ["pod", "team", "squad", "podname", "teamname"],
        "business_line": ["businessline", "bl", "product", "domain"],
        "site": ["site", "location", "office", "region"],
        "lead": ["lead", "manager", "owner", "em", "techlead"],
        "headcount": ["headcount", "hc", "size", "engineers"],
        "open_roles": ["openroles", "openreqs", "reqs", "vacancies"],
        "planned": ["planned", "plannedpoints", "committedpoints", "commitment"],
        "delivered": ["delivered", "deliveredpoints", "completed", "completedpoints", "done"],
        "deploys_per_week": ["deploysperweek", "deploymentfrequency", "deploys"],
        "lead_time_days": ["leadtimedays", "leadtime", "cycletime", "cycletimedays"],
        "cfr": ["cfr", "changefailurerate", "changefailpct", "changefailure"],
        "mttr_hours": ["mttrhours", "mttr", "timetorestore"],
        "pages_per_week": ["pagesperweek", "pages", "oncallpages"],
        "attrition_risk": ["attritionrisk", "flightrisk", "retentionrisk"],
        "blockers": ["blockers", "openblockers", "dependencies"],
        "exits_12m": ["exits12m", "exits", "attrition12m", "regrettedexits"],
    },
    "capacity": {
        "pod": ["pod", "team", "squad"],
        "headcount": ["headcount", "hc", "size", "engineers"],
        "new_hires": ["newhires", "ramping", "rampinghires"],
        "leave_pct": ["leavepct", "leave", "pto"],
        "oncall_pct": ["oncallpct", "oncall", "support"],
        "interview_pct": ["interviewpct", "interviewing", "hiringload"],
        "committed_weeks": ["committedweeks", "commitments", "plannedweeks"],
    },
    "dora": {
        "pod": ["pod", "team", "squad"],
        "date": ["date", "deployedat", "timestamp", "deploydate"],
        "lead_time_hours": ["leadtimehours", "leadtime", "cycletimehours"],
        "failed": ["failed", "failure", "changefailed", "causedincident"],
        "restore_hours": ["restorehours", "mttrhours", "timetorestore", "restoretime"],
    },
}


def norm(h):
    return re.sub(r"[^a-z0-9]", "", h.lower())


def load(path, kind):
    """Read a CSV and return rows keyed by canonical column names."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        head = next(rd, None)
        if not head:
            sys.exit(f"{path}: empty file")
        lookup = {}
        for canon, names in ALIASES[kind].items():
            for n in names:
                lookup[n] = canon
        cols = [lookup.get(norm(h)) for h in head]
        if "pod" not in cols:
            sys.exit(f"{path}: needs a 'pod' (or team/squad) column. Found: {head}")
        rows = []
        for r in rd:
            if not any(x.strip() for x in r):
                continue
            rows.append({c: v.strip() for c, v in zip(cols, r) if c})
        return rows


def num(v, default=0.0):
    try:
        return float(str(v).replace("%", "").strip())
    except (ValueError, TypeError):
        return default


def lvl(v, cut, higher_better=False):
    g, y = cut
    if higher_better:
        return "g" if v >= g else "y" if v >= y else "r"
    return "g" if v <= g else "y" if v <= y else "r"


def dora_tier(deploys, lead_days, cfr, mttr):
    s = [
        3 if deploys >= 7 else 2 if deploys >= 1 else 1 if deploys >= 0.25 else 0,
        3 if lead_days <= 1 else 2 if lead_days <= 7 else 1 if lead_days <= 30 else 0,
        3 if cfr <= 5 else 2 if cfr <= 10 else 1 if cfr <= 20 else 0,
        3 if mttr <= 1 else 2 if mttr <= 24 else 1 if mttr <= 168 else 0,
    ]
    a = sum(s) / 4
    return "Elite" if a >= 2.5 else "High" if a >= 1.75 else "Medium" if a >= 1 else "Low"


def _has(v):
    return v is not None and str(v).strip() != ""


def evaluate_pod(p, cfg=None):
    """Score one team. Only metrics that are switched on AND present in the data count."""
    cfg = cfg or load_config()
    M = cfg["metrics"]
    checks = []  # (key, label, text, level)

    def add(key, text, level):
        m = M.get(key, {})
        if m.get("on", True):
            checks.append((key, m.get("label", key).split(" (")[0], text, level, m.get("weight", 1), m.get("critical", False)))

    def band(key, v, higher=False):
        m = M[key]
        return lvl(v, (m["green"], m["yellow"]), m.get("higher_is_better", higher))

    hc = num(p.get("headcount"))
    delivery = None
    if _has(p.get("planned")) and num(p.get("planned")) > 0 and _has(p.get("delivered")):
        delivery = num(p.get("delivered")) / num(p.get("planned"))
        add("delivery", f"{delivery*100:.0f}%", band("delivery", delivery * 100, True))
    if _has(p.get("cfr")):
        add("cfr", f"{num(p['cfr']):g}%", band("cfr", num(p["cfr"])))
    if _has(p.get("mttr_hours")):
        add("mttr", f"{num(p['mttr_hours']):g}h", band("mttr", num(p["mttr_hours"])))
    if _has(p.get("lead_time_days")):
        add("lead", f"{num(p['lead_time_days']):g}d", band("lead", num(p["lead_time_days"])))
    if _has(p.get("pages_per_week")):
        add("pages", f"{num(p['pages_per_week']):g}/wk", band("pages", num(p["pages_per_week"])))
    if _has(p.get("open_roles")) and hc:
        add("roles", f"{num(p['open_roles']):g}", band("roles", num(p["open_roles"]) / hc * 100))
    if _has(p.get("blockers")):
        add("blockers", f"{num(p['blockers']):g}", band("blockers", num(p["blockers"])))
    if _has(p.get("attrition_risk")):
        r = p["attrition_risk"].lower()
        add("risk", r, {"low": "g", "medium": "y"}.get(r, "r"))
    if not checks:
        return {"status": "N/A", "score": None, "delivery": delivery, "dora": "n/a", "flags": []}
    reds = sum(1 for c in checks if c[3] == "r")
    yel = sum(1 for c in checks if c[3] == "y")
    crit = any(c[3] == "r" and c[5] for c in checks)
    st = cfg["status"]
    status = "RED" if reds >= st["red_if_reds"] or crit else "YELLOW" if reds >= 1 or yel >= st["yellow_if_yellows"] else "GREEN"
    wsum = sum(c[4] for c in checks) or 1
    score = round(sum({"g": 100, "y": 60, "r": 20}[c[3]] * c[4] for c in checks) / wsum)
    four = [p.get("deploys_per_week"), p.get("lead_time_days"), p.get("cfr"), p.get("mttr_hours")]
    tier = dora_tier(*[num(x) for x in four]) if all(_has(x) for x in four) else "n/a"
    return {"status": status, "score": score, "delivery": delivery, "dora": tier,
            "flags": [f"{c[1]} {c[2]}" for c in checks if c[3] != "g"]}

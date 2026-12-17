"""Frozen analysis. usage: python analyse.py cohort.csv results.json"""
import collections
import csv
import json
import sys

import core


def table(rows, flag):
    p, e, n = core.proportion([flag(r) for r in rows])
    return {"proportion": p, "events": e, "n": n}


def by_cluster(rows, flag):
    g = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        f = flag(r)
        if f is not None:
            g[r["sponsor_key"]][0] += f
            g[r["sponsor_key"]][1] += 1
    return g


def contrast(rows_a, rows_b, flag):
    """Fall from a to b in percentage points with sponsor-cluster 95% limits."""
    boot = core.cluster_bootstrap({"a": by_cluster(rows_a, flag), "b": by_cluster(rows_b, flag)})
    fall = 100 * (table(rows_a, flag)["proportion"] - table(rows_b, flag)["proportion"])
    lo, hi = core.interval([100 * (a - b) for a, b in zip(boot["a"], boot["b"])])
    return fall, lo, hi


def run(rows):
    years = collections.defaultdict(list)
    for r in rows:
        years[int(r["first_submit"][:4])].append(r)
    out = {"by_year": {}, "flow": dict(collections.Counter(
        ("posted" if int(r["posted"]) else "unposted_" + r["first_cycle"]) for r in rows))}
    size = collections.Counter(r["sponsor_key"] for r in rows)
    strata = {
        "industry": lambda r: r["sponsor_class"] == "INDUSTRY",
        "not_industry": lambda r: r["sponsor_class"] != "INDUSTRY",
        "interventional": lambda r: r["study_type"] == "INTERVENTIONAL",
        "other_study_type": lambda r: r["study_type"] != "INTERVENTIONAL",
        "sponsor_1": lambda r: size[r["sponsor_key"]] == 1,
        "sponsor_2_19": lambda r: 2 <= size[r["sponsor_key"]] <= 19,
        "sponsor_20_plus": lambda r: size[r["sponsor_key"]] >= 20,
    }
    primary = core.not_met_first
    for y, rs in sorted(years.items()):
        boot = core.cluster_bootstrap({"y": by_cluster(rs, primary)})["y"]
        posted = [r for r in rs if int(r["posted"])]
        out["by_year"][y] = {
            "primary": table(rs, primary),
            "ci95": core.interval(boot),
            "unknown": sum(primary(r) is None for r in rs),
            "unknown_as_met": table(rs, lambda r: bool(primary(r)))["proportion"],
            "unknown_as_not_met": table(rs, lambda r: primary(r) is not False)["proportion"],
            "posted_only": table(posted, primary),
            "without_unposted_cancelled": table(
                [r for r in rs if r["first_cycle"] != "cancelled"], primary),
            "not_met_by_days": {d: table(rs, lambda r, d=d: core.not_met_within(r, d))
                                for d in (30, 90, 180, 330)},
            "strata": {k: table([r for r in rs if f(r)], primary) for k, f in strata.items()},
        }
    if 2019 in years and 2025 in years:
        a, b = years[2019], years[2025]
        fall, lo, hi = contrast(a, b, primary)
        out["primary_contrast"] = {"fall_points": fall, "ci95": [lo, hi],
                                   "verdict": core.verdict(fall, lo, hi)}
        d180 = contrast(a, b, lambda r: core.not_met_within(r, 180))
        out["not_met_180d_contrast"] = {"fall_points": d180[0], "ci95": list(d180[1:])}
        std = []
        for rs in (a, b):
            total = 0.0
            for k in ("industry", "not_industry"):
                w = sum(strata[k](r) for r in a) / len(a)
                total += w * table([r for r in rs if strata[k](r)], primary)["proportion"]
            std.append(total)
        out["fall_points_standardised_to_2019_sponsor_class"] = 100 * (std[0] - std[1])
    return out


if __name__ == "__main__":
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
    if not rows:
        raise SystemExit("empty cohort")
    if any(int(r["first_submit"][:4]) in core.ELIGIBLE_YEARS for r in rows) and not core.check_frozen():
        raise SystemExit("eligible years: PROTOCOL.sha256 missing or does not match")
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(run(rows), f, indent=1)

"""Pilot on excluded dates only: compare with Zarin 2019 first-cycle success (31% / 17%).
usage: python pilot_zarin.py pilot.csv out.json"""
import csv
import json
import sys

import core

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
if any(not ("2017-05-01" <= r["first_submit"] <= "2018-08-31") for r in rows):
    raise SystemExit("pilot accepts only 2017-05-01 to 2018-08-31")
out = {}
for name, keep in (("industry", lambda c: c == "INDUSTRY"), ("not_industry", lambda c: c != "INDUSTRY")):
    sel = [r for r in rows if keep(r["sponsor_class"])]
    p, e, n = core.proportion([core.not_met_first(r) for r in sel])
    out[name] = {"records": len(sel), "known": n, "met_first": n - e, "success": 1 - p,
                 "success_posted_only": 1 - core.proportion(
                     [core.not_met_first(r) for r in sel if int(r["posted"])])[0]}
out["flow"] = {}
for r in rows:
    k = "posted" if int(r["posted"]) else "unposted_" + r["first_cycle"]
    out["flow"][k] = out["flow"].get(k, 0) + 1
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
print(json.dumps(out, indent=1))

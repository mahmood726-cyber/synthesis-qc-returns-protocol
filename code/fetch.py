"""Fetch one window of first results submissions. No names are written to disk.
usage: python fetch.py START END OUT.csv   (eligible years need a verified PROTOCOL.sha256)"""
import csv
import json
import sys
import time
import urllib.parse
import urllib.request

import core

API = "https://clinicaltrials.gov/api/v2/"
FIELDS = ("NCTId,ResultsFirstSubmitDate,ResultsFirstSubmitQCDate,SubmissionTracking,"
          "LeadSponsorClass,LeadSponsorName,StudyType")
COLS = ["nct_id", "posted", "first_submit", "qc_date", "first_cycle", "sponsor_class",
        "study_type", "sponsor_key"]


def get(path, params=None):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "registry-study/0.1"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))


def pages(query):
    token, seen, total = None, 0, None
    while True:
        p = {"filter.advanced": query, "fields": FIELDS, "pageSize": 1000, "countTotal": "true"}
        if token:
            p["pageToken"] = token
        d = get("studies", p)
        total = d.get("totalCount", total)
        seen += len(d["studies"])
        yield from d["studies"]
        token = d.get("nextPageToken")
        if not token:
            break
        time.sleep(0.5)
    if seen != total:
        raise SystemExit(f"partial download: {seen} of {total}")


def main(start, end, out):
    if core.overlaps_eligible(start, end) and not core.check_frozen():
        raise SystemExit("eligible years: PROTOCOL.sha256 missing or does not match")
    before = get("version")["dataTimestamp"]
    rng = f"RANGE[{start},{end}]"
    rows = {}
    for s in pages(f"AREA[HasResults]false AND AREA[EstimatedResultsFirstSubmitDate]{rng}"):
        r = core.parse(s, posted=False)
        rows[r["nct_id"]] = r
    for s in pages(f"AREA[HasResults]true AND AREA[ResultsFirstSubmitDate]{rng}"):
        r = core.parse(s, posted=True)
        rows[r["nct_id"]] = r  # posted wins
    after = get("version")["dataTimestamp"]
    if before != after:
        raise SystemExit("registry data changed during download; run again")
    if not rows:
        raise SystemExit("no rows")
    keys = {}
    for nct in sorted(rows):
        r = rows[nct]
        name = r.pop("sponsor_name") or nct
        r["sponsor_key"] = keys.setdefault(name, len(keys) + 1)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows[n] for n in sorted(rows))
    meta = {"start": start, "end": end, "data_timestamp": after, "rows": len(rows),
            "sha256": core.sha(out)}
    with open(out + ".meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print(meta)


if __name__ == "__main__":
    main(*sys.argv[1:4])

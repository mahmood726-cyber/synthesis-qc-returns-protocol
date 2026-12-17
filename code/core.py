"""Frozen definitions for study 65 (ClinicalTrials.gov first results submission). See PROTOCOL.md."""
import datetime as dt
import hashlib
import pathlib
import random

ELIGIBLE_YEARS = range(2019, 2026)
ROOT = pathlib.Path(__file__).resolve().parent.parent


def check_frozen(root=ROOT):
    """True only if every file listed in PROTOCOL.sha256 exists and matches (LF-normalised)."""
    manifest = root / "PROTOCOL.sha256"
    if not manifest.exists():
        return False
    lines = [x for x in manifest.read_text().splitlines() if x.strip()]
    for line in lines:
        digest, name = line.split()
        f = root / name
        if not f.exists() or sha(f) != digest:
            return False
    return bool(lines)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def overlaps_eligible(start, end):
    return int(start[:4]) <= max(ELIGIBLE_YEARS) and int(end[:4]) >= min(ELIGIBLE_YEARS)


def day(s):
    return dt.date.fromisoformat(s)


def parse(study, posted):
    """One API record -> one row. posted = the record came from the posted-results query."""
    ps = study["protocolSection"]
    st = ps.get("statusModule", {})
    lead = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
    row = {"nct_id": ps["identificationModule"]["nctId"], "posted": int(posted),
           "sponsor_class": lead.get("class", ""), "sponsor_name": lead.get("name", ""),
           "study_type": ps.get("designModule", {}).get("studyType", ""),
           "first_submit": "", "qc_date": "", "first_cycle": ""}
    if posted:
        row["first_submit"] = st.get("resultsFirstSubmitDate", "")
        row["qc_date"] = st.get("resultsFirstSubmitQcDate", "")
        return row
    tr = study.get("derivedSection", {}).get("miscInfoModule", {}).get("submissionTracking", {})
    row["first_submit"] = tr.get("estimatedResultsFirstSubmitDate", "")
    infos = tr.get("submissionInfos", [])
    if not infos:
        row["first_cycle"] = "no_history"
        return row
    first = infos[0]  # the API lists cycles in time order
    if first.get("resetDate"):
        row["first_cycle"] = "returned"
    elif first.get("unreleaseDate") or first.get("unreleaseDateUnknown"):
        row["first_cycle"] = "cancelled"
    elif len(infos) > 1:
        row["first_cycle"] = "superseded"
    else:
        row["first_cycle"] = "pending"
    return row


def not_met_first(row):
    """Primary outcome: True = first submitted version did not meet QC criteria; None = unknown."""
    if not row["first_submit"]:
        return None
    if int(row["posted"]):
        if not row["qc_date"] or row["qc_date"] < row["first_submit"]:
            return None
        return row["qc_date"] > row["first_submit"]
    if row["first_cycle"] in ("returned", "cancelled", "superseded"):
        return True
    return None


def not_met_within(row, days):
    """True if no version had met QC criteria `days` days after first submission."""
    if int(row["posted"]):
        if not row["qc_date"]:
            return None
        return (day(row["qc_date"]) - day(row["first_submit"])).days > days
    return True


def proportion(flags):
    known = [f for f in flags if f is not None]
    return (sum(known) / len(known), sum(known), len(known)) if known else (None, 0, 0)


def cluster_bootstrap(groups, reps=2000, seed=65):
    """groups: {name: {cluster: (events, n)}}. Resample sponsors jointly across groups.
    Returns {name: [proportion per replicate]} with replicates aligned for differences."""
    clusters = sorted({c for g in groups.values() for c in g})
    rng = random.Random(seed)
    out = {k: [] for k in groups}
    for _ in range(reps):
        draw = rng.choices(clusters, k=len(clusters))
        for k, g in groups.items():
            e = sum(g[c][0] for c in draw if c in g)
            n = sum(g[c][1] for c in draw if c in g)
            out[k].append(e / n if n else float("nan"))
    return out


def interval(values, level=0.95):
    v = sorted(x for x in values if x == x)
    return v[int((1 - level) / 2 * len(v))], v[min(len(v) - 1, int((1 + level) / 2 * len(v)))]


def verdict(fall, lower, upper):
    """fall = 2019 minus 2025 proportion, in percentage points, with 95% limits."""
    if fall >= 10 and lower > 5:
        return "improved"
    if fall <= -10 and upper < -5:
        return "worsened substantially"
    if -5 < fall < 5:
        return "not improved (change under 5 points)"
    if fall <= -5:
        return "worsened modestly"
    return "modest or uncertain improvement"

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "code"))
import analyse  # noqa: E402
import core  # noqa: E402


def study(posted=None, infos=None, est="2018-01-01"):
    s = {"protocolSection": {"identificationModule": {"nctId": "NCT00000000"}, "statusModule": posted or {},
                             "sponsorCollaboratorsModule": {"leadSponsor": {"class": "OTHER", "name": "X"}}}}
    if infos is not None:
        s["derivedSection"] = {"miscInfoModule": {"submissionTracking": {
            "estimatedResultsFirstSubmitDate": est, "submissionInfos": infos}}}
    return s


def posted(a, b):
    return core.parse(study({"resultsFirstSubmitDate": a, "resultsFirstSubmitQcDate": b}), True)


def unposted(*infos):
    return core.parse(study(infos=list(infos)), False)


def test_posted_outcome():
    assert core.not_met_first(posted("2018-01-01", "2018-01-01")) is False
    assert core.not_met_first(posted("2018-01-01", "2018-02-01")) is True
    assert core.not_met_first(posted("2018-01-01", "")) is None
    assert core.not_met_first(posted("2018-01-02", "2018-01-01")) is None


def test_unposted_states():
    rel = {"releaseDate": "2018-01-01"}
    cases = [(dict(rel, resetDate="2018-02-01"), "returned", True),
             (dict(rel, unreleaseDate="2018-01-02"), "cancelled", True),
             (dict(rel, unreleaseDateUnknown=True), "cancelled", True),
             (rel, "pending", None)]
    for info, state, outcome in cases:
        r = unposted(info)
        assert (r["first_cycle"], core.not_met_first(r)) == (state, outcome)
    assert core.not_met_first(unposted(rel, rel)) is True
    assert core.not_met_first(unposted()) is None


def test_only_first_cycle_decides():
    r = unposted({"releaseDate": "2018-01-01"}, {"releaseDate": "2018-03-01", "resetDate": "2018-04-01"})
    assert r["first_cycle"] == "superseded"


def test_days():
    r = posted("2018-01-01", "2018-01-31")
    assert core.not_met_within(r, 30) is False and core.not_met_within(r, 29) is True
    assert core.not_met_within(unposted(), 330) is True


def test_proportion_empty():
    assert core.proportion([]) == (None, 0, 0)
    assert core.proportion([None, True, False]) == (0.5, 1, 2)


def test_verdict():
    assert core.verdict(12, 10, 14) == "improved"
    assert core.verdict(11, 3, 19) == "modest or uncertain improvement"
    assert core.verdict(2, 0, 4).startswith("not improved")
    assert core.verdict(-7, -9, -5) == "worsened modestly"
    assert core.verdict(-12, -14, -10) == "worsened substantially"


def test_freeze_guard(tmp_path):
    assert not core.check_frozen(tmp_path)
    (tmp_path / "a").write_bytes(b"x\n")
    (tmp_path / "PROTOCOL.sha256").write_text(core.sha(tmp_path / "a") + "  a\n")
    assert core.check_frozen(tmp_path)
    (tmp_path / "a").write_bytes(b"y\n")
    assert not core.check_frozen(tmp_path)
    assert core.overlaps_eligible("2018-01-01", "2019-01-01")
    assert not core.overlaps_eligible("2017-05-01", "2018-08-31")


def test_run_end_to_end_synthetic():
    rows = []
    for i in range(200):
        y = 2019 if i < 100 else 2025
        fail = i % 100 < (80 if y == 2019 else 60)
        rows.append({"nct_id": str(i), "posted": 1, "first_submit": f"{y}-01-01",
                     "qc_date": f"{y}-03-01" if fail else f"{y}-01-01", "first_cycle": "",
                     "sponsor_class": "INDUSTRY" if i % 2 else "OTHER", "study_type": "INTERVENTIONAL",
                     "sponsor_key": str(i % 37)})
    out = analyse.run(rows)
    assert abs(out["primary_contrast"]["fall_points"] - 20) < 1e-9
    assert abs(out["fall_points_standardised_to_2019_sponsor_class"] - 20) < 1e-9
    assert out["by_year"][2019]["primary"]["events"] == 80

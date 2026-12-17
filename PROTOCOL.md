# Protocol: first results submissions to ClinicalTrials.gov that did not pass quality control, 2019-2025

Written 2026-12-17, before the outcome was computed for any eligible year. Study 65 (shortlist T7).
Not yet publicly timestamped: that must happen before the eligible years are fetched.

## Question
How often did the first version of a results submission not meet the National Library of Medicine (NLM)
quality control (QC) criteria, 2019-2025, and did this change?

## Prior work (searched 2026-12-17; abstracts and search summaries unless stated)
Sources: PubMed connector, Europe PMC, OpenAlex, Consensus (3 results per search), web search, two NLM
modernization reports (keyword search of the text only). No study giving this figure for 2019-2025 was
found. "Not found" is not evidence of absence.
- Zarin 2019, PMID 31722160, doi 10.1056/NEJMsr1907644 (full text read, PMC8591666): first-cycle success
  31% (862/2,780) industry and 17% (582/3,486) non-industry; first submitted from 1 May 2017, reviewed by
  30 September 2018.
- Keyes 2019, PMID 31657841, doi 10.1001/jamainternmed.2019.4710: one institution, time to posting.
- Tetteh 2020, PMID 32755266, doi 10.1177/1740774520942746: one institution, checklist before and after.

## Data
ClinicalTrials.gov API v2, public fields, one download (code/fetch.py). Two groups that do not overlap:
1. **Posted** records: `resultsFirstSubmitDate`, `resultsFirstSubmitQcDate`. NLM defines the second as the
   date of the first submission consistent with its QC criteria. Submission history is not kept in the API.
2. **Not posted** records with a submission: `submissionTracking.estimatedResultsFirstSubmitDate` and
   `submissionInfos` (release, reset, cancellation dates of each cycle).
Using both groups removes the bias of looking only at results that eventually posted.

## Eligibility
Every record, any study type, whose first results submission date is 1 January 2019 to 31 December 2025.
Full population, no sampling. Records deleted from the registry cannot be seen.

## Primary outcome and estimand
Proportion of first submissions whose first submitted version did not meet QC criteria, by calendar year of
first submission.
- Posted: the QC-met date is later than the first submission date.
- Not posted: the first cycle was returned (reset date), cancelled by the sponsor (cancellation date), or
  followed by a further cycle without either date.
- Unknown (left out of the denominator, counted and reported): a single cycle still awaiting review, no
  history, or a missing or impossible date.

This counts a version the sponsor withdrew before review as "did not meet". The registry does not allow
posted records to be split into "returned by NLM" and "withdrawn by the sponsor", so the paper must say
"did not meet QC criteria as first submitted", not "was rejected". A same-day withdrawal and resubmission
that then passed counts as met.

## Primary comparison and decision rule
Fall = proportion in 2019 minus proportion in 2025, percentage points, 95% interval by bootstrap resampling
of lead sponsors (2,000 replicates, seed 65), since submissions cluster within sponsors.
| Result | Statement |
|---|---|
| fall >= 10 and lower limit > 5 | improved |
| -5 < fall < 5 | not improved |
| fall <= -10 and upper limit < -5 | worsened substantially |
| other fall <= -5 | worsened modestly |
| otherwise | modest or uncertain improvement |

Why 10 points: at about 6,000-7,000 first submissions a year, it is about one review cycle saved or added
for 600-700 submissions, and it is smaller than the 14-point industry/non-industry gap NLM reported for
2017-2018, so it is a difference already treated as material. Under 5 points (half of that) is treated as
no useful change. The 10 and 5 values were set in the shortlist before this protocol.

## Secondary analyses (descriptive, no decision rule)
1. Each year 2019-2025 (the trend; 2019 and 2025 alone can hide a dip or peak).
2. Delay: proportion with no version meeting QC criteria 30, 90, 180 and 330 days after first submission;
   the 180-day 2019-2025 difference. Every eligible record has at least 350 days of follow-up.
3. Strata: industry versus other lead sponsor; interventional versus other; sponsor's number of submissions
   in 2019-2025 (1, 2-19, 20 or more).
4. The 2019-2025 difference standardised to the 2019 industry/other mix.

## Sensitivity analyses
Unknowns all counted as met, then all as not met; posted records only (to show the size of the survivor
bias); leaving out unposted records whose first cycle was cancelled.

## Pilot on excluded dates (1 May 2017 to 31 August 2018)
7,710 records (6,926 posted, 662 unposted returned, 122 unposted cancelled; no unknowns in the unposted
group, one posted record with unknown outcome).

| | This method: met at first submission | Zarin 2019 |
|---|---|---|
| Industry | 27.2% (956/3,519) | 31.0% (862/2,780) |
| Non-industry | 14.3% (598/4,189) | 17.1% (582/3,486) |

Close, not identical: 3-4 points lower, with more records (7,709 against 6,266). Known differences: Zarin
used internal review-cycle records with a review cut-off of 30 September 2018; this method counts
withdrawals as not met and uses the registry as it stood on 17 December 2026. The gap in record numbers is
not explained. The pilot shows the measure behaves as NLM's did; it does not prove it record by record.

## What had been seen before freezing
- Eligible total of posted records with first submission 2019-2025 (39,535) and of unposted (6,164).
- Counts per year, 2017-2026, of unposted and of posted records. Unposted records are all "not met", so
  these give a lower bound on the outcome. Unposted / posted: 2019 445/5,092; 2020 479/5,876; 2021
  609/5,722; 2022 967/5,154; 2023 1,172/5,840; 2024 1,143/5,757; 2025 1,349/6,094. The bound rises over
  time, partly because recent submissions have had less time to pass. The decision rule was not changed
  after seeing them.
- A few single unposted records from eligible years, while checking field structure.
- No first-submission proportion was computed for any eligible year.

## Limits
- Posted records keep only two dates: reasons for return, number of cycles and withdrawals are unknown.
- A current snapshot: records can be deleted or edited.
- Changes in QC criteria, NLM review practice, the submission system, sponsor mix and the 2020 policy of
  posting some unpassed results with comments are all mixed into any trend. No cause can be claimed.
- QC checks apparent errors and clarity, not whether results are correct.
- Dates are calendar days; review time and sponsor response time cannot be separated.
- One implementation so far. A second, independent one is required before submission.

## Deviations
Any change after the freeze goes in DEVIATIONS.md with its reason. The title and report stay the same
whatever the result.

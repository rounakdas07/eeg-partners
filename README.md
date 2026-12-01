# Completed EEG studies and recruiting epilepsy trials

An independent research brief prepared for **Neuronostics** by **Rounak Das**, 1 December 2026.

**Read the brief:** https://rounakdas07.github.io/eeg-partners/

The reproducible screen links **six completed EEG studies and five recruiting epilepsy drug trials across four registered lead sponsors**. It screens 3,135 downloaded records (3,121 unique records) and ranks UCB, Praxis, Ionis and Supernus using the published rule. The findings are sponsor-level research leads, not validated BioEP partners or evidence that raw EEG data are accessible.

## What is included

- `index.html`: the complete research brief. All findings are present in the HTML; JavaScript and network requests are not required to read it.
- `cleaned-trials.csv`: the 11 unique retained studies, including all matched EEG outcomes.
- `QUALITY_REPORT.md`: counts, exclusion reasons and ten reproducibly sampled kept rows.
- `data/screening-audit.csv`: a decision for every row in both query screens. Fourteen NCT records occur in both screens; the final CSV deduplicates them.
- `data/retained-source-records.json`: original API records for every retained study.
- `data/raw/*manifest.json`: exact public API queries, retrieval timestamps, page sizes and SHA-256 hashes of the downloaded responses.
- `scripts/`: retrieval, deterministic selection and rendering. No manual study inclusion labels or corporate alias tables.
- `tests/`: boundary checks, source/CSV reconciliation and static-page checks.

The title describes the finding. `index.html` is the standard GitHub Pages entry file, not a product name.

## Reproduce

Python 3.10+; standard library only. From this directory:

```sh
python scripts/fetch_trials.py --as-of 2026-12-01
python scripts/fetch_sponsor_eeg.py
python scripts/analyse.py
python scripts/render.py
python -m unittest discover -s tests -v
```

ClinicalTrials.gov is a live registry: re-fetching later may change results. The analysis date and windows in `scripts/analyse.py` are deliberately fixed for this dated brief. To produce a new edition, update those dates, re-run the complete screen and revise the narrative and snapshot checks to match the new data. Large full-query downloads are reproducible and ignored in Git; the two manifests and retained raw records preserve the published provenance.

## Selection and ranking

1. Search conditions for `epilepsy OR epileptic OR seizures OR seizure`. Require an interventional study, explicit relevant condition, industry lead sponsor, and drug/biological intervention.
2. Require `RECRUITING`, an update within the preceding year, a study completion date that has not passed, and a site explicitly marked recruiting. This produces 27 studies from 17 sponsors.
3. Search those sponsor names for EEG terminology across indications. Keep completed studies with actual completion in the preceding five years and EEG mentioned in a registered outcome. Observational cohorts and healthy volunteers are eligible but explicitly identified. Safety-only outcome titles and EEG mentions confined to eligibility do not qualify.
4. Match lead-sponsor names after Unicode/case/punctuation normalisation. Do not infer parents, acquisitions or aliases. Require different completed and recruiting studies.
5. Score: 2 per completed EEG study that excludes healthy volunteers, 1 per other completed EEG study, plus 1 per recruiting epilepsy trial. Break ties by the latest EEG-study completion, then sponsor name.

## Interpretation

This identifies research conversations, not clinical suitability, hiring likelihood, validated biomarkers or commercial demand. Registry outcomes are plans; enrolment is not a count of usable EEGs. A completed study does not prove all measurements were collected. Current-trial and historical-cohort drugs and populations can differ. Paediatric, healthy-volunteer and sedation recordings require particular scrutiny before applying conclusions to adult epilepsy care. Registries can omit exploratory EEG measures, and corporate name changes can hide matches.

The company context comes from its [funding announcement](https://www.neuronostics.com/news/neuronostics-has-raised-3m-in-new-investment/) and [research pages](https://www.neuronostics.com/ongoing-research/). This brief is independent and was not commissioned or endorsed by Neuronostics.

## Hosting

GitHub Pages, `main` branch, repository root. No dependencies, build service, API keys, analytics or external assets are needed.

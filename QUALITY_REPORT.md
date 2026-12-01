# Quality report — Neuronostics EEG partner brief

Snapshot: 1 December 2026.

## Counts

```json
{
  "pulled": 3135,
  "epilepsy_query_records": 3113,
  "sponsor_eeg_query_records": 22,
  "duplicate_records_between_queries": 14,
  "duplicate_records_within_queries": 0,
  "unique_records": 3121,
  "base_dropped": {
    "lead sponsor not classified INDUSTRY": 1124,
    "not interventional": 917,
    "no explicit epilepsy/seizure condition": 392,
    "no drug or biological intervention": 81
  },
  "base_kept": 599,
  "recruiting_branch_dropped": {
    "not recruiting": 567,
    "registry update outside last 12 months": 5
  },
  "recruiting_branch_kept": 27,
  "recruiting_sponsors_screened": 17,
  "eeg_branch_dropped": {
    "not completed": 6,
    "actual completion outside five-year window": 10
  },
  "eeg_branch_kept": 6,
  "paired_sponsors": 4,
  "final_studies_kept": 11,
  "final_completed_eeg": 6,
  "final_recruiting": 5,
  "recruiting_studies_without_qualifying_eeg_history": 22,
  "random_sample_seed": 20261201
}
```

The two query screens overlap by 14 records. Branch exclusions are sequential within each query; do not add them as mutually exclusive exclusions across both queries.

## Ten randomly sampled kept rows

Fixed seed: 20261201. Sampled without replacement from the 11 retained studies.

| NCT record | Sponsor | Role | Completion | Latest update | Population |
|---|---|---|---|---|---|
| [NCT05049343](https://clinicaltrials.gov/study/NCT05049343) | Supernus Pharmaceuticals, Inc. | completed_eeg | 2021-12-03 | 2025-09-17 | Healthy volunteers accepted; 21 years to 55 years |
| [NCT05077904](https://clinicaltrials.gov/study/NCT05077904) | UCB Biopharma SRL | recruiting | 2027-03-29 | 2026-11-20 | Patients; no healthy volunteers; 12 years and over |
| [NCT07531745](https://clinicaltrials.gov/study/NCT07531745) | Ionis Pharmaceuticals, Inc. | recruiting | 2030-12 | 2026-11-02 | Patients; no healthy volunteers; 2 years to 12 years |
| [NCT07020988](https://clinicaltrials.gov/study/NCT07020988) | UCB Biopharma SRL | completed_eeg | 2026-01-21 | 2026-02-20 | Healthy volunteers accepted; 20 years to 55 years |
| [NCT04666610](https://clinicaltrials.gov/study/NCT04666610) | UCB Biopharma SRL | completed_eeg | 2026-07-07 | 2026-10-30 | Patients; no healthy volunteers; 2 years to 25 years |
| [NCT05518578](https://clinicaltrials.gov/study/NCT05518578) | Supernus Pharmaceuticals, Inc. | recruiting | 2027-12-31 | 2026-04-21 | Patients; no healthy volunteers; 18 years to 70 years |
| [NCT03876522](https://clinicaltrials.gov/study/NCT03876522) | Ionis Pharmaceuticals, Inc. | completed_eeg | 2022-04-01 | 2022-09-28 | Patients; no healthy volunteers; 5 years and over |
| [NCT05109234](https://clinicaltrials.gov/study/NCT05109234) | UCB Biopharma SRL | completed_eeg | 2025-03-18 | 2025-10-22 | Patients; no healthy volunteers; 2 years to 26 years |
| [NCT06798896](https://clinicaltrials.gov/study/NCT06798896) | Supernus Pharmaceuticals, Inc. | recruiting | 2027-08 | 2026-10-01 | Patients; no healthy volunteers; 18 years to 70 years |
| [NCT07019922](https://clinicaltrials.gov/study/NCT07019922) | Praxis Precision Medicines | recruiting | 2028-12 | 2026-08-03 | Patients; no healthy volunteers; 1 day to 18 years |

#!/usr/bin/env python3
"""Deterministic registry screen; no study-specific inclusion overrides."""
import calendar
from collections import Counter, defaultdict
import csv
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
AS_OF = dt.date(2026, 12, 1)
RECENT = dt.date(2021, 12, 1)
FRESH = dt.date(2025, 12, 1)
EEG = re.compile(r'\b(?:q?eeg|veeg|electroencephal\w*|photoparoxysmal)\b', re.I)
SAFETY = re.compile(r'adverse|safety|tolerability|clinically significant.*abnormal', re.I)
CONDITION = re.compile(r'epilep|seizur|dravet|lennox|infantile spasm', re.I)
NON_EPILEPTIC = re.compile(r'non[ -]?epilep|psychogenic|febrile|eclampsia', re.I)


def clean(value):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value or '')).strip()


def sponsor_key(name):
    # Deliberately conservative: no manual alias table or corporate-parent merging.
    return re.sub(r'[^a-z0-9]+', '', clean(name).lower())


def date_bounds(value):
    if not value:
        return None, None
    try:
        if len(value) == 4:
            return dt.date(int(value), 1, 1), dt.date(int(value), 12, 31)
        if len(value) == 7:
            y, m = map(int, value.split('-'))
            return dt.date(y, m, 1), dt.date(y, m, calendar.monthrange(y, m)[1])
        d = dt.date.fromisoformat(value)
        return d, d
    except ValueError:
        return None, None


def qualified_outcomes(protocol):
    hits, safety = [], []
    for kind, outcomes in protocol.get('outcomesModule', {}).items():
        if kind not in ('primaryOutcomes', 'secondaryOutcomes', 'otherOutcomes'):
            continue
        for outcome in outcomes:
            measure = clean(outcome.get('measure'))
            description = clean(outcome.get('description'))
            if EEG.search(measure + ' ' + description):
                item = {'type': kind.replace('Outcomes', ''), 'measure': measure,
                        'description': description, 'time_frame': clean(outcome.get('timeFrame'))}
                (safety if SAFETY.search(measure) else hits).append(item)
    return hits, safety


def basic_reason(p):
    if not p.get('identificationModule', {}).get('nctId'):
        return 'missing NCT identifier'
    d = p.get('designModule', {})
    if d.get('studyType') != 'INTERVENTIONAL':
        return 'not interventional'
    conditions = p.get('conditionsModule', {}).get('conditions', [])
    if not any(CONDITION.search(c) and not NON_EPILEPTIC.search(c) for c in conditions):
        return 'no explicit epilepsy/seizure condition'
    sponsor = p.get('sponsorCollaboratorsModule', {}).get('leadSponsor', {})
    if sponsor.get('class') != 'INDUSTRY':
        return 'lead sponsor not classified INDUSTRY'
    if not clean(sponsor.get('name')):
        return 'missing lead sponsor name'
    interventions = p.get('armsInterventionsModule', {}).get('interventions', [])
    if not any(i.get('type') in ('DRUG', 'BIOLOGICAL') for i in interventions):
        return 'no drug or biological intervention'
    if 'neuronostics' in sponsor_key(sponsor['name']):
        return 'Neuronostics own study'
    return None


def eeg_reason(p, hits):
    s = p.get('statusModule', {})
    if s.get('overallStatus') != 'COMPLETED':
        return 'not completed'
    end = s.get('completionDateStruct', {})
    lo, hi = date_bounds(end.get('date'))
    if end.get('type') != 'ACTUAL' or not lo:
        return 'missing actual completion date'
    if lo < RECENT or hi > AS_OF:
        return 'actual completion outside five-year window'
    if not hits:
        return 'no eligible EEG outcome (safety-only excluded)'
    return None


def active_reason(p):
    s = p.get('statusModule', {})
    if s.get('overallStatus') != 'RECRUITING':
        return 'not recruiting'
    lo, hi = date_bounds(s.get('lastUpdatePostDateStruct', {}).get('date'))
    if not lo or lo < FRESH or hi > AS_OF:
        return 'registry update outside last 12 months'
    lo, hi = date_bounds(s.get('completionDateStruct', {}).get('date'))
    if not hi or hi < AS_OF:
        return 'missing or passed study completion date'
    sites = p.get('contactsLocationsModule', {}).get('locations', [])
    if not any(site.get('status') == 'RECRUITING' for site in sites):
        return 'no site explicitly recruiting'
    return None


def flatten(p, role, hits):
    ident = p['identificationModule']
    s = p.get('statusModule', {})
    d = p.get('designModule', {})
    el = p.get('eligibilityModule', {})
    sites = p.get('contactsLocationsModule', {}).get('locations', [])
    sponsor = p['sponsorCollaboratorsModule']['leadSponsor']['name']
    interventions = p.get('armsInterventionsModule', {}).get('interventions', [])
    return {'nct_id': ident['nctId'], 'title': clean(ident.get('briefTitle')),
            'sponsor': clean(sponsor), 'sponsor_key': sponsor_key(sponsor),
            'role': role, 'status': s.get('overallStatus'),
            'study_type': d.get('studyType', 'Not reported'),
            'healthy_volunteers': el.get('healthyVolunteers'),
            'completion_date': s.get('completionDateStruct', {}).get('date', ''),
            'completion_type': s.get('completionDateStruct', {}).get('type', ''),
            'last_update': s.get('lastUpdatePostDateStruct', {}).get('date', ''),
            'status_verified': s.get('statusVerifiedDate', ''),
            'phase': ' / '.join(d.get('phases', [])) or 'Not reported',
            'enrolment': d.get('enrollmentInfo', {}).get('count'),
            'enrolment_type': d.get('enrollmentInfo', {}).get('type', 'Not reported'),
            'conditions': [clean(c) for c in p.get('conditionsModule', {}).get('conditions', [])],
            'interventions': sorted({clean(i.get('name')) for i in interventions if i.get('type') in ('DRUG', 'BIOLOGICAL')}),
            'minimum_age': el.get('minimumAge', 'Not reported'),
            'maximum_age': el.get('maximumAge', 'Not reported'),
            'age_groups': el.get('stdAges', []),
            'eeg_outcomes': hits if role == 'completed_eeg' else [],
            'countries': sorted({clean(x.get('country')) for x in sites if x.get('country')}),
            'recruiting_countries': sorted({clean(x.get('country')) for x in sites if x.get('status') == 'RECRUITING' and x.get('country')}),
            'recruiting_sites': sum(x.get('status') == 'RECRUITING' for x in sites),
            'results_posted': False,
            'url': 'https://clinicaltrials.gov/study/' + ident['nctId']}


def analyse(studies, sponsor_studies):
    # First screen: find sponsors with an explicitly recruiting epilepsy drug trial.
    seen, active, audit = set(), defaultdict(list), []
    base_drops, active_drops = Counter(), Counter()
    base_count, query_duplicates = 0, 0
    for study in studies:
        p = study.get('protocolSection', {})
        nct = p.get('identificationModule', {}).get('nctId', '')
        if nct and nct in seen:
            query_duplicates += 1
            continue
        if nct:
            seen.add(nct)
        reason = basic_reason(p)
        if reason:
            base_drops[reason] += 1
            ar = ''
        else:
            base_count += 1
            ar = active_reason(p)
            if ar:
                active_drops[ar] += 1
            else:
                row = flatten(p, 'recruiting', [])
                active[row['sponsor_key']].append(row)
        audit.append({'nct_id': nct, 'query': 'epilepsy', 'base': reason or 'kept',
                      'eeg': '', 'recruiting': ar or ('kept' if not reason else ''), 'final': 'excluded'})
    # Second screen: completed EEG studies by those sponsors, including observational
    # cohorts and healthy volunteers. These are disclosed separately on the page.
    eeg, eeg_drops = defaultdict(list), Counter()
    source_seen = set()
    for study in sponsor_studies:
        p = study.get('protocolSection', {})
        nct = p.get('identificationModule', {}).get('nctId', '')
        if nct in source_seen:
            query_duplicates += 1
            continue
        source_seen.add(nct)
        sponsor = p.get('sponsorCollaboratorsModule', {}).get('leadSponsor', {})
        key = sponsor_key(sponsor.get('name'))
        hits, _ = qualified_outcomes(p)
        if sponsor.get('class') != 'INDUSTRY' or key not in active:
            reason = 'lead sponsor not an exact normalised match to recruiting screen'
        else:
            reason = eeg_reason(p, hits)
        if reason:
            eeg_drops[reason] += 1
        else:
            row = flatten(p, 'completed_eeg', hits)
            row['results_posted'] = 'resultsSection' in study
            eeg[key].append(row)
        audit.append({'nct_id': nct, 'query': 'sponsor_eeg', 'base': '',
                      'eeg': reason or 'kept', 'recruiting': '', 'final': 'excluded'})
    keys = sorted(set(eeg) & set(active))
    sponsors, kept = [], []
    for key in keys:
        completed = sorted(eeg[key], key=lambda r: (r['completion_date'], r['nct_id']), reverse=True)
        recruiting = sorted(active[key], key=lambda r: (r['last_update'], r['nct_id']), reverse=True)
        assert set(r['nct_id'] for r in completed).isdisjoint(r['nct_id'] for r in recruiting)
        # Patient-only completed cohorts carry twice the evidence weight of healthy-
        # volunteer/mixed/unspecified cohorts. This is an outreach rule, not validation.
        patient_studies = sum(r['healthy_volunteers'] is False for r in completed)
        score = 2 * patient_studies + (len(completed) - patient_studies) + len(recruiting)
        sponsors.append({'key': key, 'name': recruiting[0]['sponsor'],
                         'names_in_registry': sorted({r['sponsor'] for r in completed + recruiting}),
                         'score': score, 'patient_eeg_studies': patient_studies,
                         'completed_eeg_trials': completed, 'recruiting_trials': recruiting,
                         'latest_completed': completed[0]['completion_date']})
        kept.extend(completed + recruiting)
    sponsors.sort(key=lambda x: (-x['score'], -date_bounds(x['latest_completed'])[0].toordinal(), x['name'].casefold()))
    for rank, sponsor in enumerate(sponsors, 1):
        sponsor['rank'] = rank
        for row in sponsor['completed_eeg_trials'] + sponsor['recruiting_trials']:
            row['sponsor_rank'] = rank
            row['sponsor_score'] = sponsor['score']
    ids = {r['nct_id'] for r in kept}
    for row in audit:
        if row['nct_id'] in ids:
            row['final'] = 'kept'
    report = {'pulled': len(studies) + len(sponsor_studies),
              'epilepsy_query_records': len(studies), 'sponsor_eeg_query_records': len(sponsor_studies),
              'duplicate_records_between_queries': len(seen & source_seen),
              'duplicate_records_within_queries': query_duplicates,
              'unique_records': len(seen | source_seen), 'base_dropped': dict(base_drops),
              'base_kept': base_count, 'recruiting_branch_dropped': dict(active_drops),
              'recruiting_branch_kept': sum(map(len, active.values())),
              'recruiting_sponsors_screened': len(active),
              'eeg_branch_dropped': dict(eeg_drops), 'eeg_branch_kept': sum(map(len, eeg.values())),
              'paired_sponsors': len(sponsors), 'final_studies_kept': len(kept),
              'final_completed_eeg': sum(len(s['completed_eeg_trials']) for s in sponsors),
              'final_recruiting': sum(len(s['recruiting_trials']) for s in sponsors),
              'recruiting_studies_without_qualifying_eeg_history': sum(map(len, active.values())) - sum(len(s['recruiting_trials']) for s in sponsors),
              'random_sample_seed': 20261201,
              'random_kept_sample': random.Random(20261201).sample(sorted(kept, key=lambda x: x['nct_id']), min(10, len(kept)))}
    return sponsors, kept, audit, report


def main():
    manifest = json.loads((ROOT / 'data/raw/manifest.json').read_text())
    studies = []
    for page in manifest['pages']:
        data = gzip.decompress((ROOT / 'data/raw' / page['file']).read_bytes())
        assert hashlib.sha256(data).hexdigest() == page['sha256_uncompressed']
        studies.extend(json.loads(data)['studies'])
    supplement_manifest = json.loads((ROOT / 'data/raw/sponsor-eeg-manifest.json').read_text())
    sponsor_studies = []
    for page in supplement_manifest['pages']:
        body = gzip.decompress((ROOT / 'data/raw' / page['file']).read_bytes())
        assert hashlib.sha256(body).hexdigest() == page['sha256_uncompressed']
        sponsor_studies.extend(json.loads(body)['studies'])
    sponsors, kept, audit, report = analyse(studies, sponsor_studies)
    output = {'as_of': AS_OF.isoformat(), 'earliest_completion': RECENT.isoformat(),
              'earliest_recruiting_update': FRESH.isoformat(), 'sponsors': sponsors,
              'quality': report}
    (ROOT / 'data/analysis.json').write_text(json.dumps(output, indent=2) + '\n')
    (ROOT / 'data/quality-report.json').write_text(json.dumps(report, indent=2) + '\n')
    with (ROOT / 'data/screening-audit.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['nct_id', 'query', 'base', 'eeg', 'recruiting', 'final'], lineterminator='\n')
        w.writeheader(); w.writerows(audit)
    fields = ['sponsor_rank', 'sponsor', 'sponsor_score', 'nct_id', 'role', 'title', 'status', 'study_type', 'healthy_volunteers',
              'completion_date', 'completion_type', 'last_update', 'status_verified', 'phase',
              'conditions', 'interventions', 'minimum_age', 'maximum_age', 'enrolment',
              'enrolment_type', 'eeg_outcomes', 'countries', 'recruiting_countries',
              'recruiting_sites', 'results_posted', 'url']
    with (ROOT / 'cleaned-trials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        for row in sorted(kept, key=lambda x: (x['sponsor_rank'], x['role'], x['nct_id'])):
            w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in row.items()})
    # Keep unmodified source records for every retained row in the published repository.
    retained_map = {s['protocolSection']['identificationModule']['nctId']: s for s in studies + sponsor_studies if s.get('protocolSection', {}).get('identificationModule', {}).get('nctId') in {r['nct_id'] for r in kept}}
    retained = [retained_map[k] for k in sorted(retained_map)]
    (ROOT / 'data/retained-source-records.json').write_text(json.dumps(retained, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'random_kept_sample'}, indent=2))
    for sponsor in sponsors:
        print(sponsor['rank'], sponsor['name'], 'score', sponsor['score'],
              'EEG', [r['nct_id'] for r in sponsor['completed_eeg_trials']],
              'recruiting', [r['nct_id'] for r in sponsor['recruiting_trials']])
    print('Random retained sample (seed 20261201):')
    for row in report['random_kept_sample']:
        print(row['nct_id'], row['sponsor'], row['role'], row['url'])


if __name__ == '__main__':
    main()

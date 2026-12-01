import csv
import datetime as dt
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyse as a


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.scripts = []; self.headings = []; self.h1_count = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a': self.links.append(attrs)
        if tag == 'script': self.scripts.append(attrs)
        if tag == 'h1': self.h1_count += 1


class FilteringTests(unittest.TestCase):
    def test_missing_or_partial_dates_are_conservative(self):
        self.assertEqual(a.date_bounds(''), (None, None))
        self.assertEqual(a.date_bounds('2026-02'), (dt.date(2026, 2, 1), dt.date(2026, 2, 28)))
        self.assertEqual(a.date_bounds('2026-99'), (None, None))

    def test_eligibility_mention_does_not_qualify(self):
        p = {'eligibilityModule': {'eligibilityCriteria': 'Must have an EEG'},
             'outcomesModule': {'primaryOutcomes': [{'measure': 'Seizure frequency'}]}}
        self.assertEqual(a.qualified_outcomes(p), ([], []))

    def test_safety_only_eeg_is_excluded(self):
        p = {'outcomesModule': {'primaryOutcomes': [{'measure': 'Safety: EEG abnormalities'}]}}
        hits, safety = a.qualified_outcomes(p)
        self.assertEqual(len(hits), 0); self.assertEqual(len(safety), 1)

    def test_description_can_supply_eeg_evidence(self):
        p = {'outcomesModule': {'primaryOutcomes': [{'measure': 'Spectral power', 'description': 'Derived from quantitative EEG.'}]}}
        self.assertEqual(len(a.qualified_outcomes(p)[0]), 1)

    def test_no_fuzzy_company_merges(self):
        self.assertEqual(a.sponsor_key(' ACME, Inc. '), a.sponsor_key('acme inc'))
        self.assertNotEqual(a.sponsor_key('UCB Pharma SA'), a.sponsor_key('UCB Biopharma SRL'))

    def test_old_and_future_completions_excluded(self):
        p = {'statusModule': {'overallStatus': 'COMPLETED', 'completionDateStruct': {'date': '2021-11-30', 'type': 'ACTUAL'}}}
        self.assertIsNotNone(a.eeg_reason(p, [{'measure': 'EEG'}]))
        p['statusModule']['completionDateStruct']['date'] = '2026-12-02'
        self.assertIsNotNone(a.eeg_reason(p, [{'measure': 'EEG'}]))
        p['statusModule']['completionDateStruct']['date'] = '2021-12-01'
        self.assertIsNone(a.eeg_reason(p, [{'measure': 'EEG'}]))

    def test_recruiting_requires_a_live_site(self):
        p = {'statusModule': {'overallStatus': 'RECRUITING', 'lastUpdatePostDateStruct': {'date': '2026-11-01'},
                             'completionDateStruct': {'date': '2027-01'}}, 'contactsLocationsModule': {'locations': [{'status': 'COMPLETED'}]}}
        self.assertEqual(a.active_reason(p), 'no site explicitly recruiting')
        p['contactsLocationsModule']['locations'][0]['status'] = 'RECRUITING'
        self.assertIsNone(a.active_reason(p))


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/analysis.json').read_text())
        cls.sources = {s['protocolSection']['identificationModule']['nctId']: s for s in json.loads((ROOT / 'data/retained-source-records.json').read_text())}
        with (ROOT / 'cleaned-trials.csv').open(encoding='utf-8-sig') as source:
            cls.csv = list(csv.DictReader(source))
        cls.html = (ROOT / 'index.html').read_text()
        cls.page = Page(); cls.page.feed(cls.html)

    def test_all_exported_rows_trace_back_to_source(self):
        self.assertEqual(len(self.csv), 11)
        self.assertEqual(len({r['nct_id'] for r in self.csv}), len(self.csv))
        self.assertEqual(set(self.sources), {r['nct_id'] for r in self.csv})
        for row in self.csv:
            p = self.sources[row['nct_id']]['protocolSection']
            self.assertEqual(row['sponsor'], p['sponsorCollaboratorsModule']['leadSponsor']['name'])
            self.assertEqual(row['status'], p['statusModule']['overallStatus'])
            self.assertIn(row['nct_id'], self.html)
            if row['role'] == 'recruiting':
                self.assertIsNone(a.basic_reason(p)); self.assertIsNone(a.active_reason(p))
            else:
                hits, _ = a.qualified_outcomes(p)
                self.assertIsNone(a.eeg_reason(p, hits))
                self.assertEqual(json.loads(row['eeg_outcomes']), hits)

    def test_counts_reconcile_across_screens(self):
        q = self.data['quality']
        self.assertEqual(q['pulled'] - q['duplicate_records_between_queries'] - q['duplicate_records_within_queries'], q['unique_records'])
        self.assertEqual(sum(q['base_dropped'].values()) + q['base_kept'], q['epilepsy_query_records'])
        self.assertEqual(sum(q['recruiting_branch_dropped'].values()) + q['recruiting_branch_kept'], q['base_kept'])
        self.assertEqual(sum(q['eeg_branch_dropped'].values()) + q['eeg_branch_kept'], q['sponsor_eeg_query_records'])
        self.assertEqual(q['final_completed_eeg'] + q['final_recruiting'], len(self.csv))
        self.assertEqual(len(q['random_kept_sample']), 10)
        self.assertEqual(len({r['nct_id'] for r in q['random_kept_sample']}), 10)

    def test_every_sponsor_has_distinct_evidence_and_live_trial(self):
        self.assertEqual(len(self.data['sponsors']), 4)
        for s in self.data['sponsors']:
            old = {r['nct_id'] for r in s['completed_eeg_trials']}
            live = {r['nct_id'] for r in s['recruiting_trials']}
            self.assertTrue(old); self.assertTrue(live); self.assertFalse(old & live)

    def test_snapshot_population_and_results_claims(self):
        old = [r for s in self.data['sponsors'] for r in s['completed_eeg_trials']]
        self.assertEqual(sum(r['healthy_volunteers'] is True for r in old), 2)
        self.assertEqual(sum(r['results_posted'] for r in old), 1)
        self.assertEqual(sum(r['study_type'] == 'OBSERVATIONAL' for r in old), 2)

    def test_page_is_static_and_only_csv_is_a_download(self):
        self.assertEqual(self.page.h1_count, 1)
        self.assertFalse(self.page.scripts)
        downloads = [x['href'] for x in self.page.links if 'download' in x]
        self.assertEqual(downloads, ['cleaned-trials.csv'])
        self.assertNotIn('localStorage', self.html)
        self.assertNotIn('Loading', self.html)

    def test_displayed_counts_match_this_snapshot(self):
        q = self.data['quality']
        self.assertIn(f'{q["unique_records"]:,} unique registry records', self.html)
        self.assertIn(f'The {q["final_studies_kept"]} retained study records', self.html)
        self.assertIn(f'{q["paired_sponsors"]} drug developers', self.html)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Render a readable, self-contained brief from the deterministic analysis."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'data/analysis.json').read_text())
Q = DATA['quality']


def esc(s):
    return html.escape(str(s))


def link(row):
    return f'<a href="{esc(row["url"])}">{esc(row["nct_id"])}</a>'


def age(row):
    low, high = row['minimum_age'], row['maximum_age']
    return (f'{low} and over' if high == 'Not reported' else f'{low} to {high}').replace('Years', 'years').replace('Year', 'year').replace('Day', 'day')


def population(row):
    healthy = row['healthy_volunteers']
    kind = 'Healthy volunteers accepted' if healthy is True else 'Patients; no healthy volunteers' if healthy is False else 'Healthy-volunteer status not reported'
    return f'{kind}; {age(row)}'


def describe_completed(row):
    return (f'{link(row)} — {esc("; ".join(row["conditions"]))}'
            f'<span class="sub">Completed {esc(row["completion_date"])} · '
            f'{esc(row["enrolment"] if row["enrolment"] is not None else "Not reported")} participants '
            f'({esc(row["enrolment_type"].lower())})</span>')


ranking = []
for sponsor in DATA['sponsors']:
    completed = ''.join('<li>' + describe_completed(r) + '</li>' for r in sponsor['completed_eeg_trials'])
    recruiting = ''.join('<li>' + link(r) + ' — ' + esc('; '.join(r['interventions'])) +
                         '<span class="sub">' + esc('; '.join(r['conditions'])) + '</span></li>'
                         for r in sponsor['recruiting_trials'])
    n = len(sponsor['completed_eeg_trials'])
    patient_n = sponsor['patient_eeg_studies']
    breakdown = f'{patient_n} patient EEG × 2 + {n - patient_n} other EEG + {len(sponsor["recruiting_trials"])} recruiting'
    ranking.append(f'''<tr><th scope="row" data-label="Sponsor"><span class="rank">{sponsor['rank']}.</span> {esc(sponsor['name'])}
      <span class="sub">Score {sponsor['score']}<br>{esc(breakdown)}</span></th>
      <td data-label="Completed EEG studies"><ul class="records">{completed}</ul></td>
      <td data-label="Recruiting epilepsy trials"><ul class="records">{recruiting}</ul></td></tr>''')

rows = []
for sponsor in DATA['sponsors']:
    for r in sponsor['completed_eeg_trials'] + sponsor['recruiting_trials']:
        if r['role'] == 'completed_eeg':
            outcome = r['eeg_outcomes'][0]
            evidence = esc(outcome['measure'])
            # Some titles do not name EEG: include the matching description as evidence.
            import re
            if not re.search(r'\b(q?eeg|veeg|electroencephal\w*|photoparoxysmal)\b', outcome['measure'], re.I):
                evidence += '<span class="sub">' + esc(outcome['description']) + '</span>'
            timing = f'Completed {esc(r["completion_date"])}<br>Updated {esc(r["last_update"])}'
            cohort = 'Observational cohort' if r['study_type'] == 'OBSERVATIONAL' else 'Interventional study'
            role = f'Completed EEG study<br><span class="sub">{cohort}; results {"posted" if r["results_posted"] else "not posted"} in registry</span>'
        else:
            evidence = esc('; '.join(r['interventions']))
            evidence += '<span class="sub">' + esc('; '.join(r['conditions'])) + '</span>'
            timing = f'Updated {esc(r["last_update"])}<br>Expected end {esc(r["completion_date"])}'
            role = 'Recruiting epilepsy trial<br><span class="sub">' + str(r['recruiting_sites']) + ' recruiting sites; ' + esc(r['phase'].replace('PHASE', 'Phase ')) + '</span>'
        rows.append(f'''<tr><th scope="row" data-label="Source">{link(r)}<span class="sub">{esc(sponsor['name'])}</span></th>
          <td data-label="Role / population">{role}<span class="sub">{esc(population(r))}<br>
          {esc(r['enrolment'] if r['enrolment'] is not None else 'Not reported')} participants ({esc(r['enrolment_type'].lower())})</span></td>
          <td data-label="Registered EEG outcome / current treatment">{evidence}</td>
          <td data-label="Dates">{timing}</td></tr>''')

page = '''<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>4 drug developers with EEG studies and recruiting epilepsy trials | Rounak Das</title>
<meta name="description" content="Prepared for Neuronostics: 3,121 unique public trial records screened to 4 sponsors, 6 completed EEG studies and 5 recruiting epilepsy trials. Sources, ranking and cleaned data included.">
<meta property="og:title" content="4 drug developers with completed EEG studies and recruiting epilepsy trials">
<meta property="og:description" content="A sourced research brief for Neuronostics by Rounak Das. 6 completed EEG studies linked to 5 recruiting epilepsy trials, with populations and limitations made explicit.">
<meta property="og:type" content="article"><meta property="og:url" content="https://rounakdas07.github.io/eeg-partners/">
<style>
:root{color-scheme:light;--ink:#202124;--muted:#555b62;--accent:#244f67;--line:#d6dade}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font-family:Arial,Helvetica,sans-serif;font-size:17px;line-height:1.65}
main{max-width:1192px;margin:0 auto;padding:56px 40px 72px}header{border-top:4px solid var(--accent);padding-top:22px}
.byline{font-size:15px;color:var(--muted);margin:0 0 16px}h1{font-size:clamp(2rem,3.5vw,2.8rem);line-height:1.16;letter-spacing:-.035em;font-weight:650;max-width:980px;margin:0 0 24px}
h2{font-size:1.45rem;line-height:1.3;letter-spacing:-.02em;margin:40px 0 15px}h3{font-size:1.05rem;margin:24px 0 8px}
p{margin:0 0 16px}.summary{font-size:1.15rem;line-height:1.7;max-width:960px}.context{font-size:15px;color:var(--muted);max-width:950px}
a{color:var(--accent);text-decoration-thickness:1px;text-underline-offset:3px}a:hover{text-decoration-thickness:2px}a:focus-visible{outline:2px solid var(--accent);outline-offset:4px}
table{border-collapse:collapse;width:100%;margin:16px 0 24px;text-align:left;font-size:15px;line-height:1.55;table-layout:fixed}caption{text-align:left;color:var(--muted);font-size:15px;padding-bottom:10px}
thead{border-top:2px solid var(--ink);border-bottom:1px solid var(--ink)}th,td{vertical-align:top;padding:15px 16px 15px 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
thead th{font-size:14px;font-weight:600}tbody th{font-weight:600}.rank{color:var(--muted);font-weight:400}.sub{display:block;font-size:14px;font-weight:400;color:var(--muted);margin-top:6px}
.records{list-style:none;margin:0;padding:0}.records li+li{margin-top:16px}.shortlist th:first-child{width:22%}.shortlist th:nth-child(2){width:45%}.shortlist th:nth-child(3){width:33%}
.study-table th:first-child{width:18%}.study-table th:nth-child(2){width:25%}.study-table th:nth-child(3){width:41%}.study-table th:nth-child(4){width:16%}
.actions{padding-left:24px;max-width:1000px}.actions li{padding-left:6px;margin:0 0 12px}.note{border-left:3px solid var(--accent);padding-left:17px;margin:24px 0;font-size:15px;max-width:1000px}
.method{max-width:930px}.method ul{padding-left:22px}.method li{margin-bottom:8px}.audit th:first-child{width:76%}.audit td{font-variant-numeric:tabular-nums;text-align:right}.audit th{font-weight:400}
footer{border-top:1px solid var(--line);margin-top:40px;padding-top:20px;max-width:930px;font-size:15px}.download{display:inline-block;margin-top:6px;font-weight:600}
@media(max-width:720px){body{font-size:16px}main{padding:28px 20px 44px}.summary{font-size:1.05rem}h1{font-size:2rem}h2{margin-top:30px}.shortlist thead,.study-table thead{display:none}.shortlist,.shortlist tbody,.shortlist tr,.shortlist th,.shortlist td,.study-table,.study-table tbody,.study-table tr,.study-table th,.study-table td{display:block;width:100%!important}.shortlist tr,.study-table tr{border-top:2px solid var(--ink);padding:10px 0 18px;margin-top:18px}.shortlist td,.study-table td{border-bottom:0;padding:8px 0}.shortlist tbody th,.study-table tbody th{border:0;padding:4px 0 12px;font-size:17px}.shortlist td::before,.study-table td::before{content:attr(data-label);display:block;font-size:13px;font-weight:600;color:var(--muted);margin-bottom:6px}.audit{font-size:14px}.audit th,.audit td{padding:10px 4px 10px 0}.context{font-size:14px}}
@media print{main{padding:20px 0}body{font-size:11pt}a{color:#000}tr{break-inside:avoid}h2{break-after:avoid}.study-table{font-size:9pt}.sub{font-size:8pt}}
</style></head><body><main>
<header><p class="byline">Prepared for Neuronostics by Rounak Das · 1 December 2026</p>
<h1>4 drug developers with completed EEG studies and recruiting epilepsy trials</h1>
<p class="summary">Across <strong>3,121 unique registry records</strong>, four sponsors had both a recently completed study with a registered EEG outcome and a separate epilepsy drug trial recruiting at a named site. The screen links <strong>six completed EEG studies to five recruiting trials</strong>; two of the completed studies accepted healthy volunteers. Start with <strong>UCB</strong>, then <strong>Praxis</strong> and <strong>Ionis</strong>, using the specific study questions below. These are research leads: access to recordings, suitability for BioEP and a sponsor’s interest in collaboration still need confirmation.</p>
<p class="context">Why this question: Neuronostics’ <a href="https://www.neuronostics.com/news/neuronostics-has-raised-3m-in-new-investment/">June funding announcement</a> includes expansion into pharmaceutical research; its <a href="https://uk.linkedin.com/company/neuronostics">recent AES announcement</a> invites discussions about existing EEG data and treatment response.</p></header>
<h2>Where to start</h2>
<ol class="actions">
<li><strong>UCB:</strong> ask about access to the 55-participant Staccato alprazolam qEEG study; the same drug has a recruiting epilepsy trial. The EEG study used healthy adults, so confirm the intended research use.</li>
<li><strong>Praxis:</strong> explore its five-participant SCN2A at-home video-EEG cohort alongside the recruiting SCN2A elsunersen trial. Its small, paediatric sample makes this an exploratory discussion.</li>
<li><strong>Ionis:</strong> ask whether the 33-participant Lafora natural-history cohort has reusable recordings and linked clinical data. Its recruiting Dravet trial involves a different condition; transferability needs assessment.</li>
</ol>
<h2>Ranked sponsor shortlist</h2>
<table class="shortlist"><caption>Ranking uses the rule below. Each study identifier opens its public registry record.</caption>
<thead><tr><th scope="col">Sponsor / score</th><th scope="col">Completed studies with EEG outcomes</th><th scope="col">Separate recruiting epilepsy trials</th></tr></thead><tbody>__RANKING__</tbody></table>
<p class="note"><strong>What the match means:</strong> the link is the registered lead sponsor, not necessarily the same drug or patient group. A registered EEG outcome does not prove that raw recordings are available, reusable or compatible with BioEP.</p>
<h2>The 11 retained study records</h2>
<table class="study-table"><caption>One row per unique study. EEG wording is reproduced from the registry; the CSV retains every matched outcome.</caption>
<thead><tr><th scope="col">Source / sponsor</th><th scope="col">Role / population</th><th scope="col">Registered EEG outcome / current treatment</th><th scope="col">Dates</th></tr></thead><tbody>__ROWS__</tbody></table>
<section class="method" aria-labelledby="method"><h2 id="method">Method and limitations</h2>
<p><strong>Source and date.</strong> Public <a href="https://clinicaltrials.gov/data-api/about-api">ClinicalTrials.gov API v2</a> records, pulled on 1 December 2026. This is a global sponsor screen; Neuronostics is the UK outreach target. All selection, matching, deduplication and scoring are scripted, without study-specific overrides.</p>
<h3>Recruiting-trial screen</h3><p>The condition query was <em>epilepsy OR epileptic OR seizures OR seizure</em>. Keep interventional studies with an explicit epilepsy/seizure-related condition, an industry lead sponsor, and a drug or biological intervention. Require status <em>Recruiting</em>, a posted update between 1 December 2025 and 1 December 2026, a study completion date that has not passed, and at least one site explicitly marked recruiting. Neuronostics’ own studies are excluded.</p>
<h3>Completed-EEG screen</h3><p>For the 17 qualifying sponsors, search their registered names with EEG, electroencephalography, electroencephalogram, electroencephalographic or photoparoxysmal. Keep completed studies with an actual completion date between 1 December 2021 and 1 December 2026, inclusive, and an EEG term in a primary, secondary or other outcome title or description. Exclude outcome titles mentioning adverse events, safety, tolerability or clinically significant abnormalities. Observational cohorts and healthy-volunteer studies are eligible and identified above; EEG mentioned only in entry criteria does not qualify.</p>
<h3>Joining and ranking</h3><p>Join by lead-sponsor name after standardising Unicode, case, spaces and punctuation; do not infer parent companies or manually merge aliases. Deduplicate by NCT identifier and require different identifiers for the completed and recruiting studies. Score = <strong>2 points per completed EEG study that does not accept healthy volunteers + 1 per other completed EEG study + 1 per recruiting epilepsy trial</strong>. Break ties by the most recent completed EEG study, then sponsor name. This is a transparent rule for reviewing leads, not a prediction of clinical suitability or commercial interest.</p>
<h3>Quality report</h3>
<table class="audit"><tbody>
<tr><th scope="row">Epilepsy-query records pulled</th><td>3,113</td></tr>
<tr><th scope="row">Dropped: not interventional / no explicit condition</th><td>917 / 392</td></tr>
<tr><th scope="row">Dropped: non-industry lead / no drug or biological</th><td>1,124 / 81</td></tr>
<tr><th scope="row">Drug-trial records kept before recruitment checks</th><td>599</td></tr>
<tr><th scope="row">Dropped: not recruiting / update older than 12 months</th><td>567 / 5</td></tr>
<tr><th scope="row">Recruiting trials / sponsors kept</th><td>27 / 17</td></tr>
<tr><th scope="row">Additional sponsor-EEG query records pulled</th><td>22</td></tr>
<tr><th scope="row">EEG-query exclusions: not completed / completion outside window</th><td>6 / 10</td></tr>
<tr><th scope="row">Duplicate records across the two queries</th><td>14</td></tr>
<tr><th scope="row">Total unique records screened</th><td>3,121</td></tr>
<tr><th scope="row">Recruiting trials with no qualifying completed EEG history at their sponsor</th><td>22</td></tr>
<tr><th scope="row">Final: unique studies / sponsors</th><td><strong>11 / 4</strong></td></tr>
</tbody></table>
<p>The <a href="https://github.com/rounakdas07/eeg-partners">repository</a> contains the retrieval and analysis scripts, source snapshots for retained records, a row-by-row screening audit and a reproducible random sample of 10 kept records (seed 20261201).</p>
<h3>Limits that affect interpretation</h3><ul>
<li>Registration describes planned measurements. “Completed” does not establish that every outcome was collected or reported. Only one of the six completed studies has summary results posted in this snapshot.</li>
<li>Recruitment statuses and site details can lag. The 12-month update filter reduces stale records but cannot confirm recruitment today. The report is a dated snapshot.</li>
<li>Four completed studies involve patients; two accepted healthy volunteers. Paediatric disease, sedation, seizure-counting and natural-history recordings cannot automatically be treated as suitable evidence for adult diagnostic or treatment-response use.</li>
<li>Sponsor matching can miss acquisitions, spelling variants and collaborating companies. Trial-level protocol fields can omit exploratory EEG outcomes. Absence from this shortlist is not evidence that a company lacks EEG data.</li>
<li>Registry enrolment is not the number of usable EEGs. Studies can include overlapping participants; counts must not be added as unique people. Raw-data access, consent, recording format and treatment-response metadata require sponsor confirmation.</li>
</ul></section>
<footer><p>I’m Rounak Das, a second-year medical student at Nottingham, a published co-author on NHS cancer-data research and AI Research Lead Intern at OncoFlow AI. I built this independent brief to help Neuronostics find specific research conversations worth investigating.</p>
<a class="download" href="cleaned-trials.csv" download>Download the cleaned CSV · 11 study records</a></footer>
</main></body></html>
'''.replace('__RANKING__', ''.join(ranking)).replace('__ROWS__', ''.join(rows))
(ROOT / 'index.html').write_text(page, encoding='utf-8')

lines = ['# Quality report — Neuronostics EEG partner brief', '', 'Snapshot: 1 December 2026.', '',
         '## Counts', '', '```json', json.dumps({k: v for k, v in Q.items() if k != 'random_kept_sample'}, indent=2), '```', '',
         'The two query screens overlap by 14 records. Branch exclusions are sequential within each query; do not add them as mutually exclusive exclusions across both queries.', '',
         '## Ten randomly sampled kept rows', '',
         'Fixed seed: 20261201. Sampled without replacement from the 11 retained studies.', '',
         '| NCT record | Sponsor | Role | Completion | Latest update | Population |',
         '|---|---|---|---|---|---|']
for r in Q['random_kept_sample']:
    lines.append(f'| [{r["nct_id"]}]({r["url"]}) | {r["sponsor"]} | {r["role"]} | {r["completion_date"]} | {r["last_update"]} | {population(r)} |')
(ROOT / 'QUALITY_REPORT.md').write_text('\n'.join(lines) + '\n')
print(f'Rendered {len(page.encode())} HTML bytes; {len(rows)} study rows; {len(ranking)} ranked sponsors.')

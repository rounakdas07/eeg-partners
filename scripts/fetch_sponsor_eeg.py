#!/usr/bin/env python3
"""Check other indications and healthy-volunteer studies of qualifying sponsors."""
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request
from analyse import basic_reason, active_reason

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://clinicaltrials.gov/api/v2/studies'


def main():
    manifest = json.loads((ROOT / 'data/raw/manifest.json').read_text())
    studies = []
    for page in manifest['pages']:
        studies.extend(json.loads(gzip.decompress((ROOT / 'data/raw' / page['file']).read_bytes()))['studies'])
    sponsors = sorted({s['protocolSection']['sponsorCollaboratorsModule']['leadSponsor']['name']
                       for s in studies if not basic_reason(s['protocolSection']) and not active_reason(s['protocolSection'])})
    query = ('AREA[LeadSponsorName](' + ' OR '.join('"' + s + '"' for s in sponsors)
             + ') AND (EEG OR electroencephalography OR electroencephalogram OR electroencephalographic OR photoparoxysmal)')
    pages, token = [], None
    while True:
        params = {'query.term': query, 'pageSize': 1000, 'format': 'json', 'countTotal': 'true'}
        if token:
            params['pageToken'] = token
        url = BASE + '?' + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=60) as response:
            body = response.read()
        data = json.loads(body)
        name = f'sponsor-eeg-{len(pages)+1:03d}.json.gz'
        (ROOT / 'data/raw' / name).write_bytes(gzip.compress(body, mtime=0))
        pages.append({'file': name, 'url': url, 'records': len(data['studies']),
                      'sha256_uncompressed': hashlib.sha256(body).hexdigest()})
        token = data.get('nextPageToken')
        if not token:
            break
    result = {'as_of': manifest['as_of'], 'retrieved_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'query': query, 'sponsors_from_recruiting_screen': sponsors,
              'reported_total': data['totalCount'], 'pages': pages}
    (ROOT / 'data/raw/sponsor-eeg-manifest.json').write_text(json.dumps(result, indent=2)+'\n')
    print(f'Downloaded {sum(p["records"] for p in pages)} sponsor EEG records from {len(sponsors)} sponsors')


if __name__ == '__main__':
    main()

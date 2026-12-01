#!/usr/bin/env python3
"""Download the complete public registry query, preserving every API page."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import time
import urllib.parse
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
QUERY = 'epilepsy OR epileptic OR seizures OR seizure'
BASE = 'https://clinicaltrials.gov/api/v2/studies'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--as-of', default='2026-12-01')
    args = parser.parse_args()
    raw = ROOT / 'data' / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    token = None
    pages = []
    page = 0
    total = None
    while True:
        page += 1
        params = {'query.cond': QUERY, 'format': 'json', 'pageSize': 1000,
                  'countTotal': 'true'}
        if token:
            params['pageToken'] = token
        url = BASE + '?' + urllib.parse.urlencode(params)
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'RounakDas-ResearchBrief/1.0'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    body = response.read()
                data = json.loads(body)
                break
            except urllib.error.HTTPError as exc:
                if 400 <= exc.code < 500 and exc.code != 429:
                    raise RuntimeError(exc.read().decode()[:1000]) from exc
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        name = f'page-{page:03d}.json.gz'
        (raw / name).write_bytes(gzip.compress(body, mtime=0))
        pages.append({'file': name, 'url': url, 'records': len(data['studies']),
                      'sha256_uncompressed': hashlib.sha256(body).hexdigest()})
        if total is None:
            total = data['totalCount']
        print(f'Page {page}: {len(data["studies"])} records', flush=True)
        token = data.get('nextPageToken')
        if not token:
            break
    manifest = {'as_of': args.as_of, 'retrieved_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'source': BASE, 'query': QUERY, 'reported_total_first_page': total,
                'downloaded_records': sum(p['records'] for p in pages), 'pages': pages}
    (raw / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'pages'}, indent=2))


if __name__ == '__main__':
    main()

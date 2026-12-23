import json
import os
import subprocess
import time
import urllib.request as http
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit, unquote

host = Path('CNAME').read_text().strip()
base = 'https://' + host + '/'
key = '0680af050ace4436ab0646dcc2941df7'
before = os.getenv('BEFORE')

def urls(xml):
    result = set()
    for loc in ET.fromstring(xml).iterfind('.//{*}loc'):
        url = loc.text.strip()
        if not url.startswith(base) or '#' in url:
            raise ValueError(url)
        result.add(url)
    return result

current = urls(Path('sitemap.xml').read_bytes())
selected = current
if before:
    old = urls(subprocess.check_output(['git', 'show', before + ':sitemap.xml']))
    changes = subprocess.check_output(['git', 'diff', '--name-only', '-z', before, 'HEAD']).decode().split(chr(0))
    selected = old ^ current
    for url in current:
        path = unquote(urlsplit(url).path[1:])
        if (path + 'index.html' if url.endswith('/') else path) in changes:
            selected.add(url)
    if 'data/lecturas.json' in changes and base in current:
        selected.add(base)

if not selected:
    print('No changed sitemap pages')
    raise SystemExit
if os.getenv('DRY_RUN'):
    print(sorted(selected))
    raise SystemExit
if before:
    # Let GitHub Pages publish before notifying search engines.
    time.sleep(120)
location = base + key + '.txt'
with http.urlopen(location, timeout=30) as response:
    if response.read().decode().strip() != key:
        raise ValueError('Key mismatch')
payload = dict(host=host, key=key, keyLocation=location, urlList=sorted(selected))
request = http.Request('https://api.indexnow.org/indexnow', json.dumps(payload).encode(),
                       {'Content-Type': 'application/json; charset=utf-8'})
with http.urlopen(request, timeout=45) as response:
    print(host, response.status, len(selected), sorted(selected))


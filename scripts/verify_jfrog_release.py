#!/usr/bin/env python3
"""Static, fail-closed JFrog settings gate. Never prints secret values."""
from pathlib import Path
from urllib.parse import urlsplit
import os
import re
import sys

root = Path(__file__).resolve().parent.parent
conf = root / '.env'
if not conf.is_file():
    sys.exit('FAIL: .env missing; copy .env.example to .env and configure it')
settings = {}
for raw in conf.read_text().splitlines():
    raw = raw.strip()
    if not raw or raw.startswith('#') or '=' not in raw:
        continue
    k, v = raw.split('=', 1)
    settings[k.strip()] = v.strip().strip("\"'")

required = [
    ln.split('=', 1)[0]
    for ln in (root / '.env.example').read_text().splitlines()
    if ln.startswith('JFROG_') and '=' in ln
]
problems = []
for k in required:
    v = settings.get(k, '')
    if not v or any(t in v.upper() for t in ('REPLACE_WITH', 'CHANGE_ME', 'YOUR_JFROG')):
        problems.append(f'{k}: not configured')
        continue
    if k.endswith(('INDEX_URL','REGISTRY_URL')):
        p = urlsplit(v)
        if (p.scheme != 'https' or not p.hostname or p.username or p.password
                or p.query or p.fragment or not any(x in p.hostname for x in ('artifactory','jfrog'))):
            problems.append(f'{k}: URL is not a credential-free HTTPS JFrog URL')
    elif ('/' not in v or not any(x in v.split('/', 1)[0] for x in ('artifactory','jfrog'))
          or '://' in v or '@' in v or ' ' in v):
        problems.append(f'{k}: expected an image from a private JFrog Docker registry')

if len(required) != 21:
    problems.append(f'Unexpected JFrog key count: {len(required)}')

if problems:
    print('JFROG CONFIG: BLOCKED')
    for problem in problems:
        print(' -', problem)
    sys.exit(2)
print(f'PASS: {len(required)} JFrog variables statically configured')
print('NOT YET VERIFIED: registry access, artifact availability, uv/npm downloads, Jenkins/ClearML runtime')

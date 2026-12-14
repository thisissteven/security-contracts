import json, glob, os, re, sys
from collections import Counter

base = os.path.dirname(os.path.abspath(__file__))
p4 = os.path.join(base, '..', 'phase4')
files = sorted(glob.glob(os.path.join(p4, 'repo_*.json'))) + sorted(glob.glob(os.path.join(p4, 'q_*.json')))

items = {}
for f in files:
    try:
        d = json.load(open(f, encoding='utf-16'))
    except Exception as e:
        print('ERR', f, e, file=sys.stderr)
        continue
    for it in d.get('items', []):
        u = it.get('html_url')
        if u and u not in items:
            items[u] = it

print('files', len(files))
print('unique', len(items))
print('state', Counter(i.get('state') for i in items.values()))
print('type', Counter('pr' if 'pull_request' in i else 'issue' for i in items.values()))
print('repos', len(set(i.get('repository_url') for i in items.values())))

out = os.path.join(base, 'remaining_index.jsonl')
with open(out, 'w', encoding='utf-8') as fh:
    for u, it in items.items():
        rec = {
            'url': u,
            'repo': (it.get('repository_url') or '').split('/repos/')[-1],
            'number': it.get('number'),
            'type': 'pr' if 'pull_request' in it else 'issue',
            'state': it.get('state'),
            'title': it.get('title'),
            'created': it.get('created_at'),
            'closed': it.get('closed_at'),
            'labels': [l.get('name') for l in it.get('labels', [])],
            'body': it.get('body') or '',
            'comments': it.get('comments'),
        }
        fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
print('wrote', out)

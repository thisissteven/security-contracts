import json

d = json.load(open('aider_records.json', encoding='utf-8'))
for k, v in sorted(d.items(), key=lambda x: int(x[0])):
    iss = v.get('issue', {})
    pr = v.get('pr') or {}
    files = v.get('files') or []
    if isinstance(files, dict):
        files = []
    tf = [f['filename'] for f in files if 'test' in f['filename'].lower()]
    merged = pr.get('merged')
    kind = 'PR' if iss.get('pull_request') else 'iss'
    title = (iss.get('title') or '')[:95]
    print(f"{k}\t{iss.get('state')}\t{kind}\tmerged={merged}\tfiles={len(files)}\ttests={len(tf)}\t{title}")
    for t in tf:
        print('      TEST', t)

import json, os, re
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'pr_details.json'),encoding='utf-8'))
for key,p in d.items():
    print('\n==',key)
    if p.get('error'):
        print(' ERROR',p['error']); continue
    pr=p.get('pull_request') or {}
    print(' title:',p.get('title'))
    print(' state:',p.get('state'),'merged_at:',pr.get('merged_at'),'merge_sha:',pr.get('merge_commit_sha'))
    print(' files:',p.get('changed_files'),'add:',p.get('additions'),'del:',p.get('deletions'))
    body=(p.get('body') or '')
    low=body.lower()
    tests=[ln.strip() for ln in body.splitlines() if re.search(r'test|regression|repro', ln, re.I)]
    print(' test lines:',len(tests))
    for t in tests[:8]:
        print('   -',t[:200])

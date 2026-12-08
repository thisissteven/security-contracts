import json, os, sys
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'aider_records.json'),encoding='utf-8'))
for n in sys.argv[1:]:
    v=d[n]
    iss=v.get('issue',{})
    pr=v.get('pr') or {}
    files=v.get('files') or []
    if isinstance(files,dict): files=[]
    tf=[f['filename'] for f in files if 'test' in f['filename'].lower()]
    print(f"\n\n===== #{n} [{iss.get('state')}] PR={iss.get('pull_request') is not None} merged={pr.get('merged')} base={pr.get('base',{}).get('sha','')[:10] if isinstance(pr.get('base'),dict) else ''} head={pr.get('head',{}).get('sha','')[:10] if isinstance(pr.get('head'),dict) else ''}\nTITLE: {iss.get('title')}\nURL: {iss.get('html_url')}\nFILES: {[f['filename'] for f in files]}\nTESTS: {tf}\n\n{(iss.get('body') or '').strip()[:7000]}")
    for c in (v.get('comments') or [])[:10]:
        print(f"\n--- {c.get('user',{}).get('login')}\n{(c.get('body') or '').strip()[:2000]}")

import json, os, sys
base=os.path.dirname(os.path.abspath(__file__))
files=['opencode_records.json','opencode_extra_records.json']
allr={}
for fn in files:
    d=json.load(open(os.path.join(base,fn),encoding='utf-8'))
    allr.update(d)
for n in sys.argv[1:]:
    v=allr[n]
    iss=v.get('issue',{})
    pr=v.get('pr') or {}
    files_=v.get('files') or []
    if isinstance(files_,dict): files_=[]
    tf=[f['filename'] for f in files_ if 'test' in f['filename'].lower() or 'spec' in f['filename'].lower()]
    print(f"\n\n===== #{n} [{iss.get('state')}] PR={iss.get('pull_request') is not None} merged={pr.get('merged')}\nTITLE: {iss.get('title')}\nURL: {iss.get('html_url')}\nTESTS: {tf}\n\n{(iss.get('body') or '').strip()[:7000]}")
    for c in (v.get('comments') or [])[:12]:
        print(f"\n--- {c.get('user',{}).get('login')}\n{(c.get('body') or '').strip()[:2500]}")

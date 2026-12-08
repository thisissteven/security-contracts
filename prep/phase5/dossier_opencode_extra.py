import json, os, sys
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'opencode_extra_records.json'),encoding='utf-8'))
out=[]
for k in sorted(d,key=int):
    v=d[k]
    iss=v.get('issue',{})
    pr=v.get('pr') or {}
    files=v.get('files') or []
    if isinstance(files,dict): files=[]
    tf=[f['filename'] for f in files if 'test' in f['filename'].lower() or 'spec' in f['filename'].lower()]
    body=(iss.get('body') or '').strip()
    out.append(f"\n\n===== #{k} [{iss.get('state')}] PR={iss.get('pull_request') is not None} merged={pr.get('merged')} files={len(files)} tests={len(tf)}\nTITLE: {iss.get('title')}\nURL: {iss.get('html_url')}\n\nBODY:\n{body[:6000]}\n\nTESTS: {tf[:20]}\n")
    cs=v.get('comments') or []
    for c in cs[:8]:
        cb=(c.get('body') or '').strip()
        out.append(f"--- comment {c.get('user',{}).get('login')} {c.get('created_at')}\n{cb[:1800]}\n")
open(os.path.join(base,'opencode_extra_dossier.txt'),'w',encoding='utf-8').write('\n'.join(out))
print('wrote',len(d))

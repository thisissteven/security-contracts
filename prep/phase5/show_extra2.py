import json, os, sys
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'opencode_extra2_records.json'),encoding='utf-8'))
for k in sorted(d,key=int):
    v=d[k]; iss=v.get('issue',{})
    print(f"\n\n===== #{k} [{iss.get('state')}] {iss.get('title')}\nURL: {iss.get('html_url')}\n\n{(iss.get('body') or '').strip()[:5000]}")
    for c in (v.get('comments') or [])[:8]:
        print(f"\n--- {c.get('user',{}).get('login')}\n{(c.get('body') or '').strip()[:1600]}")

import json, os
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'opencode_records.json'),encoding='utf-8'))
out=[]
for k in sorted(d,key=int):
    v=d[k]
    iss=v.get('issue',{})
    pr=v.get('pr') or {}
    body=(iss.get('body') or '').strip()
    out.append(f"\n\n===== #{k} [{iss.get('state')}] {iss.get('title')}\nURL: {iss.get('html_url')}\nComments: {iss.get('comments')}\nPR: {iss.get('pull_request') is not None}\n\n{body[:6500]}\n")
    cs=v.get('comments') or []
    for c in cs[:10]:
        cb=(c.get('body') or '').strip()
        out.append(f"--- comment {c.get('user',{}).get('login')} {c.get('created_at')}\n{cb[:2500]}\n")
open(os.path.join(base,'opencode_dossier.txt'),'w',encoding='utf-8').write('\n'.join(out))
print('wrote',len(d))

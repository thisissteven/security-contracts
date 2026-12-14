import json, os, re
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'extra_details.json'),encoding='utf-8'))
for k,v in d.items():
    print('\n==',k)
    if isinstance(v,dict) and v.get('error'):
        print(' ERROR',v['error']); continue
    if isinstance(v,list):
        for f in v[:20]:
            print(' file:',f.get('filename'),'status:',f.get('status'),'add:',f.get('additions'),'del:',f.get('deletions'))
        continue
    print(' title:',v.get('title'))
    pr=v.get('pull_request') or {}
    print(' state:',v.get('state'),'merged:',pr.get('merged_at'))
    print(' body:',(v.get('body') or '')[:1200].replace('\n',' | '))

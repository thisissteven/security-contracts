import json, os, re
base=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(base,'timelines.json'),encoding='utf-8'))
for key,evs in d.items():
    print('\n==',key)
    if isinstance(evs,dict):
        print(' ERROR',evs); continue
    for e in evs:
        typ=e.get('event')
        if typ in ('cross-referenced','referenced','closed','merged','committed','connected','mentioned'):
            src=e.get('source') or {}
            issue=src.get('issue') or {}
            pr=issue.get('pull_request') or {}
            if typ=='committed':
                print(' committed',e.get('sha','')[:10],(e.get('message') or '')[:100].replace('\n',' '))
            elif issue:
                print(f" {typ}: {issue.get('html_url')} [{issue.get('state')}] {(issue.get('title') or '')[:110]} merged={pr.get('merged_at')}")
            elif typ=='closed':
                print(' closed by',e.get('commit_id'),e.get('created_at'))
            elif typ=='mentioned':
                print(' mentioned',e.get('commit_id'))

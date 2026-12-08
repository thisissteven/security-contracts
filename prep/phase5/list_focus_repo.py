import json, collections

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
for repo in ['Aider-AI/aider', 'anomalyco/opencode']:
    sub = [r for r in recs if r.get('repo') == repo]
    print('\n###', repo, 'records', len(sub))
    print('types', collections.Counter(r.get('type') for r in sub))
    print('states', collections.Counter(r.get('state') for r in sub))
    for r in sub:
        print(f"{r.get('number')}\t{r.get('type')}\t{r.get('state')}\t{r.get('title')}")

import json

d = json.load(open('opencode_records.json', encoding='utf-8'))
for k, v in sorted(d.items(), key=lambda x: int(x[0])):
    iss = v.get('issue', {})
    tl = v.get('timeline')
    if not isinstance(tl, list):
        tl = []
    refs = []
    closes = []
    for ev in tl:
        e = ev.get('event')
        if e == 'cross-referenced':
            src = ev.get('source', {}).get('issue', {})
            refs.append(f"{src.get('number')}{'PR' if src.get('pull_request') else ''}:{src.get('state')}:{(src.get('title') or '')[:60]}")
        elif e == 'closed':
            closes.append(str(ev.get('commit_id'))[:10])
        elif e == 'referenced':
            closes.append('ref:' + str(ev.get('commit_id'))[:10])
    kind = 'PR' if iss.get('pull_request') else 'iss'
    print(f"{k}\t{kind}\t{iss.get('state')}\t{iss.get('title','')[:70]}")
    if refs:
        print('   REFS', ' || '.join(refs[:8]))
    if closes:
        print('   CLOSE', ','.join(x for x in closes if x and x != 'None')[:200])

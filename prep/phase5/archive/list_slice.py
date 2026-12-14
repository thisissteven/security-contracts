import json, sys
start=int(sys.argv[1]); end=int(sys.argv[2])
rs=[json.loads(l) for l in open('remaining_scored.jsonl',encoding='utf-8')]
for r in rs[start:end]:
    print(f"{r['score']:>3} {r['type'][:3]} {r['state'][:6]:6} {r['repo']}#{r['number']}  {(r['title'] or '')[:125]}")

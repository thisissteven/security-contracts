import json, re

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
pat = re.compile(r'restore|rewind|undo|rollback|revert|checkpoint|snapshot|resume|session|history|compact|recover|import', re.I)
out = []
for r in recs:
    if r['type'] != 'pr':
        continue
    txt = (r['title'] or '') + ' ' + (r['body'] or '')[:500]
    if pat.search(txt):
        out.append(f"{r['repo']}#{r['number']} [{r['state']}] {(r['title'] or '')[:130]}")
open('pr_candidates.txt', 'w', encoding='utf-8').write('\n'.join(out))
print(len(out))
for line in out[:20]:
    print(line)

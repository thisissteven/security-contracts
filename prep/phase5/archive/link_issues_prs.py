import json, re, os
from collections import defaultdict

base = os.path.dirname(os.path.abspath(__file__))
recs = [json.loads(l) for l in open(os.path.join(base,'remaining_index.jsonl'), encoding='utf-8')]
by_key = {(r['repo'], r['number']): r for r in recs}

# map pr -> referenced issues
refs = defaultdict(set)
for r in recs:
    if r['type'] != 'pr':
        continue
    b = r['body'] or ''
    for m in re.finditer(r'(?:fix(?:e[sd])?|close[sd]?|resolve[sd]?)\s*:?\s*(?:https?://github\.com/[^/\s]+/[^/\s]+/(?:issues|pull)/)?#?(\d{1,6})', b, re.I):
        refs[(r['repo'], int(m.group(1)))].add((r['repo'], r['number'], r['state'], r['title']))

rec_terms = re.compile(r'revert|rewind|undo|rollback|restore|checkpoint|resume|snapshot|discard|reset|truncat|compact|session state|workspace state|history', re.I)
harm_terms = re.compile(r'delet|data loss|lost|corrupt|overwrit|wipe|disappear|orphan|destroy|untracked|gitignore|secret|outside|traversal|symlink|clobber|missing|drop', re.I)

rows=[]
for r in recs:
    if r['type']!='issue': continue
    txt=(r['title'] or '')+' '+(r['body'] or '')
    if not (rec_terms.search(txt) and harm_terms.search(txt)): continue
    linked = refs.get((r['repo'], r['number']), set())
    if linked:
        rows.append((r, sorted(linked)))
rows.sort(key=lambda x: (x[0]['repo'], x[0]['number']))
print('issues with linked PR in dataset:', len(rows))
for r,links in rows:
    print(f"\n{r['repo']}#{r['number']} [{r['state']}] {(r['title'] or '')[:120]}")
    for l in links:
        print(f"   -> PR #{l[1]} [{l[2]}] {l[3][:110]}")

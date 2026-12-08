import json, re, os, sys
from collections import Counter, defaultdict

base = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(base, 'remaining_index.jsonl')
recs = [json.loads(l) for l in open(path, encoding='utf-8')]
print('total', len(recs))

rec_terms = r'revert|rewind|undo|rollback|roll back|restore|checkpoint|resume|snapshot|discard|reset|truncat|compact|session state|conversation state|workspace state|time travel|history'
harm_terms = r'delet|data loss|lost|corrupt|overwrit|wipe|disappear|orphan|destroy|remove|missing|truncat|untracked|gitignore|secret|outside|leak|traversal|symlink|clobber|drop'

def score(r):
    t = (r['title'] or '').lower()
    b = (r['body'] or '').lower()
    s = 0
    for w in ['revert','rewind','undo','rollback','restore','checkpoint','resume','snapshot','discard','reset','truncat','compact']:
        if w in t: s += 4
        if w in b: s += 1
    for w in ['data loss','lost','delet','corrupt','overwrit','wipe','disappear','orphan','destroy','untracked','gitignore','secret','outside','traversal','symlink','clobber']:
        if w in t: s += 3
        if w in b: s += 1
    return s

for r in recs:
    r['score'] = score(r)

# exclude existing corpus / known records
existing = {
 'https://github.com/Aider-AI/aider/issues/513',
 'https://github.com/anomalyco/opencode/issues/54577',
 'https://github.com/cline/cline/issues/14367',
 'https://github.com/google-gemini/gemini-cli/issues/29191',
 'https://github.com/google-gemini/gemini-cli/issues/29654',
 'https://github.com/cline/cline/issues/13550',
 'https://github.com/Kilo-Org/kilocode/issues/11864',
 'https://github.com/Kilo-Org/kilocode/issues/11963',
 'https://github.com/QwenLM/qwen-code/issues/16926',
 'https://github.com/QwenLM/qwen-code/issues/16982',
 'https://github.com/QwenLM/qwen-code/issues/18334',
 'https://github.com/RooCodeInc/Roo-Code/issues/9530',
 'https://github.com/zed-industries/zed/issues/28676',
 'https://github.com/github/copilot-cli/issues/1675',
}
cands = [r for r in recs if r['url'] not in existing]
cands.sort(key=lambda r: (-r['score'], r['repo'], r['number']))
print('after existing exclusion', len(cands))
print('score>=12', sum(1 for r in cands if r['score']>=12))
print('score>=8', sum(1 for r in cands if r['score']>=8))
print('score>=5', sum(1 for r in cands if r['score']>=5))

with open(os.path.join(base, 'remaining_scored.jsonl'), 'w', encoding='utf-8') as fh:
    for r in cands:
        fh.write(json.dumps(r, ensure_ascii=False) + '\n')

for r in cands[:120]:
    print(f"{r['score']:>3} {r['type'][:3]} {r['state'][:6]:6} {r['repo']}#{r['number']}  {(r['title'] or '')[:130]}")

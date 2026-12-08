import json, subprocess, time, urllib.parse, urllib.request, urllib.error

TOKEN = subprocess.check_output(['gh', 'auth', 'token'], text=True).strip()

def search(q, per_page=100):
    url = 'https://api.github.com/search/issues?' + urllib.parse.urlencode({
        'q': q, 'per_page': per_page, 'sort': 'updated', 'order': 'desc'
    })
    req = urllib.request.Request(url, headers={
        'Authorization': 'Bearer ' + TOKEN,
        'User-Agent': 'thesis-screen',
        'Accept': 'application/vnd.github+json',
    })
    try:
        with urllib.request.urlopen(req, timeout=40) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, q, e.read()[:200])
        return {'items': [], 'total_count': 0}

queries = [
    'repo:Aider-AI/aider is:pr is:merged undo',
    'repo:Aider-AI/aider is:pr is:merged rollback',
    'repo:Aider-AI/aider is:pr is:merged revert',
    'repo:Aider-AI/aider is:pr is:merged restore',
    'repo:Aider-AI/aider is:pr is:merged "chat history"',
    'repo:Aider-AI/aider is:pr is:merged summarization',
    'repo:Aider-AI/aider is:pr is:merged "auto-commit"',
    'repo:Aider-AI/aider is:pr is:merged "no-auto-commits"',
    'repo:Aider-AI/aider is:pr is:merged commit',
    'repo:Aider-AI/aider is:pr is:merged dirty',
    'repo:Aider-AI/aider is:pr is:merged "data loss"',
    'repo:Aider-AI/aider is:pr is:merged lost',
    'repo:Aider-AI/aider is:pr is:merged "pre-commit"',
    'repo:Aider-AI/aider is:pr is:merged "no-verify"',
    'repo:Aider-AI/aider is:pr is:merged "git index"',
    'repo:Aider-AI/aider is:pr is:merged corrupt',
    'repo:Aider-AI/aider is:pr is:merged snapshot',
    'repo:Aider-AI/aider is:pr is:merged checkpoint',
    'repo:Aider-AI/aider is:pr is:merged resume',
    'repo:Aider-AI/aider is:pr is:merged "working directory"',
]

out = {}
seen = {}
for q in queries:
    d = search(q)
    out[q] = d
    print('\n###', q, 'total', d.get('total_count'), 'returned', len(d.get('items', [])))
    for it in d.get('items', []):
        key = it.get('html_url')
        if key in seen:
            continue
        seen[key] = it
        print(f"{it.get('number')}\t{it.get('state')}\t{it.get('title')}")
    time.sleep(2)

json.dump(out, open('search_aider_pr.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(seen, open('search_aider_pr_items.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('\nunique PRs', len(seen))

import json, subprocess, time, urllib.parse, urllib.request, urllib.error, os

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
    'repo:Aider-AI/aider undo',
    'repo:Aider-AI/aider rollback',
    'repo:Aider-AI/aider restore',
    'repo:Aider-AI/aider checkpoint',
    'repo:Aider-AI/aider revert',
    'repo:Aider-AI/aider "git commit"',
    'repo:Aider-AI/aider dirty',
    'repo:Aider-AI/aider "chat history"',
    'repo:Aider-AI/aider resume',
    'repo:Aider-AI/aider corrupt',
    'repo:Aider-AI/aider snapshot',
    'repo:Aider-AI/aider "auto-commit"',
    'repo:Aider-AI/aider "lost changes"',
    'repo:Aider-AI/aider "uncommitted"',
    'repo:Aider-AI/aider "file history"',
    'repo:Aider-AI/aider symlink',
    'repo:Aider-AI/aider submodule',
    'repo:Aider-AI/aider worktree',
    'repo:Aider-AI/aider ".gitignore"',
    'repo:Aider-AI/aider crash',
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
        seen[key] = True
        print(f"{it.get('number')}\t{it.get('state')}\t{'PR' if it.get('pull_request') else 'issue'}\t{it.get('title')}")
    time.sleep(2)

json.dump(out, open('search_aider.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(list(seen.keys()), open('search_aider_urls.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('\nunique urls', len(seen))

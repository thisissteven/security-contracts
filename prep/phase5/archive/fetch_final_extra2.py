import json, time, urllib.request, urllib.error

targets = [
    ('google-gemini/gemini-cli', 30017),
    ('google-gemini/gemini-cli', 30404),
    ('google-gemini/gemini-cli', 30496),
    ('aaif-goose/goose', 13818),
]
out = {}
for repo, n in targets:
    url = f'https://api.github.com/repos/{repo}/pulls/{n}'
    req = urllib.request.Request(url, headers={'User-Agent': 'thesis-screen', 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            d = json.load(f)
        out[f'{repo}#{n}'] = {
            'title': d.get('title'), 'state': d.get('state'),
            'merged': d.get('merged'), 'merged_at': d.get('merged_at'),
            'merge_commit_sha': d.get('merge_commit_sha'),
            'base_sha': (d.get('base') or {}).get('sha'),
            'head_sha': (d.get('head') or {}).get('sha'),
            'created_at': d.get('created_at'),
        }
        print('OK', repo, n, out[f'{repo}#{n}'])
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, repo, n)
    time.sleep(0.15)
json.dump(out, open('pr_final_extra2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

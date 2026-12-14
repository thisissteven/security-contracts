import json, os, time, urllib.request, urllib.error

targets = [
 ('aaif-goose/goose', 12004),
 ('google-gemini/gemini-cli', 29527),
 ('google-gemini/gemini-cli', 30017),
 ('google-gemini/gemini-cli', 29612),
 ('google-gemini/gemini-cli', 30404),
 ('google-gemini/gemini-cli', 30496),
 ('anomalyco/opencode', 57555),
 ('QwenLM/qwen-code', 16510),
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
            'base': (d.get('base') or {}).get('sha'),
            'head': (d.get('head') or {}).get('sha'),
            'changed_files': d.get('changed_files'),
            'additions': d.get('additions'), 'deletions': d.get('deletions'),
            'body': (d.get('body') or '')[:4000],
        }
        print('OK', repo, n, 'merged=', d.get('merged'), d.get('merged_at'))
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, repo, n)
        out[f'{repo}#{n}'] = {'error': e.code}
    time.sleep(0.2)
json.dump(out, open('pr_merge_status.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('saved')

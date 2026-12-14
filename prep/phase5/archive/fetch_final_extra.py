import json, time, urllib.request, urllib.error

targets = [
    ('google-gemini/gemini-cli', 29612),
    ('orion-agents/orion-code', 278),
    ('anomalyco/opencode', 62023),
    ('QwenLM/qwen-code', 16510),
]
out = {}
for repo, n in targets:
    rec = {}
    for kind, url in [
        ('meta', f'https://api.github.com/repos/{repo}/pulls/{n}'),
        ('files', f'https://api.github.com/repos/{repo}/pulls/{n}/files?per_page=100'),
    ]:
        req = urllib.request.Request(url, headers={'User-Agent': 'thesis-screen', 'Accept': 'application/vnd.github+json'})
        try:
            with urllib.request.urlopen(req, timeout=30) as f:
                d = json.load(f)
            if kind == 'meta':
                rec.update({
                    'title': d.get('title'), 'state': d.get('state'),
                    'merged': d.get('merged'), 'merged_at': d.get('merged_at'),
                    'merge_commit_sha': d.get('merge_commit_sha'),
                    'base_sha': (d.get('base') or {}).get('sha'),
                    'head_sha': (d.get('head') or {}).get('sha'),
                    'changed_files': d.get('changed_files'),
                    'additions': d.get('additions'), 'deletions': d.get('deletions'),
                    'created_at': d.get('created_at'),
                })
            else:
                rec['files'] = [x.get('filename') for x in d]
        except urllib.error.HTTPError as e:
            rec[f'{kind}_error'] = e.code
            print('HTTP', e.code, repo, n, kind)
        time.sleep(0.15)
    out[f'{repo}#{n}'] = rec
    print('OK', repo, n, rec.get('state'), 'merged=', rec.get('merged'), rec.get('merged_at'))
    print('  sha', rec.get('merge_commit_sha'), 'base', rec.get('base_sha'), 'head', rec.get('head_sha'))
    print('  files', rec.get('files'))

json.dump(out, open('pr_final_extra.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

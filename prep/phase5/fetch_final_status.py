import json, time, urllib.request, urllib.error, re

targets = [
    ('aaif-goose/goose', 13958),
    ('aaif-goose/goose', 11204),
    ('anomalyco/opencode', 65370),
    ('anomalyco/opencode', 66198),
    ('anomalyco/opencode', 66312),
    ('anomalyco/opencode', 64359),
    ('anomalyco/opencode', 57555),
    ('QwenLM/qwen-code', 13737),
    ('QwenLM/qwen-code', 15441),
    ('QwenLM/qwen-code', 15386),
    ('RooCodeInc/Roo-Code', 11344),
    ('Kilo-Org/kilocode', 15490),
    ('orion-agents/orion-code', 340),
    ('orion-agents/orion-code', 205),
    ('charmbracelet/crush', 3471),
    ('OpenHands/OpenHands', 18894),
    ('OpenHands/OpenHands', 20048),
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
                    'body': (d.get('body') or '')[:5000],
                })
            else:
                rec['files'] = [x.get('filename') for x in d]
        except urllib.error.HTTPError as e:
            rec[f'{kind}_error'] = e.code
            print('HTTP', e.code, repo, n, kind)
        time.sleep(0.15)
    files = rec.get('files') or []
    rec['test_files'] = [x for x in files if re.search(r'test|spec|__tests__|fixture', x, re.I)]
    out[f'{repo}#{n}'] = rec
    print('OK', repo, n, 'merged=', rec.get('merged'), rec.get('merged_at'), 'files=', len(files), 'tests=', len(rec['test_files']))
    for t in rec['test_files'][:6]:
        print('   test:', t)

json.dump(out, open('pr_final_status.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved')

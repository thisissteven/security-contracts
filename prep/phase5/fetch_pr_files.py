import json, os, time, urllib.request, urllib.error, re

targets = [
 ('aaif-goose/goose', 13818),
 ('aaif-goose/goose', 12004),
 ('google-gemini/gemini-cli', 30017),
 ('google-gemini/gemini-cli', 30496),
 ('google-gemini/gemini-cli', 30404),
 ('anomalyco/opencode', 64359),
 ('anomalyco/opencode', 65370),
 ('anomalyco/opencode', 57555),
 ('anomalyco/opencode', 66198),
 ('anomalyco/opencode', 62023),
 ('anomalyco/opencode', 66312),
 ('QwenLM/qwen-code', 16510),
 ('RooCodeInc/Roo-Code', 11344),
 ('Kilo-Org/kilocode', 15490),
]
out = {}
for repo, n in targets:
    url = f'https://api.github.com/repos/{repo}/pulls/{n}/files?per_page=100'
    req = urllib.request.Request(url, headers={'User-Agent': 'thesis-screen', 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            files = json.load(f)
        names = [f.get('filename') for f in files]
        tests = [x for x in names if re.search(r'test|spec|__tests__|fixture', x, re.I)]
        out[f'{repo}#{n}'] = {'files': names, 'tests': tests}
        print('OK', repo, n, 'files=', len(names), 'tests=', len(tests))
        for t in tests[:8]:
            print('   test:', t)
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, repo, n)
        out[f'{repo}#{n}'] = {'error': e.code}
    time.sleep(0.2)
json.dump(out, open('pr_files.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('saved')

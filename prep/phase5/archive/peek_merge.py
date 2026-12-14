import json

files = ['pr_final_status.json', 'pr_final_extra.json', 'pr_merge_status.json']
d = {}
for fn in files:
    try:
        x = json.load(open(fn, encoding='utf-8'))
    except Exception as e:
        print('skip', fn, e)
        continue
    for k, v in x.items():
        d.setdefault(k, {}).update(v)

keys = ['aaif-goose/goose#11204', 'aaif-goose/goose#13958', 'google-gemini/gemini-cli#29612',
        'google-gemini/gemini-cli#30017', 'google-gemini/gemini-cli#30404',
        'google-gemini/gemini-cli#30496', 'anomalyco/opencode#57555',
        'anomalyco/opencode#66198', 'anomalyco/opencode#66312',
        'anomalyco/opencode#65370', 'anomalyco/opencode#62023',
        'QwenLM/qwen-code#16510', 'QwenLM/qwen-code#15386',
        'QwenLM/qwen-code#13737', 'RooCodeInc/Roo-Code#11344',
        'Kilo-Org/kilocode#15490', 'orion-agents/orion-code#340',
        'orion-agents/orion-code#278', 'OpenHands/OpenHands#18894']
for k in keys:
    v = d.get(k, {})
    print(k)
    print('  state=%s merged=%s merged_at=%s' % (v.get('state'), v.get('merged'), v.get('merged_at')))
    print('  merge_sha=%s base=%s head=%s' % (v.get('merge_commit_sha'), v.get('base_sha'), v.get('head_sha')))
    print('  tests=%s' % (v.get('test_files') or v.get('tests')))

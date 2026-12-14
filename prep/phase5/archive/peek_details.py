import json

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
by = {(r.get('repo'), r.get('number')): r for r in recs}
prs = json.load(open('pr_final_status.json', encoding='utf-8'))

issues = [
    ('aaif-goose/goose', 10764), ('aaif-goose/goose', 13817),
    ('google-gemini/gemini-cli', 30403), ('google-gemini/gemini-cli', 30495),
    ('anomalyco/opencode', 57553), ('anomalyco/opencode', 66311),
    ('anomalyco/opencode', 62022), ('QwenLM/qwen-code', 13113),
    ('RooCodeInc/Roo-Code', 11340), ('Kilo-Org/kilocode', 15355),
]
for key in issues:
    r = by.get(key)
    if not r:
        print('\n#####', key, 'MISSING')
        continue
    print('\n#####', key, r.get('type'), r.get('state'), '|', r.get('title'))
    print((r.get('body') or '')[:2000].replace('\r', ''))

print('\n\n=========== FIX PR BODIES ===========')
for key in ['aaif-goose/goose#11204', 'anomalyco/opencode#57555', 'anomalyco/opencode#66312',
            'anomalyco/opencode#62023', 'QwenLM/qwen-code#16510', 'RooCodeInc/Roo-Code#11344',
            'Kilo-Org/kilocode#15490', 'orion-agents/orion-code#278', 'google-gemini/gemini-cli#29612']:
    p = prs.get(key)
    if not p:
        print('\n#####', key, 'MISSING PR')
        continue
    print('\n#####', key, p.get('state'), 'merged=', p.get('merged'), p.get('merged_at'), '|', p.get('title'))
    print((p.get('body') or '')[:1600].replace('\r', ''))

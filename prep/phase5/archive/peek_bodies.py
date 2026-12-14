import json, re

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
by = {(r.get('repo'), r.get('number')): r for r in recs}

targets = [
    ('QwenLM/qwen-code', 15386), ('QwenLM/qwen-code', 8885),
    ('QwenLM/qwen-code', 13737), ('QwenLM/qwen-code', 15441),
    ('charmbracelet/crush', 3471),
    ('aaif-goose/goose', 13958), ('aaif-goose/goose', 13942),
    ('OpenHands/OpenHands', 18894), ('OpenHands/OpenHands', 18898),
    ('orion-agents/orion-code', 340), ('orion-agents/orion-code', 338),
    ('anomalyco/opencode', 63884), ('anomalyco/opencode', 65370),
    ('google-gemini/gemini-cli', 29072), ('google-gemini/gemini-cli', 29527),
]
for key in targets:
    r = by.get(key)
    if not r:
        print('\n#####', key, 'MISSING')
        continue
    body = (r.get('body') or '')
    print('\n#####', key, r.get('type'), r.get('state'), '|', r.get('title'))
    print(body[:1800].replace('\r', ''))

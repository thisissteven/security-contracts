import json, sys

recs = {(r['repo'], r['number']): r for r in (json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8'))}
want = [
 ('aaif-goose/goose', 12004), ('aaif-goose/goose', 13946), ('aaif-goose/goose', 13958),
 ('QwenLM/qwen-code', 16510), ('QwenLM/qwen-code', 15603), ('QwenLM/qwen-code', 14329),
 ('QwenLM/qwen-code', 13737), ('QwenLM/qwen-code', 15441),
 ('google-gemini/gemini-cli', 26286), ('google-gemini/gemini-cli', 30186),
 ('google-gemini/gemini-cli', 29568), ('google-gemini/gemini-cli', 30417),
 ('google-gemini/gemini-cli', 30404),
 ('zed-industries/zed', 65304),
 ('OpenHands/OpenHands', 20048), ('OpenHands/OpenHands', 17189), ('OpenHands/OpenHands', 17970),
 ('charmbracelet/crush', 3471), ('charmbracelet/crush', 2868),
 ('anomalyco/opencode', 65370), ('anomalyco/opencode', 65831),
]
for k in want:
    r = recs.get(k)
    print('\n\n===== %s#%s [%s] %s' % (k[0], k[1], r['state'] if r else 'MISSING', r['title'] if r else ''))
    if not r:
        continue
    print('labels:', r['labels'])
    print('created:', r.get('created'), 'closed:', r.get('closed'))
    print(r['body'][:6000])

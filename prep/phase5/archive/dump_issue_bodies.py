import json

recs = {(r['repo'], r['number']): r for r in (json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8'))}
want = [
 ('aaif-goose/goose', 12003), ('aaif-goose/goose', 12804), ('aaif-goose/goose', 13942),
 ('QwenLM/qwen-code', 13113), ('QwenLM/qwen-code', 15674), ('QwenLM/qwen-code', 13869),
 ('QwenLM/qwen-code', 8885), ('QwenLM/qwen-code', 16215), ('QwenLM/qwen-code', 15386),
 ('google-gemini/gemini-cli', 25646), ('google-gemini/gemini-cli', 29829),
 ('google-gemini/gemini-cli', 30403), ('google-gemini/gemini-cli', 29028),
 ('charmbracelet/crush', 3461), ('anomalyco/opencode', 63884),
 ('openai/codex', 59156), ('openai/codex', 44141), ('openai/codex', 40907),
 ('openai/codex', 54456), ('openai/codex', 32851), ('openai/codex', 64283), ('openai/codex', 19205),
 ('Kilo-Org/kilocode', 13437), ('Kilo-Org/kilocode', 15354),
 ('github/copilot-cli', 2836), ('github/copilot-cli', 4054), ('github/copilot-cli', 5019),
 ('github/copilot-cli', 4780), ('github/copilot-cli', 4639), ('github/copilot-cli', 4252),
]
buf = []
for k in want:
    r = recs.get(k)
    buf.append('\n\n===== %s#%s [%s] %s' % (k[0], k[1], r['state'] if r else 'MISSING', r['title'] if r else ''))
    if not r:
        continue
    buf.append('labels: %s' % (r['labels'],))
    buf.append((r['body'] or '')[:2600])
open('issue_bodies_short.txt', 'w', encoding='utf-8').write('\n'.join(buf))
print('written', len(buf))

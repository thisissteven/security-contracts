import json, collections

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
print('records', len(recs))
print('types', collections.Counter(r.get('type') for r in recs))
print('repos', len(set(r.get('repo') for r in recs)))
print('states', collections.Counter(r.get('state') for r in recs))

existing = {
 'AIDER-513': 'https://github.com/Aider-AI/aider/issues/513',
 'OPENCODE-54577': 'https://github.com/anomalyco/opencode/issues/54577',
 'CLINE-14367': 'https://github.com/cline/cline/issues/14367',
 'GEMINI-29191': 'https://github.com/google-gemini/gemini-cli/issues/29191',
 'GEMINI-29654': 'https://github.com/google-gemini/gemini-cli/issues/29654',
 'CLINE-13550': 'https://github.com/cline/cline/issues/13550',
 'KILO-11864': 'https://github.com/Kilo-Org/kilocode/issues/11864',
 'KILO-11963': 'https://github.com/Kilo-Org/kilocode/issues/11963',
 'QWEN-16926': 'https://github.com/QwenLM/qwen-code/issues/16926',
 'QWEN-16982': 'https://github.com/QwenLM/qwen-code/issues/16982',
 'QWEN-18334': 'https://github.com/QwenLM/qwen-code/issues/18334',
 'ROO-9530': 'https://github.com/RooCodeInc/Roo-Code/issues/9530',
 'ZED-28676': 'https://github.com/zed-industries/zed/issues/28676',
 'COPILOT-1675': 'https://github.com/github/copilot-cli/issues/1675',
}
urls = {r.get('url') for r in recs}
found = [k for k, u in existing.items() if u in urls]
print('existing urls found in index:', len(found), found)
print('remaining after excluding found:', len(recs) - len(found))

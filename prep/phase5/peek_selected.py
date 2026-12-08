import json

recs = [json.loads(l) for l in open('remaining_index.jsonl', encoding='utf-8')]
want = {
    'aaif-goose/goose': [10764, 11204, 13817, 13818, 13942, 13958, 12004],
    'google-gemini/gemini-cli': [29530, 29612, 29072, 29527, 30016, 30017, 30403, 30404, 30495, 30496],
    'anomalyco/opencode': [57553, 57555, 64030, 66198, 66311, 66312, 63884, 64359, 65370, 62022, 62023],
    'QwenLM/qwen-code': [13113, 16510, 15386, 15389, 8885, 13737, 15674, 15441],
    'RooCodeInc/Roo-Code': [11340, 11344],
    'Kilo-Org/kilocode': [15355, 15490],
    'orion-agents/orion-code': [338, 340, 182, 205],
    'charmbracelet/crush': [3461, 3471],
    'OpenHands/OpenHands': [18898, 18894, 20046, 20048],
}
by = {}
for r in recs:
    by[(r.get('repo'), r.get('number'))] = r

for repo, nums in want.items():
    for n in nums:
        r = by.get((repo, n))
        if not r:
            print('MISS', repo, n)
            continue
        print(f"{repo}#{n} | {r.get('type')} | {r.get('state')} | {r.get('title')}")
        print('   url:', r.get('url'))
        print('   labels:', r.get('labels'))

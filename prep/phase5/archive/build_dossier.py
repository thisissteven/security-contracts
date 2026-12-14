import json, os, sys
base=os.path.dirname(os.path.abspath(__file__))
recs={ (r['repo'],r['number']):r for r in (json.loads(l) for l in open(os.path.join(base,'remaining_index.jsonl'),encoding='utf-8')) }
want = [
('aaif-goose/goose',13817),('aaif-goose/goose',10764),
('google-gemini/gemini-cli',29072),('google-gemini/gemini-cli',29028),('google-gemini/gemini-cli',30495),('google-gemini/gemini-cli',30016),('google-gemini/gemini-cli',29864),('google-gemini/gemini-cli',29530),
('openai/codex',32851),('openai/codex',30214),('openai/codex',51749),('openai/codex',59156),('openai/codex',54456),('openai/codex',40907),('openai/codex',44141),('openai/codex',51748),('openai/codex',64283),('openai/codex',19205),
('anomalyco/opencode',54026),('anomalyco/opencode',57553),('anomalyco/opencode',57240),('anomalyco/opencode',54150),('anomalyco/opencode',63282),('anomalyco/opencode',64030),('anomalyco/opencode',66311),('anomalyco/opencode',62022),('anomalyco/opencode',62138),('anomalyco/opencode',63884),('anomalyco/opencode',56667),('anomalyco/opencode',61189),
('QwenLM/qwen-code',16215),('QwenLM/qwen-code',13113),('QwenLM/qwen-code',8885),('QwenLM/qwen-code',13869),('QwenLM/qwen-code',15674),('QwenLM/qwen-code',15386),('QwenLM/qwen-code',15384),('QwenLM/qwen-code',12257),
('RooCodeInc/Roo-Code',11340),('RooCodeInc/Roo-Code',7765),('RooCodeInc/Roo-Code',6209),('RooCodeInc/Roo-Code',5173),
('Kilo-Org/kilocode',15355),('Kilo-Org/kilocode',14331),('Kilo-Org/kilocode',13437),('Kilo-Org/kilocode',15354),('Kilo-Org/kilocode',8378),
('charmbracelet/crush',2682),('charmbracelet/crush',3471),
('orion-agents/orion-code',182),('orion-agents/orion-code',338),('orion-agents/orion-code',276),('orion-agents/orion-code',282),
('github/copilot-cli',2836),('github/copilot-cli',4054),('github/copilot-cli',5019),('github/copilot-cli',5172),('github/copilot-cli',4780),('github/copilot-cli',4639),('github/copilot-cli',4252),
('zed-industries/zed',5369),('zed-industries/zed',66389),('zed-industries/zed',38130),('zed-industries/zed',61951),
('continuedev/continue',2245),
('OpenHands/OpenHands',18898),('OpenHands/OpenHands',15694),('OpenHands/OpenHands',17941),('OpenHands/OpenHands',20046),
]
out=[]
for k in want:
    r=recs.get(k)
    if not r:
        out.append(f'### MISSING {k}\n')
        continue
    body=(r['body'] or '').strip()
    out.append(f"\n\n===== {r['repo']}#{r['number']} [{r['type']} {r['state']}] {r['title']}\nURL: {r['url']}\nLabels: {r['labels']}\nComments: {r['comments']}\n\n{body[:7000]}\n")
open(os.path.join(base,'dossier.md'),'w',encoding='utf-8').write('\n'.join(out))
print('wrote',len(out),'entries',os.path.join(base,'dossier.md'))

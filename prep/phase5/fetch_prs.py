import json, os, time, urllib.request, urllib.error

base=os.path.dirname(os.path.abspath(__file__))
targets=[
('aaif-goose/goose',11204),('aaif-goose/goose',13818),
('google-gemini/gemini-cli',29527),('google-gemini/gemini-cli',30017),('google-gemini/gemini-cli',30496),
('anomalyco/opencode',57555),('anomalyco/opencode',66198),('anomalyco/opencode',66312),('anomalyco/opencode',62023),
('QwenLM/qwen-code',15386),('RooCodeInc/Roo-Code',11344),('Kilo-Org/kilocode',15490),('Kilo-Org/kilocode',14332),
('charmbracelet/crush',2690),('orion-agents/orion-code',205),('orion-agents/orion-code',278),('orion-agents/orion-code',340),
('inanna-malick/codex',7),('inanna-malick/codex',6),
('google-gemini/gemini-cli',29864),
]
out={}
for repo,n in targets:
    url=f'https://api.github.com/repos/{repo}/issues/{n}'
    req=urllib.request.Request(url, headers={'User-Agent':'thesis-screen','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            out[f'{repo}#{n}']=json.load(f)
        print('OK',repo,n)
    except urllib.error.HTTPError as e:
        print('HTTP',e.code,repo,n)
        out[f'{repo}#{n}']={'error':e.code}
    time.sleep(0.2)
json.dump(out,open(os.path.join(base,'pr_details.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('saved')

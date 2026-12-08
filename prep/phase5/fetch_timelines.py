import json, os, sys, time, urllib.request, urllib.error

base=os.path.dirname(os.path.abspath(__file__))
issues=[
('aaif-goose/goose',10764),('aaif-goose/goose',13817),
('openai/codex',32851),('openai/codex',51749),('openai/codex',51748),
('google-gemini/gemini-cli',29072),('google-gemini/gemini-cli',30016),('google-gemini/gemini-cli',30495),
('anomalyco/opencode',57553),('anomalyco/opencode',64030),('anomalyco/opencode',66311),('anomalyco/opencode',62022),
('QwenLM/qwen-code',8885),('QwenLM/qwen-code',15386),
('RooCodeInc/Roo-Code',11340),
('Kilo-Org/kilocode',15355),('Kilo-Org/kilocode',14331),
('charmbracelet/crush',2682),
('orion-agents/orion-code',182),('orion-agents/orion-code',276),('orion-agents/orion-code',282),('orion-agents/orion-code',338),
('zed-industries/zed',5369),('zed-industries/zed',38130),
]
out={}
for repo,n in issues:
    url=f'https://api.github.com/repos/{repo}/issues/{n}/timeline?per_page=100'
    req=urllib.request.Request(url, headers={'User-Agent':'thesis-screen','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            data=json.load(f)
        out[f'{repo}#{n}']=data
        print('OK',repo,n,len(data))
    except urllib.error.HTTPError as e:
        print('HTTP',e.code,repo,n)
        out[f'{repo}#{n}']={'error':e.code}
    except Exception as e:
        print('ERR',repo,n,e)
    time.sleep(0.2)
json.dump(out,open(os.path.join(base,'timelines.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('saved')

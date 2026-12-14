import json, os, time, urllib.request, urllib.error

base=os.path.dirname(os.path.abspath(__file__))
def get(url):
    req=urllib.request.Request(url, headers={'User-Agent':'thesis-screen','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)

out={}
for label,url in [
 ('opencode#64359','https://api.github.com/repos/anomalyco/opencode/issues/64359'),
 ('crush#2690/files','https://api.github.com/repos/charmbracelet/crush/pulls/2690/files?per_page=100'),
 ('crush#3461','https://api.github.com/repos/charmbracelet/crush/issues/3461'),
 ('gemini#29028/timeline','https://api.github.com/repos/google-gemini/gemini-cli/issues/29028/timeline?per_page=100'),
 ('gemini#30403','https://api.github.com/repos/google-gemini/gemini-cli/issues/30403'),
 ('gemini#30404','https://api.github.com/repos/google-gemini/gemini-cli/issues/30404'),
 ('goose#13942','https://api.github.com/repos/aaif-goose/goose/issues/13942'),
 ('goose#13958','https://api.github.com/repos/aaif-goose/goose/issues/13958'),
 ('openhands#18898','https://api.github.com/repos/OpenHands/OpenHands/issues/18898'),
 ('openhands#18894','https://api.github.com/repos/OpenHands/OpenHands/issues/18894'),
 ('qwen#8838','https://api.github.com/repos/QwenLM/qwen-code/issues/8838'),
]:
    try:
        out[label]=get(url); print('OK',label)
    except urllib.error.HTTPError as e:
        print('HTTP',e.code,label); out[label]={'error':e.code}
    time.sleep(0.2)
json.dump(out,open(os.path.join(base,'extra_details.json'),'w',encoding='utf-8'),ensure_ascii=False)
print('saved')

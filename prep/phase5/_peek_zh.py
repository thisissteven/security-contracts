import re

t = open("replay_report_official_zh.html", encoding="utf-8").read()
m = re.search(r'<section id="summary">(.*?)</section>', t, re.S)
print(m.group(1)[:1600])
print("TOC:", re.search(r'<nav class="toc".*?</nav>', t, re.S).group(0)[:700])
i = t.find('<section class="case"')
print(t[i:i + 2800])

import json, re

d = json.load(open('grade_a_expansion.json', encoding='utf-8'))
cases = d['selected_cases']
ids = [c['case_id'] for c in cases]
urls = [c['issue_url'] for c in cases]
print('cases', len(cases), 'unique ids', len(set(ids)), 'unique urls', len(set(urls)))
existing = {'AIDER-513','OPENCODE-54577','CLINE-14367','GEMINI-29191','GEMINI-29654','CLINE-13550','KILO-11864','KILO-11963','QWEN-16926','QWEN-16982','QWEN-18334','ROO-9530','ZED-28676','COPILOT-1675'}
print('existing overlap', sorted(set(ids) & existing))
print('fix states', {s: sum(1 for c in cases if c['fix_state'] == s) for s in set(c['fix_state'] for c in cases)})
print('missing test_files', [c['case_id'] for c in cases if not c['test_files']])
md = open('grade_a_expansion.md', encoding='utf-8').read()
missing_md = [i for i in ids if i not in md]
print('ids missing from md', missing_md)
print('md lines', len(md.splitlines()))

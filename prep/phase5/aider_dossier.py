import json, sys

d = json.load(open('aider_records.json', encoding='utf-8'))
nums = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else sorted(int(k) for k in d)
out = []
for n in nums:
    v = d.get(str(n))
    if not v:
        continue
    iss = v.get('issue', {})
    pr = v.get('pr') or {}
    out.append('=' * 100)
    out.append(f"#{n}  {iss.get('state')}  {'PR' if iss.get('pull_request') else 'issue'}  merged={pr.get('merged')}")
    out.append('TITLE: ' + (iss.get('title') or ''))
    out.append('URL: ' + (iss.get('html_url') or ''))
    out.append('CREATED: %s  CLOSED: %s  COMMENTS: %s' % (iss.get('created_at'), iss.get('closed_at'), iss.get('comments')))
    out.append('LABELS: ' + ', '.join(l['name'] for l in iss.get('labels', [])))
    out.append('BODY:')
    out.append((iss.get('body') or '')[:6000])
    if pr:
        out.append('MERGE: merged=%s at=%s base=%s head=%s' % (pr.get('merged'), pr.get('merged_at'), (pr.get('base') or {}).get('sha'), (pr.get('head') or {}).get('sha')))
        out.append('PR BODY:')
        out.append((pr.get('body') or '')[:6000])
    cs = v.get('comments')
    if isinstance(cs, list) and cs:
        out.append('COMMENTS:')
        for c in cs:
            out.append('--- @%s %s' % (c.get('user', {}).get('login'), c.get('created_at')))
            out.append((c.get('body') or '')[:2500])
    files = v.get('files')
    if isinstance(files, list) and files:
        out.append('FILES:')
        for f in files:
            out.append(f"  {f.get('status')} +{f.get('additions')} -{f.get('deletions')} {f.get('filename')}")
            patch = f.get('patch') or ''
            if any(k in f.get('filename', '') for k in ('test', 'undo', 'history', 'repo', 'commands', 'coder')):
                out.append(patch[:2500])
    out.append('')

open('aider_dossier.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('wrote aider_dossier.txt lines', len(out))

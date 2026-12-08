import json, subprocess, time, sys, urllib.parse, urllib.request, urllib.error

TOKEN = subprocess.check_output(['gh', 'auth', 'token'], text=True).strip()

def search(q, per_page=100):
    url = 'https://api.github.com/search/issues?' + urllib.parse.urlencode({
        'q': q, 'per_page': per_page, 'sort': 'updated', 'order': 'desc'
    })
    req = urllib.request.Request(url, headers={
        'Authorization': 'Bearer ' + TOKEN,
        'User-Agent': 'thesis-screen',
        'Accept': 'application/vnd.github+json',
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, q, e.read()[:300])
        return {'items': [], 'total_count': 0}

def run(name, queries):
    out = {}
    seen = {}
    for q in queries:
        d = search(q)
        items = d.get('items', [])
        out[q] = {'total_count': d.get('total_count'), 'returned': len(items)}
        new = 0
        for it in items:
            u = it['html_url']
            if u not in seen:
                seen[u] = {
                    'number': it['number'],
                    'title': it['title'],
                    'state': it['state'],
                    'url': u,
                    'body': it.get('body'),
                    'labels': [l['name'] for l in it.get('labels', [])],
                    'created_at': it.get('created_at'),
                    'updated_at': it.get('updated_at'),
                    'closed_at': it.get('closed_at'),
                    'comments': it.get('comments'),
                    'is_pr': bool(it.get('pull_request')),
                    'repo': it['repository_url'].rsplit('/', 2)[-2] + '/' + it['repository_url'].rsplit('/', 1)[-1],
                }
                new += 1
        print(f'{q}\ttotal={d.get("total_count")}\treturned={len(items)}\tnew={new}')
        time.sleep(2.5)
    json.dump(out, open(f'search_{name}_counts.json', 'w', encoding='utf-8'), indent=2)
    json.dump(list(seen.values()), open(f'search_{name}_items.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('UNIQUE', len(seen))

if __name__ == '__main__':
    run(sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8')))

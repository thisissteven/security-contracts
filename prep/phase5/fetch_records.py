import json, subprocess, time, urllib.request, urllib.error, sys, os

TOKEN = subprocess.check_output(['gh', 'auth', 'token'], text=True).strip()
H = {'Authorization': 'Bearer ' + TOKEN, 'User-Agent': 'thesis-screen', 'Accept': 'application/vnd.github+json'}

def api(path):
    url = 'https://api.github.com' + path
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=H)
            with urllib.request.urlopen(req, timeout=45) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            return {'_error': e.code, '_body': e.read()[:300].decode('utf-8', 'replace')}
        except Exception as e:
            if attempt < 2:
                time.sleep(2)
                continue
            return {'_error': 'exc', '_body': str(e)}
    return {'_error': 'exhausted'}

def fetch(repo, num):
    issue = api(f'/repos/{repo}/issues/{num}')
    comments = api(f'/repos/{repo}/issues/{num}/comments?per_page=100')
    timeline = api(f'/repos/{repo}/issues/{num}/timeline?per_page=100')
    rec = {'repo': repo, 'number': num, 'issue': issue, 'comments': comments, 'timeline': timeline}
    if isinstance(issue, dict) and issue.get('pull_request'):
        pr = api(f'/repos/{repo}/pulls/{num}')
        files = api(f'/repos/{repo}/pulls/{num}/files?per_page=300')
        rec['pr'] = pr
        rec['files'] = files
    return rec

if __name__ == '__main__':
    repo = sys.argv[1]
    numbers = json.load(open(sys.argv[2], encoding='utf-8'))
    out_path = sys.argv[3]
    data = json.load(open(out_path, encoding='utf-8')) if os.path.exists(out_path) else {}
    for n in numbers:
        key = str(n)
        if key in data and not data[key].get('issue', {}).get('_error'):
            continue
        data[key] = fetch(repo, n)
        iss = data[key].get('issue', {})
        print(n, iss.get('state'), 'PR' if iss.get('pull_request') else 'issue', '|', iss.get('title'), '| err', iss.get('_error', ''))
        time.sleep(0.7)
        json.dump(data, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('total', len(data))

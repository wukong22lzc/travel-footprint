#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把生成的站点目录发布到 GitHub Pages（通过 gh api，不需要本地 git）。
用法:  python3 deploy_pages.py ./site <repo-name> [--private] [--branch main]
要求:  gh 已登录（gh auth status）；网络能访问 api.github.com。
"""
import os, sys, json, base64, subprocess, time, argparse

def gh(args, data=None):
    p = subprocess.run(['gh', 'api'] + args, input=json.dumps(data).encode() if data is not None else None,
                       capture_output=True)
    if p.returncode != 0:
        return None, p.stderr.decode()[:300]
    out = p.stdout.decode().strip()
    try:
        return json.loads(out), None
    except Exception:
        return out, None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site'); ap.add_argument('repo')
    ap.add_argument('--private', action='store_true')
    ap.add_argument('--no-wait', action='store_true')
    a = ap.parse_args()
    site = os.path.abspath(a.site)
    user = gh(['user', '-q', '.login'])[0]
    if not isinstance(user, str) or not user:
        sys.exit('gh api 取用户名失败——先 gh auth login')

    # 1) 建仓库（已存在可忽略）
    r, e = gh(['/user/repos', '-f', 'name=' + a.repo, '-f', 'description=Travel Footprint',
               '-F', 'private=' + ('true' if a.private else 'false'), '-F', 'has_wiki=false'])
    if e and 'already exists' not in e:
        print('repo:', e)

    # 2) 空仓库需要先塞一个文件，否则 git/blobs 会 409 "Git Repository is empty"
    ref, _ = gh(['/repos/%s/%s/git/ref/heads/main' % (user, a.repo)])
    if not (isinstance(ref, dict) and ref.get('object')):
        gh(['/repos/%s/%s/contents/README.md' % (user, a.repo), '-X', 'PUT', '--input', '-'],
           {'message': 'init', 'content': base64.b64encode(b'# Travel Footprint\n').decode()})
        ref, _ = gh(['/repos/%s/%s/git/ref/heads/main' % (user, a.repo)])
    parent = ref['object']['sha']
    base_tree = gh(['/repos/%s/%s/git/commits/%s' % (user, a.repo, parent)])[0]['tree']['sha']

    # 3) 上传目录里的文件（只替换本次上传的路径，其余保留）
    files = []
    for root, _, fs in os.walk(site):
        for f in fs:
            if f.startswith('.'):
                continue
            files.append(os.path.relpath(os.path.join(root, f), site).replace(os.sep, '/'))
    files.sort()
    tree = []
    for p in files:
        b = base64.b64encode(open(os.path.join(site, p), 'rb').read()).decode()
        r, e = gh(['/repos/%s/%s/git/blobs' % (user, a.repo), '-X', 'POST', '--input', '-'],
                  {'content': b, 'encoding': 'base64'})
        if not r or 'sha' not in r:
            sys.exit('blob 上传失败 %s: %s' % (p, e))
        tree.append({'path': p, 'mode': '100644', 'type': 'blob', 'sha': r['sha']})
    t, e = gh(['/repos/%s/%s/git/trees' % (user, a.repo), '-X', 'POST', '--input', '-'],
              {'tree': tree, 'base_tree': base_tree})
    if not t:
        sys.exit('tree 失败: %s' % e)
    c, e = gh(['/repos/%s/%s/git/commits' % (user, a.repo), '-X', 'POST', '--input', '-'],
              {'message': 'update footprint site (%d files)' % len(files), 'tree': t['sha'], 'parents': [parent]})
    if not c:
        sys.exit('commit 失败: %s' % e)
    r, e = gh(['/repos/%s/%s/git/refs/heads/main' % (user, a.repo), '-X', 'PATCH', '-f', 'sha=' + c['sha']])
    if not r:
        sys.exit('ref 更新失败: %s' % e)

    # 4) 开启 / 检查 Pages
    pg, _ = gh(['/repos/%s/%s/pages' % (user, a.repo)])
    if not (isinstance(pg, dict) and pg.get('html_url')):
        pg, e = gh(['/repos/%s/%s/pages' % (user, a.repo), '-X', 'POST', '--input', '-'],
                   {'source': {'branch': 'main', 'path': '/'}})
        if not pg:
            sys.exit('开启 Pages 失败: %s' % e)
    url = pg['html_url']
    print('Pages:', url)

    # 5) 等构建完成
    if not a.no_wait:
        for _ in range(30):
            b, _ = gh(['/repos/%s/%s/pages/builds/latest' % (user, a.repo)])
            if isinstance(b, dict) and b.get('status') == 'built':
                break
            time.sleep(4)
        print('build:', (b or {}).get('status'))
    print('OK →', url)

if __name__ == '__main__':
    main()

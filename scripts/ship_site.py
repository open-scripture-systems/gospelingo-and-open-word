"""Release the site: build, test, overlay on the live site, push, check every permanent link live, roll back on failure.

    python3 scripts/ship_site.py --dry-run     everything except the push; prints what would change
    python3 scripts/ship_site.py --stage       the same build and overlay, pushed to the staging site (make stage)
    OWS_SHIP=yes python3 scripts/ship_site.py  the release (make ship). Only after Kentaro's tap for a new public page.

Staging (https://open-scripture-systems.github.io/staging/, repo open-scripture-systems/staging) gets exactly what a
release would put on the live site: the live site as it is, with this build laid over it. Every page there is marked
noindex and carries a staging bar. Stage records the commit and the flags it ran with; a release refuses to run from a
dirty tree, from another commit, or with other flags, so what Kentaro saw on staging is what goes live.

OWS_WORKSPACE=no releases fixes to the pages that are already public and leaves the workspace out.
The machine alignment is in the workspace, labelled as a draft and off until the reader turns it on (Kentaro,
2026-11-17 card 17 A, and 2026-12-09: "make it clear those are drafts and need review"); OWS_DRAFT=0 leaves it out. OWS_JA=bungo publishes the workspace with the Bungo-yaku (1917) as its Japanese
text and no Kougo-yaku at all (and so no alignment either).
"""
import atexit, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'https://github.com/open-scripture-systems/open-scripture-systems.github.io.git'
LIVE_SLUG = 'open-scripture-systems/open-scripture-systems.github.io'
STAGE_SLUG = 'open-scripture-systems/staging'
STAGE_REPO = 'https://github.com/%s.git' % STAGE_SLUG
STAGE_SITE = 'https://open-scripture-systems.github.io/staging/'
FLAG_VARS = ('OWS_DRAFT', 'OWS_WITH', 'OWS_WORKSPACE', 'OWS_JA', 'OWS_REMOVE', 'OWS_URDU')  # OWS_URDU=0 leaves the Urdu lessons out (learn_pack.SHOW_URDU); unset, they are in
STAGE_BAR = ('<div id="ows-staging-bar" style="background:#7a1f1f;color:#fff;font:600 14px/1.4 system-ui,sans-serif;'
             'padding:6px 16px;text-align:center">STAGING: not the live site. Live: '
             '<a style="color:#fff" href="https://open-scripture-systems.github.io/">open-scripture-systems.github.io</a></div>')
STAGE_BAR_JS = ('\n<script>document.addEventListener("DOMContentLoaded",function(){if(!document.getElementById("ows-staging-bar"))'
                'document.body.insertAdjacentHTML("afterbegin",%s)})</script>' % json.dumps(STAGE_BAR))
# http.postBuffer: a release that refreshes the data is a large push, which the default buffer refuses (HTTP 400)
CRED = ['-c', 'http.postBuffer=524288000', '-c', 'credential.helper=', '-c', 'credential.helper=!f() { echo username=VadneyK; echo "password=$(gh auth token -u VadneyK)"; }; f']


def run(*a, cwd=ROOT, check=True):
    print('+', ' '.join(a[:6]), flush=True)
    return subprocess.run(a, cwd=cwd, check=check)


def gh_env():
    tok = subprocess.run(['gh', 'auth', 'token', '-u', 'VadneyK'], capture_output=True, text=True).stdout.strip()
    return dict(os.environ, GH_TOKEN=tok)


def git_out(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def flags():
    return {k: os.environ.get(k, '') for k in FLAG_VARS}


def record_path():
    d = git_out('rev-parse', '--git-dir')
    return os.path.join(d if os.path.isabs(d) else os.path.join(ROOT, d), 'ows-stage.json')


def clean_head():
    """The commit being built, or exit if the tree has changes a release would not show."""
    dirty = git_out('status', '--porcelain', '--untracked-files=no')
    if dirty:
        sys.exit('refusing: the tree has uncommitted changes (stage and ship build only committed work)\n' + dirty[:500])
    return git_out('rev-parse', 'HEAD')


def check_staged(head):
    """A release must be the commit and flags last put on staging."""
    try:
        rec = json.load(open(record_path()))
    except (OSError, ValueError):
        sys.exit('refusing: nothing was staged from this checkout. Run make stage first and let Kentaro see it.')
    if rec.get('sha') != head:
        sys.exit('refusing: HEAD is %s but staging shows %s. Run make stage again.' % (head[:7], rec.get('sha', '')[:7]))
    if rec.get('flags') != flags():
        sys.exit('refusing: the release flags %s differ from the staged ones %s.' % (flags(), rec.get('flags')))
    print('staged on', rec.get('time'), 'from', head[:7], 'with', rec.get('flags'))


def mark_staging(top):
    """noindex and a visible bar on every page; the site-root icons point at the staging copies."""
    n = 0
    for r, d, fs in os.walk(top):
        if '.git' in r.split(os.sep):
            continue
        for f in fs:
            if not f.endswith('.html'):
                continue
            p = os.path.join(r, f)
            page = open(p, encoding='utf8', errors='surrogateescape').read()
            if '<head' not in page:
                continue
            page = re.sub(r'(href|src)="/(?!/|staging/)', r'\1="/staging/', page)
            if 'name="robots"' not in page:
                page = re.sub(r'(<head(?:\s[^>]*)?>)', r'\1\n<meta name="robots" content="noindex">', page, count=1)
            if 'ows-staging-bar' not in page:
                # most pages have no <body> tag (the body is implied), so the bar is added once the page has loaded
                page = re.sub(r'(<head(?:\s[^>]*)?>)', lambda m: m.group(1) + STAGE_BAR_JS, page, count=1)
            open(p, 'w', encoding='utf8', errors='surrogateescape').write(page)
            n += 1
    with open(os.path.join(top, 'robots.txt'), 'w') as f:
        f.write('User-agent: *\nDisallow: /\n')
    print('staging marks on', n, 'pages')


def stage_copy(repo=None):
    """The kept copy of the staging repo (OWS_SITE_CACHE + '-staging'), brought up to what the server has now, or ''.

    Every staging push is one fresh commit with the whole site (about 250 MB). Without a copy of what staging already
    holds, git has to download it once (for the preview/ folder) and upload all of it again: 18 minutes on 2026-12-09.
    With the copy on disk, the preview folder is read from it and the push sends only the files that changed."""
    base = os.path.expanduser(os.environ.get('OWS_SITE_CACHE') or '')
    if not base:
        return ''
    cache, repo = base + '-staging', repo or STAGE_REPO
    try:
        if os.path.isfile(os.path.join(cache, 'HEAD')):
            run('git', *CRED, 'fetch', '-q', '--depth', '1', repo, '+refs/heads/main:refs/heads/main', cwd=cache)
        else:
            os.makedirs(os.path.dirname(cache) or '.', exist_ok=True)
            run('git', *CRED, 'clone', '-q', '--bare', '--depth', '1', repo, cache)
        return cache
    except subprocess.CalledProcessError as e:
        print('the kept copy of staging could not be used (%s): the whole site is sent instead' % e, flush=True)
        return ''


def keep_previews(live, cache='', repo=None):
    """Carry staging's preview/ folder (unlisted, password-protected previews sent to people) into the new push,
    since every stage push replaces the whole staging repo. Read from the kept copy when there is one."""
    tmp = tempfile.mkdtemp()
    ok = False
    if cache:
        has = subprocess.run(['git', 'ls-tree', '-d', '--name-only', 'main', 'preview'], cwd=cache, capture_output=True, text=True)
        if has.returncode == 0:
            ok = True
            if has.stdout.strip():
                tar = subprocess.run(['git', 'archive', 'main', 'preview'], cwd=cache, capture_output=True)
                ok = tar.returncode == 0 and subprocess.run(['tar', '-x', '-C', tmp], input=tar.stdout).returncode == 0
    if not ok:
        shutil.rmtree(tmp, ignore_errors=True)
        tmp = tempfile.mkdtemp()
        ok = subprocess.run(['git', *CRED, 'clone', '-q', '--depth', '1', repo or STAGE_REPO, tmp]).returncode == 0
    src = os.path.join(tmp, 'preview')
    if ok and os.path.isdir(src):
        shutil.copytree(src, os.path.join(live, 'preview'), dirs_exist_ok=True)
        print('kept staging previews:', ', '.join(sorted(os.listdir(src))))
    shutil.rmtree(tmp, ignore_errors=True)


def work_folder(keep=False):
    """The folder the live site is copied into. A copy is several hundred megabytes, so it is removed when the run ends,
    also a failed one. A dry run keeps it, because it prints its path to look at."""
    tmp = tempfile.mkdtemp(prefix='ows-ship-')
    if not keep:
        atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    return tmp


def push_stage(live, head, repo=None):
    """One fresh commit with the whole overlaid site, force-pushed, so the staging repo never grows a history."""
    repo = repo or STAGE_REPO
    cache = stage_copy(repo)
    shutil.rmtree(os.path.join(live, '.git'))
    keep_previews(live, cache, repo)
    mark_staging(live)
    run('git', 'init', '-q', '-b', 'main', cwd=live)
    if cache:  # git then knows which files staging already has, and the push carries only the rest
        with open(os.path.join(live, '.git', 'objects', 'info', 'alternates'), 'w') as f:
            f.write(os.path.join(os.path.abspath(cache), 'objects') + '\n')
    run('git', 'add', '-A', cwd=live)
    run('git', '-c', 'user.name=Open Scripture Systems', '-c', 'user.email=VadneyK@users.noreply.github.com', 'commit', '-q', '-m',
        'staging of gospelingo-and-open-word %s' % head[:7], cwd=live)
    run('git', *CRED, 'push', '-q', '--force', repo, 'main', cwd=live)
    pushed = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=live, capture_output=True, text=True).stdout.strip()
    if repo != STAGE_REPO:
        return pushed
    env = gh_env()
    if subprocess.run(['gh', 'api', 'repos/%s/pages' % STAGE_SLUG], capture_output=True, env=env).returncode:
        run('gh', 'api', '-X', 'POST', 'repos/%s/pages' % STAGE_SLUG, '-f', 'source[branch]=main', '-f', 'source[path]=/')
    return pushed


# The Actions runs that deploy a Pages push: GitHub's own run for a branch-served site, and our workflow once a repo's
# Pages source is "GitHub Actions" (PAGES_WORKFLOW below).
PAGES_RUN = ('pages build and deployment', 'OSS pages deploy')

# Pages from an Actions artifact (2026-12-09, master decision on the YouVersion key): the built site is still committed
# to the repo as before, but with a placeholder where the YouVersion app key goes; this workflow, kept in each site repo,
# swaps the placeholder for the repo secret YVP_APP_KEY in the copy it deploys, so the key is in no commit. A release
# adds it only to a repo whose Pages source is already "GitHub Actions" (pages_mode), since on a branch-served repo the
# run would fail its deploy step and read as a failed release.
PAGES_WORKFLOW = '''name: OSS pages deploy
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  # Two jobs, as GitHub's own Pages starter workflows do: deploy-pages lists the run's artifacts once, and right after an
  # upload in the same job that list can still be empty ("No artifacts named github-pages", 2026-12-10, twice in a row;
  # actions/deploy-pages#451). A separate job starts only after the upload job has finished.
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: YouVersion app key into yv/config.js from the repo secret (never committed)
        env:
          YVP_APP_KEY: ${{ secrets.YVP_APP_KEY }}
        run: |
          if [ -f yv/config.js ] && [ -n "$YVP_APP_KEY" ]; then
            python3 -c "import os, pathlib; p = pathlib.Path('yv/config.js'); p.write_text(p.read_text().replace('__OWS_YVP_APP_KEY__', os.environ['YVP_APP_KEY']))"
          fi
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: .
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
'''


def clone_live(dest):
    """A checkout of the live site as it is now (origin/main, three commits deep).

    The site repo is large (about 250 MB to download), and a release makes this checkout up to three times (dry run,
    staging, release); on 2026-12-09 one download took 8 to 20 minutes. With OWS_SITE_CACHE=<dir> a bare copy is kept
    there: each run fetches only what changed since the last one and makes the checkout from the copy on disk. The
    checkout must be exactly the commit the server has, or the copy is set aside and the site is downloaded as before."""
    cache = os.path.expanduser(os.environ.get('OWS_SITE_CACHE') or '')
    if cache:
        try:
            if os.path.isfile(os.path.join(cache, 'HEAD')):
                run('git', *CRED, 'fetch', '-q', '--depth', '3', REPO, '+refs/heads/main:refs/heads/main', cwd=cache)
            else:
                os.makedirs(os.path.dirname(cache) or '.', exist_ok=True)
                run('git', *CRED, 'clone', '-q', '--bare', '--depth', '3', REPO, cache)
            run('git', 'clone', '-q', '--depth', '3', '--branch', 'main', 'file://' + cache, dest)
            run('git', 'remote', 'set-url', 'origin', REPO, cwd=dest)
            want = subprocess.run(['git', *CRED, 'ls-remote', REPO, 'refs/heads/main'], capture_output=True, text=True).stdout.split()
            have = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=dest, capture_output=True, text=True).stdout.strip()
            if want and want[0] == have:
                print('live site checkout from the kept copy at', have[:7], flush=True)
                return
            print('the kept copy is not at the live commit (%s, live %s): downloading the site instead' % (have[:7], (want or ['?'])[0][:7]), flush=True)
        except subprocess.CalledProcessError as e:
            print('the kept copy of the site could not be used (%s): downloading the site instead' % e, flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    run('git', *CRED, 'clone', '-q', '--depth', '3', REPO, dest)


def pages_mode(slug):
    """'workflow' when the repo's Pages source is GitHub Actions, 'legacy' when it serves a branch, '' if unknown."""
    r = subprocess.run(['gh', 'api', 'repos/%s/pages' % slug, '--jq', '.build_type'], capture_output=True, text=True, env=gh_env())
    return r.stdout.strip() if r.returncode == 0 else ''


def add_workflow(top):
    os.makedirs(os.path.join(top, '.github', 'workflows'), exist_ok=True)
    with open(os.path.join(top, '.github', 'workflows', 'oss-pages.yml'), 'w') as f:
        f.write(PAGES_WORKFLOW)
    print('pages: deploy from Actions (the YouVersion key comes from the repo secret at deploy time)')


def pages_verdict(sha, latest, runs):
    """Whether GitHub Pages has built this commit: True (built), False (errored) or None (not yet, keep waiting). A pure
    function of two answers, so it is tested without the network.
    latest: the builds API's latest build as (commit, status), or None. It is the first signal.
    runs: the Actions runs of the repo (dicts with name, head_sha, status, conclusion, and created_at or run_number).
    The builds API can file the build of a push under the commit before it (2026-12-08: the build of 10f7d25 was filed
    under 280b7f8 while its Actions run had succeeded in about a minute, and the release was rolled back after 25 minutes),
    so a successful "pages build and deployment" run for this head sha also counts as built. Only a run that concludes
    failure counts as errored; cancelled alone does not, since a later push can cancel it."""
    if latest and len(latest) == 2 and latest[0] == sha:
        if latest[1] == 'built':
            return True
        if latest[1] == 'errored':
            return False
    mine = [r for r in runs or [] if r.get('name') in PAGES_RUN and r.get('head_sha') == sha]
    if any(r.get('status') == 'completed' and r.get('conclusion') == 'success' for r in mine):
        return True
    mine.sort(key=lambda r: (r.get('created_at') or '', r.get('run_number') or 0))
    if mine and mine[-1].get('status') == 'completed' and mine[-1].get('conclusion') == 'failure':
        return False
    return None


def wait_for_pages(sha, minutes=25, slug=LIVE_SLUG):
    """True once GitHub Pages reports a finished build of this commit; False if it errors or takes too long. Each poll reads
    the builds API and the Actions runs for this head sha; pages_verdict decides."""
    env = gh_env()
    end = time.time() + minutes * 60
    while time.time() < end:
        time.sleep(20)
        r = subprocess.run(['gh', 'api', 'repos/%s/pages/builds/latest' % slug, '--jq', '.commit + " " + .status'],
                           capture_output=True, text=True, env=env)
        got = r.stdout.split()
        a = subprocess.run(['gh', 'api', 'repos/%s/actions/runs?head_sha=%s&per_page=50' % (slug, sha), '--jq', '.workflow_runs'],
                           capture_output=True, text=True, env=env)
        try:
            runs = json.loads(a.stdout) if a.returncode == 0 and a.stdout.strip() else []
        except ValueError:
            runs = []
        done = pages_verdict(sha, tuple(got) if len(got) == 2 else None, runs if isinstance(runs, list) else [])
        if done is True:
            print('pages built', sha[:7], flush=True)
            return True
        if done is False:
            print('pages build errored for', sha[:7], flush=True)
            return False
    print('pages did not finish building', sha[:7], 'in', minutes, 'minutes', flush=True)
    return False


T0 = time.time()


def mark(what):
    """One line per finished step with the minutes since the start, so a slow step shows in the log."""
    print('[%4.1f min] %s' % ((time.time() - T0) / 60, what), flush=True)


def main():
    dry = '--dry-run' in sys.argv
    stage = '--stage' in sys.argv
    if not dry and not stage and os.environ.get('OWS_SHIP') != 'yes':
        sys.exit('refusing: a release needs OWS_SHIP=yes (set it only after Kentaro approved what is new on the site)')
    src = git_out('rev-parse', 'HEAD') if dry else clean_head()
    if not dry and not stage:
        check_staged(src)
    # Kentaro chose on 2026-11-17 (card 17, A) to publish the draft links labelled, so a release keeps them unless OWS_DRAFT=0;
    # a release without them would replace the live workspace and drop them silently. They are off until the reader
    # turns them on (site_parts.build_workspace), and the banner then says they are an unchecked machine draft.
    draft = [] if os.environ.get('OWS_DRAFT') == '0' else ['--draft']
    for t in filter(None, os.environ.get('OWS_WITH', '').split(',')):  # held texts Kentaro approved, e.g. OWS_WITH=denmo
        draft += ['--with', t]
    if os.environ.get('OWS_WORKSPACE') == 'no':  # fixes to pages that are already public; the workspace is not released
        draft = ['--no-workspace']
    elif os.environ.get('OWS_JA'):  # the workspace's Japanese text, for example OWS_JA=bungo to leave the Kougo-yaku out
        draft += ['--ja', os.environ['OWS_JA']]
    run(sys.executable, 'scripts/build_site.py', *draft)
    if os.environ.get('OWS_CHECKED') == '1' and draft == ['--draft']:
        # make stage and make ship have just run the same tests on the same build (make pages builds with --draft too)
        print('tests: passed a moment ago in make check on the same build, not run twice')
    else:
        run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests')
    run(sys.executable, 'scripts/check_design.py', '--require-site')  # every page built for release has the EN / JA / larger text controls
    mark('built and tested')
    tmp = work_folder(keep=dry)
    live = os.path.join(tmp, 'site')
    clone_live(live)
    run(sys.executable, 'scripts/site_overlay.py', live)
    if pages_mode(STAGE_SLUG if stage else LIVE_SLUG) == 'workflow':
        add_workflow(live)
    # OWS_REMOVE=demo takes a folder off the live site on purpose (Kentaro, 2026-11-23: the demo videos come down until the
    # professor has seen them). Only the named paths may be deleted; any other deletion still stops the release.
    removed = [p for p in os.environ.get('OWS_REMOVE', '').split(',') if p]
    for p in removed:
        if os.path.exists(os.path.join(live, p)):
            run('git', 'rm', '-r', '-q', p, cwd=live)
    mark('live site copied and overlaid')
    msg = os.environ.get('OWS_MESSAGE') or 'Study Workspace on the site, one navigation'
    run('git', 'add', '-A', cwd=live)
    run('git', '--no-pager', 'diff', '--cached', '--shortstat', cwd=live)
    deleted = subprocess.run(['git', 'diff', '--cached', '--name-only', '--diff-filter=D'], cwd=live, capture_output=True, text=True).stdout.split()
    deleted = [d for d in deleted if not any(d == p or d.startswith(p.rstrip('/') + '/') for p in removed)]
    assert not deleted, ('a release never deletes a page', deleted[:5])
    # the files that differ from the live site: stage_layout.py looks only at the pages these touch
    names = subprocess.run(['git', '-c', 'core.quotepath=off', 'diff', '--cached', '--name-only'], cwd=live, capture_output=True, text=True).stdout
    os.makedirs(os.path.join(ROOT, 'preview'), exist_ok=True)
    with open(os.path.join(ROOT, 'preview', 'changed.txt'), 'w', encoding='utf8') as f:
        f.write(names)
    if dry:
        print('dry run: nothing pushed. Checkout with the changes staged:', live)
        return
    if stage:
        pushed = push_stage(live, src)
        mark('pushed to staging')
        ok = wait_for_pages(pushed, slug=STAGE_SLUG)
        mark('staging pages built')
        for _ in range(20 if ok else 0):
            time.sleep(15)
            ok = subprocess.run([sys.executable, 'scripts/check_links.py', '--site', STAGE_SITE, '--all', '--after', msg],
                                cwd=ROOT).returncode == 0
            if ok:
                break
        if not ok:
            sys.exit('staging check failed (staging is not live, nothing to roll back): ' + STAGE_SITE)
        mark('staging links checked')
        with open(record_path(), 'w') as f:
            json.dump({'sha': src, 'flags': flags(), 'time': time.strftime('%Y-%m-%d %H:%M %Z'), 'site': STAGE_SITE}, f)
        print('staged %s at %s and every permanent link answers there' % (src[:7], STAGE_SITE))
        return
    if not names.strip():  # a release of checks or tests only: the live site already has every file (2026-12-15, train 18)
        print('the live site already matches this build: nothing to push')
        return
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=live, capture_output=True, text=True).stdout.strip()
    run('git', '-c', 'user.name=Open Scripture Systems', '-c', 'user.email=VadneyK@users.noreply.github.com', 'commit', '-q', '-m',
        msg, cwd=live)
    run('git', *CRED, 'push', '-q', 'origin', 'main', cwd=live)
    pushed = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=live, capture_output=True, text=True).stdout.strip()
    mark('pushed to the live site')
    ok = wait_for_pages(pushed)  # the live check must run against the new version, not the one still being served
    for _ in range(20 if ok else 0):
        time.sleep(15)
        if subprocess.run([sys.executable, 'scripts/check_links.py'] + ([] if os.environ.get('OWS_WORKSPACE') == 'no' else ['--all']) + ['--after', msg], cwd=ROOT).returncode == 0:
            ok = True
            break
    mark('live pages built and links checked')
    if not ok:
        print('live check failed: rolling back to', head)
        run('git', 'revert', '--no-edit', 'HEAD', cwd=live)
        run('git', *CRED, 'push', '-q', 'origin', 'main', cwd=live)
        sys.exit(1)
    print('released and every permanent link answers')


if __name__ == '__main__':
    main()

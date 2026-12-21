"""The parts of docs/REDEMPTIVE-DESIGN.md that a script can check. Run by make check (unittest discover).

1. Rest, no shame (principle 2) and serve the person (1): the interface copy, in English and Japanese, has no streak to
   lose, no guilt for a missed day, no false urgency, and no points, XP or leaderboards.
2. Rest (2): no page asks for notification or push permission.
3. Steward data (4): no tracker or analytics host, and no script or stylesheet loaded from another site. The web fonts
   are the site's own copies (frontends/fonts, scripts/fetch_fonts.py), so no font host sees a visit.
4. Open to every body (6): every image has alt (alt="" for decoration), and every file that animates honours
   prefers-reduced-motion; the tokens keep the reduced-motion rule.
5. The doc and the pull request checklist exist and name every principle.

Only interface sources are read (the group's pages, tool templates, the apps' own files, the Japanese strings, the shared
chrome). Bible text and other data are never read: Scripture says "lost" and "streaked", and that is not our copy. The
built pages in site/ are read too when they exist."""
import glob, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
DOC = os.path.join(ROOT, 'docs', 'REDEMPTIVE-DESIGN.md')
TEMPLATE = os.path.join(ROOT, '.github', 'pull_request_template.md')

UI_GLOBS = ['frontends/home/*.html', 'frontends/*/template.html', 'frontends/*/index.html', 'frontends/*/*.css',
            'frontends/*/*.js', 'frontends/i18n/*.json', 'design/*.html', 'design/*.css', 'scripts/site_parts.py',
            'scripts/build_site.py', 'scripts/build_tract.py', 'scripts/build_public_review.py']
SKIP = re.compile(r'(^|/)(vendor|data|dist|node_modules)/|\.min\.js$|/fsrs\.js$|/wanakana')

GUILT_EN = re.compile(
    r"\bstreaks?\b|don'?t break (?:the|your) (?:chain|streak)|(?:you(?:'ll| will)|or) lose (?:your )?(?:progress|streak|hearts?|lives)"
    r"|\byou missed (?:a day|yesterday|your)|\byou haven'?t (?:practi[cs]ed|studied|read)|\b(?:hearts?|lives) left\b"
    r"|\bleaderboards?\b|\bXP\b|\bleagues?\b|\blast chance\b|(?<!no )\bhurry\b|\bonly \d+ (?:hours?|minutes?|spots?) left\b", re.I)
GUILT_JA = re.compile(r'連続記録|ストリーク|記録が途切れ|途切れてしまい|サボ|ランキング|リーダーボード|残りわずか|急いで|今すぐ戻')
PUSH = re.compile(r'Notification\.requestPermission|new Notification\(|pushManager\.subscribe|PushManager')
TRACKERS = re.compile(
    r'google-analytics\.com|googletagmanager\.com|gtag\(|doubleclick\.net|facebook\.net|connect\.facebook|plausible\.io'
    r'|hotjar\.com|mixpanel\.com|cdn\.segment\.(?:com|io)|clarity\.ms|matomo\.(?:js|php|cloud)|posthog\.com|amplitude\.com'
    r'|fullstory\.com|heapanalytics\.com|cdn\.mxpnl|stats\.wp\.com|analytics\.tiktok|snap\.licdn|static\.ads-twitter', re.I)
OUTSIDE_SCRIPT = re.compile(r'<script\b[^>]*\bsrc=["\'](?:https?:)?//([^/"\']+)', re.I)
OUTSIDE_STYLE = re.compile(r'<link\b[^>]*\brel=["\']stylesheet["\'][^>]*\bhref=["\'](?:https?:)?//([^/"\']+)'
                           r'|<link\b[^>]*\bhref=["\'](?:https?:)?//([^/"\']+)[^>]*\brel=["\']stylesheet', re.I)
# The one outside script: Cloudflare Web Analytics, page visit counts without cookies (Kentaro, 2026-12-15:
# "ok yeah do this for free"; tests/test_analytics.py keeps it off pages that show YouVersion text).
SCRIPT_HOSTS = {'static.cloudflareinsights.com'}
STYLE_HOSTS = set()  # none: the fonts are served from the site (was known gap 2 in docs/REDEMPTIVE-DESIGN.md)
IMG = re.compile(r'<img\b[^>]*>', re.I)
MOTION = re.compile(r'@keyframes|\banimation\s*:\s*(?!none)|\btransition\s*:\s*(?!none)|scroll-behavior\s*:\s*smooth', re.I)
PRINCIPLES = ['Serve the person', 'Rest', 'Every word true', 'Steward', 'Protect the vulnerable', 'Open to every body',
              'Toward people', 'steward']


def ui_files():
    seen = []
    for pat in UI_GLOBS:
        for p in sorted(glob.glob(os.path.join(ROOT, pat))):
            r = os.path.relpath(p, ROOT).replace(os.sep, '/')
            if r not in seen and not SKIP.search(r):
                seen.append(r)
    return seen


def built_pages():
    if not os.path.exists(os.path.join(SITE, 'index.html')):
        return []
    out = []
    for r, ds, fs in os.walk(SITE):
        rel = os.path.relpath(r, SITE).replace(os.sep, '/')
        if SKIP.search(rel + '/') or rel.startswith('brand'):
            ds[:] = []
            continue
        out += [os.path.relpath(os.path.join(r, f), ROOT) for f in fs if f.endswith('.html')]
    return out


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf8') as f:
        return f.read()


def near(text, m):
    return text[max(0, m.start() - 40):m.end() + 40].replace('\n', ' ')


class RedemptiveDesignTests(unittest.TestCase):
    def test_no_streak_guilt_urgency_or_points_in_the_copy(self):
        hits = []
        for f in ui_files():
            text = read(f)
            for m in list(GUILT_EN.finditer(text)) + list(GUILT_JA.finditer(text)):
                hits.append('%s: ...%s...' % (f, near(text, m)))
        self.assertEqual(hits, [], 'docs/REDEMPTIVE-DESIGN.md, principles 1 and 2')

    def test_no_page_asks_for_notifications(self):
        hits = ['%s: %s' % (f, m.group(0)) for f in ui_files() for m in PUSH.finditer(read(f))]
        self.assertEqual(hits, [], 'docs/REDEMPTIVE-DESIGN.md, principle 2: the tool waits to be opened')

    def test_no_trackers_and_no_outside_scripts(self):
        hits = []
        for f in ui_files() + built_pages():
            text = read(f)
            hits += ['%s: tracker %s' % (f, m.group(0)) for m in TRACKERS.finditer(text)]
            hits += ['%s: script from %s' % (f, m.group(1)) for m in OUTSIDE_SCRIPT.finditer(text) if m.group(1) not in SCRIPT_HOSTS]
            for m in OUTSIDE_STYLE.finditer(text):
                host = m.group(1) or m.group(2)
                if host not in STYLE_HOSTS:
                    hits.append('%s: stylesheet from %s' % (f, host))
        self.assertEqual(hits, [], 'docs/REDEMPTIVE-DESIGN.md, principle 4')

    def test_every_image_has_alt(self):
        hits = []
        for f in ui_files() + built_pages():
            if not f.endswith(('.html', '.py', '.js')):
                continue
            text = read(f)
            hits += ['%s: %s' % (f, m.group(0)[:120]) for m in IMG.finditer(text) if not re.search(r'\balt\s*=', m.group(0))]
        self.assertEqual(hits, [], 'docs/REDEMPTIVE-DESIGN.md, principle 6: alt="" for an image that is only decoration')

    def test_motion_honours_reduced_motion(self):
        self.assertRegex(read('design/tokens.css'), r'prefers-reduced-motion:\s*reduce\)\s*\{[^}]*--motion-fast:\s*0')
        hits = [f for f in ui_files() if f.endswith(('.html', '.css')) and MOTION.search(read(f))
                and 'prefers-reduced-motion' not in read(f)]
        self.assertEqual(hits, [], 'docs/REDEMPTIVE-DESIGN.md, principle 6: add a prefers-reduced-motion rule beside the animation')

    def test_the_principles_and_the_checklist_are_there(self):
        doc, tpl = read(DOC), read(TEMPLATE)
        for word in PRINCIPLES:
            self.assertIn(word.lower(), doc.lower())
            self.assertIn(word.lower(), tpl.lower())
        self.assertIn('docs/REDEMPTIVE-DESIGN.md', tpl)


if __name__ == '__main__':
    unittest.main()

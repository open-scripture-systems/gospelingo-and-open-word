"""Checks on the built public site in site/: what a first-time visitor depends on."""
import json, os, re, shutil, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
GROUP = ['', 'workshop', 'join']  # the group home at the site root, the workshop's list of tools, and Join us
LAB = ['lab', 'lab/translation-benchmark', 'lab/translation-system']  # beta projects, each marked under construction
TOOLS = ['compare', 'reader', 'word-study', 'hebrew', 'wheel', 'companion', 'workbench', 'lens', 'finder', 'factbook']


def page(folder=''):
    with open(os.path.join(SITE, folder, 'index.html'), encoding='utf8') as f:
        return f.read()


BUILT = os.path.exists(os.path.join(SITE, 'index.html'))  # site/ is a gitignored build output


@unittest.skipUnless(BUILT, 'site/ not built; run scripts/build_site.py')

def no_example(s):
    """A page without the one example the Join page may give of a way of life (tests/test_no_church_names.py, Kentaro
    2026-12-14): the paragraph that links to acts2.network/way-of-life. Every other mention is still refused."""
    return re.sub(r'<p>[^<]*<a href="https://acts2\.network/way-of-life">[^<]*</a>[^<]*</p>', '', s)

class SiteTests(unittest.TestCase):
    def test_no_built_page_links_to_linkedin(self):
        # Kentaro, 2026-12-17: "we are no longer doing linkedin"
        for dirpath, _, names in os.walk(SITE):
            for n in names:
                if n.endswith(('.html', '.xml', '.json', '.txt', '.webmanifest')):
                    with open(os.path.join(dirpath, n), encoding='utf8', errors='ignore') as f:
                        self.assertNotIn('linkedin.com', f.read(), os.path.join(dirpath, n))
        self.assertFalse(os.path.exists(os.path.join(SITE, 'brand', 'linkedin')))

    def test_home_says_free_and_open_before_the_tools(self):
        s = page('workshop')
        # 2026-12-14: Open Word is the study space; the single tools left this page for tools/
        self.assertLess(s.index('<strong>A free study space'), s.index('Looking for a single tool?'))
        self.assertIn('Every source and its licence', s.split('<strong>A free study space', 1)[1].split('</p>', 1)[0])
        self.assertNotIn('class="tool"', s)
        self.assertNotIn('Single tools', s)
        self.assertIn('are multilingual tools of Open Scripture Systems. They are on the <a href="../tools/">Tools page</a>.', s)

    def test_home_is_the_short_walk_and_offers_the_long_page(self):
        # 2026-12-07: the home page is Glance, told with pictures and few words; the long text is read/
        home, read = page(), page('read')
        body = home.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        # 2026-12-14 redesign (the group's owner: "bubbly, weak, and unprofessional", "turn it into a professional digital
        # ministry group"): the home page is a stack of bands. It opens with the one sentence that says what the group
        # is, one main button (Join us) and a text link down to the products; the marks, the "What is inside" details and
        # the three drawings left the page, so the assertions about them left this test.
        self.assertIn('<h1 class="ows-statement-h">A digital software and language ministry group, building open source tools '
                      'to equip the body of Christ to connect across language barriers.</h1>', body)
        # 2026-12-23: no applications for now, so the main button leads to the products and the link beside it to feedback
        self.assertIn('<a class="ows-btn ows-btn-main" href="#glance">See what we are building</a><a class="ows-go" href="./join/#form">Send feedback</a>', body)
        self.assertLess(body.index('href="#glance"'), body.index('id="glance"'))  # the choice comes first
        self.assertEqual(body.count('<li class="ows-product">'), 2)  # two beta products only
        self.assertEqual(body.count('class="ows-btn ows-btn-main"'), 2)  # one main action at the top, How to send feedback on the signal band
        self.assertIn('id="projects"', body)
        for href in ('./learn/', './workspace/', './join/#form', './join/#propose', './sources/'):
            self.assertIn('href="%s"' % href, body, href)
        self.assertGreater(body.rindex('href="./read/"'), body.index('id="find"'))  # at its end it offers Read
        # each product is shown by a real picture of its own screen, taken from the built site, in the page's language
        for shot, href, name in (('gospelingo', './learn/', 'Gospelingo'), ('openword', './workspace/', 'Open Word')):
            for lang in ('en', 'ja'):
                self.assertIn('src="./shots/%s-%s.webp" width="1200" height="750"' % (shot, lang), body)
                self.assertGreater(os.path.getsize(os.path.join(SITE, 'shots', '%s-%s.webp' % (shot, lang))), 10000)
            self.assertIn('<h3><a href="%s">%s</a>' % (href, name), body)
        # the call the owner asked for, over the ring, and one verse to try in place
        for line in ('Break down the Jericho walls.', 'Break down the language barriers.', 'Connect the body of Christ.'):
            self.assertIn('<span>%s</span>' % line, body)
        self.assertEqual(body.count('<button type="button" class="ows-il-w"'), 17)  # John 1:1, one button per Greek word
        for s in (body, read):  # the groups we work beside, and where else to find us
            self.assertIn('<a href="https://faithtech.com">FaithTech</a> and <a href="https://un-dark.io/">Un-dark</a>', s)  # Kentaro, 2026-12-07: "keep Undark on the site"
            # the other sites' own marks, each with its name as text and a name for screen readers
            self.assertIn('href="https://github.com/open-scripture-systems" aria-label="Open Scripture Systems on GitHub"><svg class="ows-ic"', s)
            self.assertNotIn('linkedin.com', s)  # Kentaro, 2026-12-17: "we are no longer doing linkedin"
            self.assertIn('<span>GitHub</span>', s)
        for folder in ('join', 'workshop', 'reader', 'sources'):  # and in the footer of every page
            self.assertIn('aria-label="Open Scripture Systems on GitHub"', page(folder).split('<footer', 1)[1], folder)
        self.assertIn('href="../#glance"', read)
        seen = re.sub(r'<svg.*?</svg>|<script.*?</script>|<ol class="ows-il-words".*?</ol>', ' ', body, flags=re.S)  # what a visitor reads, without the verse's words
        # nor the wall's: its ring, stream and bricks are a drawing made of words (aria-hidden, scripts/home_wall.py)
        self.assertEqual(seen.count('aria-hidden="true" translate="no">'), 2)
        seen = re.sub(r'<div class="ows-wall-(?:ring|stream|bricks)".*?(?=\n    <div)', ' ', seen, flags=re.S)
        words = len(re.sub(r'<[^>]+>', ' ', seen).split())
        self.assertLess(words, 620, words)  # 2026-12-14 redesign: the page now carries how we work and the ways to join, each in a line or two
        # 2026-12-17, the group's owner: "Make sure you make everything multilingual ... low-commitment internships for
        # college students and, in between work, people": the goal in many languages and the internships, one line each
        for name in ('mark-g.svg', 'mark-g-dark.svg', 'mark-o.svg', 'mark-o-dark.svg'):
            self.assertTrue(os.path.exists(os.path.join(SITE, 'brand', name)), name)
        # someone who arrives on Join us (the printed QR codes lead there) is offered the same two paths
        join = no_example(page('join')).split('<div class="wrap"', 1)[1]
        self.assertLess(join.index('href="../#glance"'), join.index('id="decides"'))
        self.assertLess(join.index('href="../read/"'), join.index('id="decides"'))
        for word in ('consult', 'Kentaro', 'Vadney', 'Acts 2', 'Acts2', 'Gracepoint', '@gmail', 'mailto:', '\u2014', '\u2013'):
            self.assertNotIn(word, body, word)

    def test_beta_products_tools_and_projects_are_three_designations_and_each_item_is_in_one(self):
        # 2026-12-14: three designations. Beta products (Open Word, Gospelingo) on the home page, the simple tools on
        # tools/, the in-depth work in progress on projects/. Nothing is called a finished product, and no item is in two.
        home, tools, projects = page(), page('tools'), page('projects')
        body = home.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        self.assertLess(body.index('>Beta products</h2>'), body.index('<h2 id="tools">Tools</h2>'))
        self.assertLess(body.index('<h2 id="tools">'), body.index('<h2 id="work">Projects</h2>'))
        self.assertLess(body.index('<h2 id="work">'), body.index('id="path"'))
        self.assertIn('we have no finished products yet', body)
        self.assertEqual(body.count('<span class="ows-label ows-label-beta">Beta</span>'), 2)
        self.assertIn('href="./tools/">All tools</a>', body)
        self.assertIn('href="./projects/">All projects</a>', body)
        tbody = tools.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        pbody = projects.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        ids = re.findall(r'<h2 id="([a-z]+)">', tbody)
        self.assertEqual(ids, ['read', 'word', 'passage', 'share', 'check'])
        pids = re.findall(r'<h2 id="([a-z]+)">', pbody)
        self.assertEqual(pids, ['translation', 'languages'])
        for chip in re.findall(r'href="\./tools/#([a-z]+)"', body):
            self.assertIn(chip, ids)
        for chip in re.findall(r'href="\./projects/#([a-z]+)"', body):
            self.assertIn(chip, pids)
        links = re.findall(r'<a class="ows-card" href="\.\./([^"]+)">', tbody)
        plinks = re.findall(r'<a class="ows-card" href="\.\./([^"]+)">', pbody)
        # 2026-12-14: 15 tools, not 14. The Screen Guide (screen-guide/) joined Tools under "Read and compare" on the
        # owner's decision of that day to publish it as a tool with a line that it is not affiliated with The Chosen.
        self.assertEqual(len(links), 15)
        self.assertEqual(len(plinks), 5)
        self.assertEqual(len(set(links + plinks)), 20)  # each item once, in one place
        self.assertIn('screen-guide/', links)
        self.assertNotIn('screen-guide', pbody + body)  # a tool only: not a project, not on the home page
        for href in links + plinks:  # only pages this build made: nothing that is not there yet, and no outside address
            self.assertTrue(os.path.exists(os.path.join(SITE, href.split('?')[0], 'index.html')), href)
            self.assertNotIn(href.split('?')[0], ('learn/', 'workspace/') if href in links else ('learn/',))  # the beta products are not tools
        for t in TOOLS:
            self.assertIn(t + '/', links)
        for p in ('lab/translation-system/', 'lab/translation-benchmark/', 'languages/', 'jpnm-review/'):
            self.assertIn(p, plinks)
        self.assertNotIn('claude.ai', tbody + pbody)
        self.assertIn('href="../#projects"', tbody)  # back to the two beta products
        self.assertIn('href="../projects/"', tbody)
        self.assertIn('href="../tools/"', pbody)
        self.assertIn('href="../sources/"', tbody)  # the licences, stated once
        self.assertIn('href="../sources/"', pbody)

    def test_the_ring_turns_once_and_not_at_all_with_less_motion(self):
        # 2026-12-17, the group's owner: "Get rid of the pause ring button ... get rid of the random ring on the bottom ...
        # put the ring across the website". The home page's large ring is the ring thread now: one ring behind the statement
        # of the landing page, which never moves on its own (it turns only with the scroll), so it has no pause button.
        # The horizon of the gallery is the only loop left, with its own pause button.
        home = page()
        self.assertNotIn('class="ows-orbit-pause"', home)
        self.assertNotIn('class="ows-wall-ring"', home)
        self.assertNotIn(' data-ows-loop', home)
        comp = open(os.path.join(ROOT, 'design', 'components.css'), encoding='utf8').read()
        self.assertIn('mask: var(--ring-day, linear-gradient(transparent, transparent))', comp)  # no ring var, nothing drawn
        self.assertIn('animation-timeline: scroll(root block)', comp)
        self.assertRegex(comp, r'@supports \(animation-timeline: scroll\(\)\) \{ @media \(prefers-reduced-motion: no-preference\)')
        css = open(os.path.join(ROOT, 'design', 'motion.css'), encoding='utf8').read()
        self.assertEqual(css.count('infinite'), 1)  # nothing else loops
        self.assertIn('.ows-orbit.is-paused .ows-orbit-turn, .ows-orbit.is-away .ows-orbit-turn { animation-play-state: paused; }', css)
        self.assertRegex(css.split('prefers-reduced-motion: reduce', 1)[1], r'\.ows-orbit-turn,[^{]*\{ animation: none; \}')
        if BUILT:  # 2026-12-17, later: "put it in pages where there is just big marketing words ... detail pages have none"
            s = page('')
            self.assertIn(':root { --ring-day: url(./rings/ring-en.svg); }', s)
            self.assertIn('html:lang(ja), html.owsja { --ring-day: url(./rings/ring-ja.svg); }', s)
            for folder in ('tools', 'projects', 'join', 'reader', 'lab/translation-system', 'sources', 'learn', 'gospel-japanese', 'workspace'):
                self.assertNotIn('--ring-day: url(', page(folder), folder)
        # the ring is drawn by the landing page's body only, and only its statement's band is clear over it
        self.assertIn('.ows-home::before { content: ""; position: fixed; z-index: -1;', comp)
        self.assertNotIn('.ows-page::before', comp)
        # every other ring carries ows-ring and makes one turn under a pointer; no page opens with a turn now
        self.assertNotIn('ows-ring-open"', home + page('read') + page('workshop') + page('reader') + page('workspace'))
        self.assertIn('.ows-ring img, .ows-ring.ows-ring-open img { animation: none; transition: none; }', css.split('prefers-reduced-motion: reduce', 1)[1])
        tokens = open(os.path.join(ROOT, 'design', 'tokens.css'), encoding='utf8').read()
        self.assertRegex(tokens, r'--motion-turn:\s*4s')  # under the five seconds of WCAG 2.2.2
        self.assertRegex(tokens, r'prefers-reduced-motion:\s*reduce\)\s*\{[^}]*--motion-turn:\s*0')

    def test_every_ring_turns_under_a_pointer_and_its_letter_stays_upright(self):
        # 2026-12-14, the group's owner: "make all the rings rotate on hover too ... all of them everywhere wherever
        # they are". One class, ows-ring, on the element around every ring image; the rules are in motion.css only.
        css = open(os.path.join(ROOT, 'design', 'motion.css'), encoding='utf8').read()
        move, less = css.split('prefers-reduced-motion: reduce', 1)
        self.assertIn('.ows-ring img { transition: transform var(--motion-turn) ease-in-out; }', move)
        turn = re.search(r'\n(\.ows-ring:hover img,[^{]*)\{ transform: rotate\(360deg\); \}', move).group(1)
        for sel in ('.ows-ring:hover img', '.ows-ring:active img', '.ows-ring:focus-visible img', 'a:hover .ows-ring img',
                    'a:focus-visible .ows-ring img', 'button:hover .ows-ring img', 'button:focus-visible .ows-ring img',
                    '.brandname:hover .ows-ring img', '.ows-card:has(h3 a:focus-visible) .ows-ring img'):
            self.assertIn(sel, turn, sel)
        # with less motion asked for, the very same selectors are told not to move
        still = re.search(r'\n\s*(\.ows-ring:hover img,[^{]*)\{ transform: none; \}', less).group(1)
        self.assertEqual(re.sub(r'\s+', ' ', still).strip(), re.sub(r'\s+', ' ', turn).strip())
        self.assertNotIn('rotate(', less)
        for other in ('components.css', 'tokens.css'):  # the turn is written once
            self.assertNotIn('rotate(360deg)', open(os.path.join(ROOT, 'design', other), encoding='utf8').read(), other)
        home, shelf = page(), page('workshop')
        for folder in ('', 'read', 'join', 'workshop', 'reader', 'sources', 'tools', 'design', 'learn', 'workspace'):
            s = page(folder)
            imgs = re.findall(r'<img [^>]*brand/oss-mark-sm\.svg[^>]*>', s)
            self.assertTrue(imgs, folder)
            # every ring image on the page sits in an element that carries ows-ring: none is left that does not turn
            self.assertEqual(len(re.findall(r'<(?:p|picture) class="[^"]*\bows-ring\b[^"]*"[^>]*>(?:<picture>)?<source srcset="[^"]*brand/oss-mark-sm-dark\.svg"[^>]*><img [^>]*brand/oss-mark-sm\.svg', s)), len(imgs), folder)
            self.assertNotRegex(s, r'<img [^>]*brand/mark-[go]\.svg', folder)  # no page shows a mark whose letter would turn or whose ring would not
            if folder != 'workspace':  # the Study Workspace has its own bar and no footer
                self.assertRegex(s.split('<footer', 1)[1], r'<p class="a2foot a2by"><picture class="osslogo ows-ring"', folder)  # the footer mark
            if folder != 'workspace':  # 2026-12-14 redesign: the home page carries the site header like every page
                self.assertRegex(s.split('<nav class="a2bar"', 1)[1].split('</nav>', 1)[0], r'class="brandname"[^>]*><picture class="osslogo ows-ring"', folder)  # the header mark
        self.assertIn('class="wsbrand"', page('workspace'))
        self.assertRegex(page('workspace'), r'class="wsbrand"[^>]*><picture class="osslogo osslogo-ws ows-ring"')
        # 2026-12-14 redesign: the long page has no large ring of its own any more (the header carries the mark), and the
        # home page shows the two beta products by pictures of their screens, so the marks with a letter are on the
        # Open Word page and in the gallery; the home page's large ring is the horizon (the test above)
        self.assertNotIn('homelogo', page('read'))
        self.assertEqual(home.count('<span class="ows-ringmark">'), 0)
        self.assertEqual(page('design').count('<span class="ows-ringmark"><picture class="ows-ring">'), 2)
        self.assertIn('<p class="homelogo"><span class="ows-ringmark"><picture class="ows-ring"><source srcset="../brand/oss-mark-sm-dark.svg"', shelf)
        self.assertIn('<picture class="ows-ringmark-letter"><source srcset="../brand/letter-o-dark.svg" media="(prefers-color-scheme: dark)"><img src="../brand/letter-o.svg" width="112" height="112" alt="">', shelf)
        for s in (home, shelf):  # the layer rules reach both pages; the letter is never inside the part that turns
            self.assertIn('.ows-ringmark > .ows-ringmark-letter { position: absolute; inset: 0; pointer-events: none; }', s)
            self.assertNotRegex(s, r'class="[^"]*\bows-ring\b[^"]*"[^>]*>(?:<picture>)?<source srcset="[^"]*letter-')
        # the letter files are made by the build from the marks: one path each, on the mark's own drawing
        for letter in ('g', 'o'):
            for dark in ('', '-dark'):
                name = 'letter-%s%s.svg' % (letter, dark)
                with open(os.path.join(SITE, 'brand', name), encoding='utf8') as f:
                    svg = f.read()
                with open(os.path.join(ROOT, 'frontends', 'brand', 'mark-%s%s.svg' % (letter, dark)), encoding='utf8') as f:
                    mark = f.read()
                self.assertIn('viewBox="0 0 1000 1000"', svg, name)
                self.assertEqual(svg.count('<path '), 1, name)
                self.assertIn(re.search(r'<g fill="[^"]+"><path [^>]*/></g>', svg).group(0), mark, name)
                self.assertFalse(os.path.exists(os.path.join(ROOT, 'frontends', 'brand', name)), name)  # never a file to edit by hand

    def test_group_home_and_join_page_say_who_decides_and_name_no_person_or_church(self):
        home, join = page('read'), no_example(page('join'))  # the long page; the home page is the short one
        self.assertIn('href="../join/"', home)
        self.assertIn('href="../workshop/"', home)
        for s in (home, join):
            self.assertIn('Volunteers check and suggest. They do not change any translation.', s)
            self.assertIn('review committee is being formed', s)
            for word in ('Kentaro', 'Vadney', 'Acts 2', 'Acts2', 'Gracepoint', '@gmail', 'mailto:'):
                self.assertNotIn(word, s, word)
        for part in ('id="propose"', 'id="decides"', 'id="faith"', 'id="form"', 'the final authority for faith and life',
                     "Apostles' Creed and the Nicene Creed"):
            self.assertIn(part, join)
        # 2026-12-23: a small group does the work for now, so the page takes no applications and asks for feedback
        self.assertIn('<p>The work is done by a small group right now.</p>', join)
        self.assertIn('<p>Use the Feedback button in the corner of any page.</p>', join[join.index('<h2 id="form">Send feedback</h2>'):])
        for gone in ('__FORM__', 'Open the form', 'フォームを開く', 'form-en', 'form-ja'):
            self.assertNotIn(gone, page('join'), gone)
        self.assertFalse(os.path.exists(os.path.join(ROOT, 'frontends', 'join.json')))

    def test_no_page_offers_an_internship_or_takes_an_application(self):
        # 2026-12-23: closed for now. The address of the application is permanent, so it leads to the Join page
        for code in ('', 'ja/', 'es/', 'zh/', 'fr/'):
            with open(os.path.join(SITE, *(code + 'join/apply/index.html').split('/')), encoding='utf8') as f:
                s = f.read()
            self.assertIn('join/' + ('?lang=' + code[:-1] if code else ''), s)
            self.assertNotIn('<form', s)
        for folder in ('', 'join', 'read', 'why', 'languages', 'lessons', 'projects', 'revival'):
            body = page(folder).split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
            for word in ('internship', 'join/apply', './apply/', 'Apply ', 'application', '応募'):
                self.assertNotIn(word, body, (folder, word))
        for code in ('ja', 'es', 'zh', 'fr'):
            with open(os.path.join(ROOT, 'frontends', 'i18n', code + '.json'), encoding='utf8') as f:
                words = f.read()
            for word in ('internship', 'インターン', 'pasantía', '实习', 'stage bénévole'):
                self.assertNotIn(word, words, (code, word))

    def test_no_page_links_a_google_form_page(self):
        """The answers of the application and of the Feedback button go to Google Forms used only as stores (formResponse,
        posted by the page). No page sends a reader to a Google Form page itself (a viewform or forms.gle address)."""
        src = []
        for top in ('frontends/home', 'design'):
            for name in os.listdir(os.path.join(ROOT, top)):
                if name.endswith('.html') and name != 'updates.html':
                    src.append(os.path.join(ROOT, top, name))
        built = []
        for d, _, files in os.walk(SITE):
            if os.sep + 'data' in d:
                continue
            built += [os.path.join(d, f) for f in files if f.endswith('.html')]
        self.assertGreater(len(built), 50)
        page_url = re.compile(r'docs\.google\.com/forms/[^\s"\'<>]*/viewform|forms\.gle/')  # a comment may name the word (frontends/learn/common.js)
        for path in src + built:
            with open(path, encoding='utf8') as f:
                self.assertIsNone(page_url.search(f.read()), path)

    def test_group_home_starts_with_the_statement_and_cards_say_what_they_are(self):
        home, shelf = page('read'), page('workshop')  # since 2026-12-07 the statement and the cards are on read/
        body = home.split('<div class="wrap"', 1)[1]
        first = 'People of every language meeting Jesus through His Word, and churches equipped to lead them. We began with Japan, and we still pray for a revival there.'  # Kentaro chose option A, 2026-12-04
        self.assertIn('<p class="ows-statement-main"><span class="ows-label">Vision</span> %s</p>' % first, body)
        self.assertLess(body.index('>Vision<'), body.index('>Mission<'))  # vision first, then mission
        self.assertIn('<a href="https://faithtech.com">FaithTech</a>', body)
        self.assertNotIn('Our vision: to bring to Japan', body)  # that paragraph is the Workshop's intro now
        self.assertIn('Open Word is for seminaries among unreached people groups', shelf)
        self.assertLess(body.index(first), body.index('class="ows-btn'))  # the statement comes before any button
        self.assertEqual(body.count('class="ows-statement"'), 1)
        self.assertEqual(body.count('<li class="ows-card">'), 6)  # with Gospel Japanese (2026-12-01)
        # what people could make or ask for comes after the vision and mission and before the projects, and promises nothing
        self.assertIn('it stands beside the translations that churches trust.', body)
        self.assertLess(body.index('>Mission<'), body.index('id="make"'))
        self.assertLess(body.index('id="make"'), body.index('id="projects"'))
        self.assertNotIn('The answer may be no', body)  # Kentaro, 2026-12-07: take it out
        self.assertIn('href="../languages/"', body)
        self.assertIn('href="../join/#propose"', body)
        self.assertIn('id="propose"', page('join'))
        # Freedom Bible Review: its proper name, what it is reviewed against, who checks, and the source
        for part in ('Japanese Freedom Bible (eBible.org id jpnm)', 'Byzantine Greek text', 'A person checks each row',
                     'href="https://ebible.org/find/details.php?id=jpnm"'):
            self.assertIn(part, body)
        # the Japanese Strong's concordance says it is being built; no project card says how its text was made
        self.assertIn('<span class="ows-label ows-label-beta">Being built</span>', body)
        self.assertNotIn('unverified', body)
        # one line for other teams, and a button to a contact path that already exists (no address, no promise)
        self.assertIn('<a class="ows-btn" href="../join/#form">Send feedback</a>', body)
        self.assertIn('id="form"', page('join'))
        for word in ('partner', 'Advised by', 'advisor', 'Michael'):
            self.assertNotIn(word, body, word)
        # 2026-12-10: LOGOS is Faithlife's trademark, so the product is Open Word (みんなのみことば in Japanese). The
        # not-affiliated line is no longer by the name; one plain line on the sources page says it
        for s in (home, shelf):
            self.assertNotIn('Logos for Japan', s)
            self.assertNotIn('Open Logos is not affiliated', s)
            self.assertNotIn('Word of God Workshop</a>', s)
        self.assertIn('<h1>Open Word</h1>', shelf)
        self.assertNotIn('Formerly', shelf)   # no old names in public texts (2026-12-25)
        self.assertIn('A free, open source alternative to Logos Bible Software. Not affiliated with Faithlife.', page('sources'))

    def test_revival_page_gives_a_source_for_each_claim_and_says_its_limits(self):
        s = page('revival')
        body = s.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        self.assertIn('href="../revival/"', page('read'))
        for part in ('It was not the only cause.', 'We found no study showing that Bible study alone caused this growth',
                     'These are our aims, not results.'):
            self.assertIn(part, body)
        history = body[body.index('<h2>What happened</h2>'):body.index('<h2>What we take from it</h2>')]
        unsourced = [li for li in re.findall(r'<li>(.*?)</li>', history, re.S) if 'href="https://' not in li]
        self.assertEqual(len(unsourced), 1, unsourced)  # only the sentence that says no such study was found
        for word in ('Kentaro', 'Vadney', 'Saito', 'professor', 'Acts 2', 'Wikipedia', '\u2014'):
            self.assertNotIn(word, body, word)

    def test_home_shows_the_newest_updates_from_the_log(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        body = page('read').split('<div class="wrap"', 1)[1]
        news = body[body.index('<ul class="news">'):body.index('>All updates</a>')]
        self.assertEqual(news.count('<li class="ows-en">'), 3)
        self.assertEqual(news.count('<li class="ows-ja" lang="ja">'), 3)
        self.assertIn('<time datetime="%s">' % site_parts.updates()[0]['date'], news)
        self.assertIn('href="../updates/"', news)

    def test_languages_page_claims_nothing_that_does_not_exist(self):
        s = page('languages')
        body = s.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        self.assertIn('There are first drafts of one passage in two dialects.', body)
        self.assertIn('二つの方言で、一か所の最初の下書きがあります。', body)
        self.assertNotIn('computer', body.split('id="languages"')[0])
        # each language has exactly one stage, one of the five the page explains, in both languages
        stages = [re.sub(r'^\d\. ', '', t) for t in re.findall(r'<h3>(\d\. .*?)</h3>', body)]
        self.assertEqual(stages[:5], ['Idea', 'Draft', 'Looking for speakers', 'Under review', 'Checked'])
        self.assertEqual(len(stages), 10)
        now = re.findall(r'<li class="ows-card"(?: data-language="[\w-]+")?><h3>(?:<a [^>]+>)?[^<]+(?:</a>)? <span class="ows-label[^"]*">([^<]+)</span></h3>', body)
        self.assertEqual(len(now) % 2, 0)
        half = len(now) // 2
        self.assertEqual([stages[:5].index(x) for x in now[:half]], [stages[5:].index(x) for x in now[half:]])
        self.assertEqual(half, len(re.findall('data-language=', body)))
        # the warning for people at risk comes before the form, in both languages, and the form is only a Google Form
        for warn, form in (('could put you or anyone else in danger', 'Your note goes to a Google Form'), ('危険があるかもしれない場合', 'ご意見は Google フォームに送られる')):
            self.assertLess(body.index(warn), body.index(form))
        join = page('join')
        self.assertIn('could put you or anyone else in danger', join)
        self.assertIn('Use the Feedback button in the corner of any page.', body)  # the proposal goes in as feedback
        self.assertEqual(body.count('class="ows-en"'), body.count('class="ows-ja" lang="ja"'))
        self.assertIn('href="../languages/"', join)
        for word in ('Kentaro', 'Vadney', '賢太郎', 'Michael', 'Serena', 'Pakistan', 'パキスタン', 'partner', 'coming soon', 'mailto:', '\u2014', '\u2013'):
            self.assertNotIn(word, body, word)

    def test_dialect_drafts_are_the_files_as_they_are_with_the_label_beside_them(self):
        import html, sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import dialect_pages
        for folder, (run, _, _) in dialect_pages.PAGES.items():
            d = dialect_pages.load(run)  # fails for a withheld run
            body = page(folder).split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
            first = body.index(d['verses'][0]['text_with_added_words_marked'])
            for label in ('最初の下書きです。聖書本文ではありません。', 'A first draft. It is not Scripture.'):  # the page's own label, which says nothing of how it was made
                self.assertLess(body.index(label), first)
            for told in (d['label']['native'], d['label']['en'], d['local_guide']['label_en']):
                self.assertNotIn(told, body)
            self.assertEqual(body.count('class="ows-card draft-verse"'), len(d['verses']))
            for v in d['verses']:
                self.assertIn('data-sha="%s"' % v['draft_sha'], body)
                self.assertIn('<p class="draft-text" lang="ja">%s</p>' % html.escape(v['text_with_added_words_marked'], quote=False), body)
                self.assertIn(v['standard_text'], body)
            guide = body.index('地域のガイドです。聖書の訳文ではありません。')  # local information stays apart from the text and its notes
            self.assertGreater(guide, body.rindex('class="draft-text"'))
            for n in d['local_guide']['notes']:
                self.assertGreater(body.index(n['text']), guide)
                self.assertEqual(body.count(n['text']), 1)
            self.assertIn('Its licence is not decided yet.', body)
            self.assertIn('href="./%s/"' % folder.split('/')[1], page('languages'))
            for word in ('Kentaro', '賢太郎', 'Scripture</span>', '\u2014'):
                self.assertNotIn(word, body)

    def test_lessons_page_says_what_exists_and_warns_before_it_asks(self):
        s = page('lessons')
        body = s.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        self.assertIn('The lessons that exist today are in', body)
        packs = [d for d in os.listdir(os.path.join(ROOT, 'lessons')) if os.path.exists(os.path.join(ROOT, 'lessons', d, 'pack.json'))]
        self.assertEqual(sorted(packs), ['gospel-english-ja', 'gospel-spanish', 'template'])  # a new pack: the sentences above must change with it
        self.assertIn('いまあるレッスンは', body)
        self.assertEqual(body.count('class="ows-en"'), body.count('class="ows-ja" lang="ja"'))
        # the warning for people at risk comes before the way to propose, in the words of the Join us page
        self.assertIn('Use the Feedback button in the corner of any page.', body)  # the proposal goes in as feedback
        self.assertLess(body.index('危険があるかもしれない場合'), body.index('どのページにもある、画面のすみの「ご意見」ボタン'))
        plain = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t))
        warn = re.search(r'id="propose".*?<div class="ows-note"><p>(.*?)</p></div>', page('join'), re.S).group(1)
        self.assertIn(plain(warn), plain(body))
        with open(os.path.join(SITE, 'i18n', 'ja.json'), encoding='utf8') as f:
            ja = json.load(f)['text']
        parts = re.findall(r'<(?:strong|span)>(.*?)</(?:strong|span)>', warn)
        self.assertEqual(len(parts), 2)
        for part in parts:
            self.assertIn(ja[part], plain(body))
        # the example is a phrase of the Japanese lessons
        with open(os.path.join(ROOT, 'frontends', 'gospel-japanese', 'lessons.json'), encoding='utf8') as f:
            p = [x for L in json.load(f)['lessons'] for x in L['phrases'] if x['id'] == 'inotte-mo'][0]
        for k in ('text', 'pronunciation', 'meaning'):
            self.assertEqual(body.count(p[k]), 2, k)
        for word in ('github.com', 'pack.json', 'Kentaro', 'Vadney', '賢太郎', 'Serena', 'Urdu', 'mailto:', 'coming soon', '—', '–'):
            self.assertNotIn(word, body, word)
        with open(os.path.join(ROOT, 'lessons', 'README.md'), encoding='utf8') as f:
            self.assertIn('https://open-scripture-systems.github.io/lessons/', f.read())  # the guide is written once, on the page

    def test_why_page_has_the_same_four_parts_for_every_project(self):
        s = page('why')
        body = s.split('<div class="wrap"', 1)[1].split('<footer', 1)[0]
        ids = re.findall(r'<h2 id="([\w-]+)"><a ', body)
        self.assertEqual(ids, ['workshop', 'strongs', 'freedom-bible', 'gospel-japanese', 'benchmark', 'system'])
        for i in ids:
            self.assertIn('href="../why/#%s"' % i, page('read'), i)
        for part in ('Evidence of need', 'So far', 'Against it, and what we do not know'):
            self.assertEqual(body.count('<h3>%s</h3>' % part), 6, part)
        for needs in re.findall(r'<h3>Evidence of need</h3>(.*?)<h3>', body, re.S):  # no need is claimed without a source
            for li in re.findall(r'<li>(.*?)</li>', needs, re.S):
                self.assertIn('href="https://', li)
        for word in ('Kentaro', 'Vadney', 'Saito', 'Michael', 'Wikipedia', 'coming soon', '\u2014'):
            self.assertNotIn(word, body, word)

    def test_lab_pages_say_under_construction_and_promise_nothing(self):
        home, shelf, lab = page('read'), page('workshop'), page('lab')
        # the Lab has no page of its own (2026-11-28): its projects are in the home page's list, each marked as a draft,
        # and the old address, which is permanent, forwards there
        for name, href in (('Translation Benchmark', '../lab/translation-benchmark/'), ('Translation System', '../lab/translation-system/')):
            self.assertIn('<a href="%s">%s</a> <span class="ows-label ows-label-beta">Under construction</span>' % (href, name), home)
        self.assertIn('id="projects"', home)
        self.assertNotIn('href="../lab/"', home)
        self.assertIn('id="projects"', page())  # the permanent /#projects address lands on the two groups of the short home
        self.assertIn('href="../#projects"', shelf)
        self.assertIn("location.replace('../' + location.search + '#projects')", lab)
        for folder in LAB[1:]:  # each draft project page lists the work that exists, with links that are on the site
            self.assertIn('id="so-far"', page(folder), folder)
            self.assertIn('href="../../#projects"', page(folder), folder)
        for folder in LAB:
            s = page(folder)
            self.assertIn('Under construction, beta', s, folder)
            self.assertIn('data-lang="ja" lang="ja" aria-pressed="false">日本語</button>', s, folder)  # the header controls (design/)
            self.assertIn('<link rel="canonical" href="https://open-scripture-systems.github.io/%s/">' % folder, s)
            self.assertTrue(os.path.exists(os.path.join(SITE, 'ja', folder, 'index.html')), folder)
            flat = re.sub(r'<[^>]+>', ' ', s.split('<div class="wrap"', 1)[1])
            for word in ('coming soon', 'Coming soon', 'will be released', 'next month', 'next year', 'roadmap', 'Kentaro', '\u2014'):
                self.assertNotIn(word, flat, (folder, word))
        for folder in LAB[1:]:  # the project pages say what exists today before anything else
            s = page(folder)
            self.assertIn('What exists today', s)
            self.assertLess(s.index('What exists today'), s.index('<h2>'))
        # the /ja/ redirects of the nested pages point back at the right folder
        self.assertIn('../../../lab/translation-benchmark/', open(os.path.join(SITE, 'ja', 'lab', 'translation-benchmark', 'index.html'), encoding='utf8').read())
        self.assertIn('../../lab/', open(os.path.join(SITE, 'ja', 'lab', 'index.html'), encoding='utf8').read())

    def test_ja_paths_carry_a_japanese_link_preview(self):
        # link previews (LINE, X) do not run scripts, so the /ja/ path itself names the page in Japanese
        s = open(os.path.join(SITE, 'ja', 'reader', 'index.html'), encoding='utf8').read()
        self.assertIn('<title>逐語対訳リーダー | みことば工房</title>', s)
        self.assertIn('<meta property="og:locale" content="ja_JP">', s)
        self.assertIn('<meta property="og:url" content="https://open-scripture-systems.github.io/ja/reader/">', s)
        self.assertIn('<meta property="og:image" content="https://open-scripture-systems.github.io/og/oss-ja.png">', s)  # a single tool carries the group's card
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', s)
        home = open(os.path.join(SITE, 'ja', 'index.html'), encoding='utf8').read()
        self.assertIn('<title>みことば工房 | どの言語の人にも、聖書を開く</title>', home)
        self.assertIn('<meta property="og:url" content="https://open-scripture-systems.github.io/ja/">', home)
        self.assertIn('<meta property="og:image" content="https://open-scripture-systems.github.io/og/oss-ja.png">', home)

    def test_each_product_has_its_own_link_preview(self):
        # Kentaro, 2026-12-10: a shared Gospelingo or Open Word link shows that product's card; the group's home keeps its own
        from PIL import Image
        img = lambda f, ja=False: re.search(r'<meta property="og:image" content="([^"]+)">',
                                            open(os.path.join(SITE, *(['ja'] if ja else []), *([f] if f else []), 'index.html'), encoding='utf8').read()).group(1)
        base = 'https://open-scripture-systems.github.io/'
        self.assertEqual(img(''), base + 'og-image.png')
        self.assertEqual(img('join'), base + 'og-image.png')
        for f in ('learn', 'gospel-japanese'):
            self.assertEqual(img(f), base + 'og/gospelingo-en.png', f)
            self.assertEqual(img(f, True), base + 'og/gospelingo-ja.png', f)
        for f in ('workshop',):  # Open Word is the study space and the page about it; the single tools carry the group's card
            self.assertEqual(img(f), base + 'og/openword-en.png', f)
            self.assertEqual(img(f, True), base + 'og/openword-ja.png', f)
        for f in ('reader', 'word-study', 'sources', 'tools'):
            self.assertEqual(img(f), base + 'og-image.png', f)
        for name in ('gospelingo-en', 'gospelingo-ja', 'gospelingo-es', 'openword-en', 'openword-ja', 'openword-es', 'oss-ja', 'oss-es'):
            with Image.open(os.path.join(SITE, 'og', name + '.png')) as im:
                self.assertEqual(im.size, (1200, 630), name)

    def test_demo_videos_are_off_the_site_while_held(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        if site_parts.SHOW_DEMO:
            self.skipTest('demo videos are on')
        for folder in ['', 'workshop', 'join', 'sources', 'updates']:
            self.assertNotIn('<video', page(folder), folder)
            self.assertNotIn('demo-en.mp4', page(folder), folder)
        self.assertFalse(os.path.exists(os.path.join(SITE, 'demo')))

    def test_home_demo_videos_never_autoplay_and_files_exist(self):
        s = page('workshop')  # the videos sit on the Open Word page; the site root is the group home
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        if not site_parts.SHOW_DEMO:
            self.skipTest('demo videos are held back')
        # the structured data for the videos is on the page that shows them, and nowhere else
        self.assertEqual(s.count('"@type": "VideoObject"'), 2)
        for folder in ['', 'join', 'sources', 'updates']:
            self.assertNotIn('VideoObject', page(folder), folder)
            self.assertNotIn('<video', page(folder), folder)
        for lang in ('en', 'ja'):
            m = re.search(r'<figure class="demo demo-%s".*?</figure>' % lang, s, re.S)
            self.assertTrue(m, lang)
            v = m.group(0)
            self.assertIn('controls', v)
            self.assertIn('preload="none"', v)
            self.assertIn('playsinline', v)
            self.assertNotRegex(v, r'\b(autoplay|muted|loop)\b')
            refs = re.findall(r'(?:src|poster)="\.\./(demo/[^"]+)"', v)
            self.assertEqual(len(refs), 2, (lang, refs))  # the poster and the mp4, one folder up from workshop/
            for ref in refs:
                self.assertTrue(os.path.exists(os.path.join(SITE, ref)), ref)

    def test_theme_comes_before_the_data(self):
        for t in TOOLS:
            s = page(t)
            self.assertLess(s.index('.a2bar {'), s.index('<script>\nconst DATA') if '<script>\nconst DATA' in s else len(s), t)
            self.assertLess(s.index('.a2bar {'), s.index('class="wrap"'), t)

    def test_one_non_blocking_font_request(self):
        for t in GROUP + TOOLS + ['sources']:
            head = page(t)[:20000]
            links = re.findall(r'<link\b[^>]*fonts/fonts\.css"[^>]*>', head)
            self.assertEqual(len(links), 1, t)
            self.assertIn('media="print"', links[0], t)
            self.assertNotIn('fonts.googleapis.com', head, t)  # the site's own copy of the fonts: no other company sees the visit
            self.assertNotIn('fonts.gstatic.com', head, t)

    def test_every_page_can_be_shared(self):
        for t in GROUP + TOOLS + ['sources']:
            head = page(t)[:20000]
            self.assertIn('name="description"', head, t)
            self.assertIn('property="og:title"', head, t)
            self.assertIn('rel="icon"', head, t)

    def test_tools_have_loading_and_error_states(self):
        for t in TOOLS:
            s = page(t)
            self.assertIn('id="ows-load"', s, t)
            self.assertIn('owsFailed', s, t)

    def test_sources_page_names_every_dataset_and_licence(self):
        s = page('sources')
        for name in ['TAGNT', 'TAHOT', 'TIPNR', 'OpenBible.info', 'Literal Text', 'Translation Notes', 'Berean Standard Bible']:
            self.assertIn(name, s)
        self.assertIn('creativecommons.org/licenses/by/4.0/', s)
        self.assertIn('creativecommons.org/licenses/by-sa/4.0/', s)
        self.assertIn('What was changed', s)

    def test_sources_page_has_a_row_for_everything_the_site_serves(self):
        """The page says every source is listed, and every footer points to it, so it has to keep up with the code: each
        source of the Study Workspace (build_workspace.SOURCES) and each vendored library has a row. A new source fails
        this test until it has a row here and a line in ROWS."""
        s = page('sources')
        src = open(os.path.join(ROOT, 'scripts', 'build_workspace.py'), encoding='utf8').read()
        i = src.index('SOURCES = ['); ns = {}
        exec(src[i:src.index('\n]\n', i) + 3], ns)
        ROWS = {'sblgnt': 'SBL Greek New Testament', 'tagnt': 'TAGNT', 'kougo': 'Kougo-yaku', 'bsb': 'Berean Standard Bible',
                'bungo': 'Bungo-yaku', 'web': 'World English Bible', 'denmo': 'Denmo Bible', 'jpnm': 'Freedom Bible (Japanese)',
                'urdoucv': 'Open Urdu Contemporary Version', 'cmn-cu89s': 'Chinese Union Version', 'fraLSG': 'Louis Segond 1910', 'spaRV1909': 'Reina-Valera 1909 (Spanish)', 'cmncbs': 'Open Chinese Contemporary Bible', 'spapddpt': 'Palabra de Dios para ti (Spanish)', 'text-links': 'part-alignments', 'kjv': 'King James Version', 'bsb-tables': 'Berean interlinear tables',
                'ult-ust': 'unfoldingWord Literal Text', 'dockview': 'dockview',
                'kougo-align': None}  # the draft word links: described in SOURCES.md and on the workspace's own banner
        for row in ns['SOURCES']:
            self.assertIn(row['id'], ROWS, 'a workspace source with no row on the sources page: ' + row['name'])
            if ROWS[row['id']]:
                self.assertIn(ROWS[row['id']], s, row['id'])
        for lib in os.listdir(os.path.join(ROOT, 'frontends', 'vendor')) + os.listdir(os.path.join(ROOT, 'frontends', 'workspace', 'vendor')):
            if os.path.isdir(os.path.join(ROOT, 'frontends', 'vendor', lib)) or os.path.isdir(os.path.join(ROOT, 'frontends', 'workspace', 'vendor', lib)):
                name = {'bcv-parser': 'bible-passage-reference-parser'}.get(lib, lib.lower())
                self.assertIn(name, s.lower(), 'a vendored library with no row on the sources page: ' + lib)
        self.assertIn('hebrew-transliteration', s)
        # the verse notes are held: their row stands on the page of a build that serves them, and of no other
        self.assertEqual('Aquifer Open Study Notes' in s, os.path.isdir(os.path.join(SITE, 'workspace', 'data', 'c', 'study-notes')))
        self.assertNotIn('held:', s)
        # a copy of a library on the site keeps its licence notice beside it
        for f in ('learn/wanakana.LICENSE.txt', 'learn/fsrs.LICENSE.txt', 'gospel-japanese/wanakana.LICENSE.txt'):
            self.assertTrue(os.path.exists(os.path.join(SITE, f)), f)

    def test_the_footer_signs_as_the_project_the_page_belongs_to(self):
        by = lambda folder: re.search(r'<p class="a2foot a2by">.*?<span>([^<]*)</span>', page(folder), re.S).group(1)
        self.assertEqual(by('learn'), 'Gospelingo, by Open Scripture Systems')
        for folder in ('', 'join', 'why', 'languages', 'reader', 'word-study', 'sources', 'tools'):  # the single tools are the group's multilingual tools
            self.assertEqual(by(folder), 'Open Scripture Systems', folder)
        self.assertEqual(by('workshop'), 'Open Word, by Open Scripture Systems')

    def test_footer_links_to_the_html_sources_page(self):
        for t in TOOLS:
            self.assertIn('href="../sources/"', page(t), t)
            self.assertNotIn('NOTICE.md', page(t)[-2000:], t)

    def test_word_pages_are_small_and_load_words_on_demand(self):
        for t, n in (('word-study', 50), ('hebrew', 80)):
            self.assertLess(len(page(t).encode()), 1500000, t)
            files = os.listdir(os.path.join(SITE, t, 'data'))
            self.assertGreater(len(files), n, t)
            self.assertIn('DATA.idx', page(t), t)  # the page code must read the split data
            self.assertIn('id="wstatus"', page(t), t)
        with open(os.path.join(SITE, 'word-study', 'data', 'G46.json'), encoding='utf8') as f:
            self.assertEqual(len(json.load(f)['G4637'][2]), 5)

    def test_finder_draws_first_and_loads_verses_by_book(self):
        s = page('finder')
        self.assertLess(len(s.encode()), 600000)
        self.assertIn('D.lc', s)
        self.assertIn('id="lstatus"', s)
        d = os.path.join(SITE, 'finder', 'data')
        self.assertEqual(len(os.listdir(d)), 27)
        total = 0
        for name in os.listdir(d):
            with open(os.path.join(d, name), encoding='utf8') as f:
                total += len(json.load(f))
        with open(os.path.join(ROOT, 'frontends', 'browser.json'), encoding='utf8') as f:
            self.assertEqual(total, len(json.load(f)['verses']))

    def test_lens_can_open_any_chapter(self):
        d = os.path.join(SITE, 'lens', 'data')
        self.assertEqual(len(os.listdir(d)), 1190)
        self.assertIn('id="anyrow"', page('lens'))
        with open(os.path.join(d, 'Jhn.3.json'), encoding='utf8') as f:
            ch = json.load(f)
        v16 = [v for v in ch['v'] if v[0] == 'Jhn 3:16'][0]
        loved = [w for w in v16[1] if w[4].startswith('G0025')][0]
        self.assertEqual(ch['m'][loved[6]]['tense'], 'aorist')
        with open(os.path.join(ROOT, 'frontends', 'passages.json'), encoding='utf8') as f:
            preset = json.load(f)['passages'][2]['verses']  # Romans 12
        with open(os.path.join(d, 'Rom.12.json'), encoding='utf8') as f:
            rom = json.load(f)
        self.assertEqual([[r, [w[:6] + [rom['m'][w[6]]] for w in ws]] for r, ws in rom['v']], preset)

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_workbench_any_chapter_unpacks_to_the_preset_shape(self):
        d = os.path.join(SITE, 'workbench', 'data')
        self.assertEqual(len(os.listdir(d)), 261)
        s = page('workbench')
        self.assertIn('id="anyrow"', s)
        code = s[s.index('// UNPACK-START'):s.index('// UNPACK-END')]
        script = code + '\nconst d=JSON.parse(require("fs").readFileSync(%s,"utf8"));console.log(JSON.stringify(unpack(d,"Jhn.1","John 1")))' % json.dumps(os.path.join(d, 'Jhn.1.json'))
        p = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr[:300])
        got = json.loads(p.stdout)
        with open(os.path.join(ROOT, 'frontends', 'guides.json'), encoding='utf8') as f:
            preset = json.load(f)[0]  # John 1:1 to 18
        self.assertEqual(got['words'], 829)
        for mine, theirs in zip(got['verses'][:18], preset['verses']):
            self.assertEqual(mine['ref'], theirs['ref'])
            for a, b in zip(mine['words'], theirs['words']):
                for k in ('greek', 'lemma', 'strongs', 'morph', 'renderings', 'nt_count', 'not_in', 'instead'):
                    self.assertEqual(a[k], b[k], (mine['ref'], k))

    def test_companion_can_open_any_chapter(self):
        d = os.path.join(SITE, 'companion', 'data')
        self.assertEqual(len(os.listdir(d)), 1190)
        with open(os.path.join(d, 'Psa.23.json'), encoding='utf8') as f:
            ps = json.load(f)
        self.assertEqual((ps['ot'], ps['range'], len(ps['verses'])), (True, 'Psa.23', 6))
        self.assertNotIn('reftext', ps['verses'][0]['text'])
        self.assertIn('John 10:11', [x['ref'] for x in ps['verses'][0]['xrefs']])
        self.assertTrue(all(len(v['xrefs']) <= 5 and not v['notes'] for v in ps['verses']))
        with open(os.path.join(d, 'index.json'), encoding='utf8') as f:
            self.assertEqual(len(json.load(f)), 66)
        self.assertIn('id="anyrow"', page('companion'))
        with open(os.path.join(d, 'Jhn.1.json'), encoding='utf8') as f:
            ch = json.load(f)
        with open(os.path.join(ROOT, 'frontends', 'passage-guides.json'), encoding='utf8') as f:
            preset = json.load(f)[0]
        self.assertEqual(ch['verses'][:18], preset['verses'])
        self.assertEqual((ch['range'], ch['title'], len(ch['verses'])), ('Jhn.1', 'John 1', 51))
        for name in ('1Co.15.json', 'Heb.1.json', 'Rev.22.json'):
            with open(os.path.join(d, name), encoding='utf8') as f:
                self.assertNotRegex(f.read(), r'reftext|<span|\\[a-z]+\d* ', name)

    def test_wheel_and_word_study_point_to_each_other(self):
        self.assertIn('href="../word-study/"', page('wheel'))
        self.assertIn('../wheel/#', page('word-study'))
        self.assertIn('href="../tools/"', page('workshop'))  # the single tools are listed on tools/ (2026-12-14)

    def test_verse_references_open_the_reader(self):
        for t in ['word-study', 'hebrew', 'wheel', 'factbook', 'finder', 'companion', 'workbench', 'lens']:
            self.assertIn('../reader/#', page(t), t)
        for t in ['companion', 'workbench', 'reader']:
            self.assertIn('../compare/#', page(t), t)
        for link in ('../companion/#', '../lens/#', '../workbench/#'):
            self.assertIn(link, page('reader'), link)

    def test_no_table_markup_leaks_into_text(self):
        for t in ['companion', 'finder']:
            self.assertNotIn('reftext', page(t), t)
        for name in os.listdir(os.path.join(SITE, 'finder', 'data')):
            with open(os.path.join(SITE, 'finder', 'data', name), encoding='utf8') as f:
                self.assertNotIn('reftext', f.read(), name)

    def test_every_page_has_one_main_landmark_and_a_footer(self):
        for folder in GROUP + TOOLS + ['sources']:
            s = page(folder)
            self.assertEqual(s.count('role="main"'), 1, folder)
            self.assertEqual(s.count('<footer>'), 1, folder)
            self.assertNotIn('<header', s, folder)  # a header inside the main region reads as a second banner

    def test_every_page_has_the_larger_text_button_and_no_maker_credit(self):
        for folder in GROUP + TOOLS + ['sources']:
            s = no_example(page(folder))
            self.assertEqual(s.count('class="owsbig-btn" data-ows-control="big" aria-pressed="false">'), 1, folder)  # design/components.md
            self.assertIn("localStorage.getItem('ows-text')", s, folder)
            for credit in ('Made by', 'Acts 2 Network', 'Acts2 Network', 'Compiled by', 'Kentaro'):
                self.assertNotIn(credit, s, (folder, credit))
        self.assertIn('whether you turned on Larger text, on your device only', page('sources'))

    def test_japanese_strings_match_the_pages(self):
        import html
        ja = json.load(open(os.path.join(SITE, 'i18n', 'ja.json'), encoding='utf8'))
        raw = ' '.join(page(f) for f in GROUP + LAB + TOOLS + ['sources', 'updates', 'design', 'revival', 'why', 'languages', 'read', 'jpnm-review', 'tools', 'projects', 'screen-guide'])
        flat = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', raw)))
        raw = html.unescape(raw) + open(os.path.join(ROOT, 'frontends', 'home', 'sources.html'), encoding='utf8').read()  # with the rows a build holds back
        for key in ja['blocks']:
            self.assertIn(key, flat, key[:60])
        for key in ja['text']:
            if len(key) >= 60 and not key.startswith("("):  # short and assembled strings are built in the page scripts
                self.assertTrue(key in flat or key in raw, key[:60])
        for pat, _ in ja['patterns']:
            re.compile(pat)
        self.assertEqual(len(ja['books']), 66)
        self.assertEqual(len(ja['bookAbbr']), 66)
        text = json.dumps(ja, ensure_ascii=False)
        self.assertNotIn('\u2014', text)
        self.assertNotIn('\u2013', text)
        for folder in GROUP + TOOLS + ['sources']:
            s = page(folder)
            self.assertEqual(s.count('data-lang="ja" lang="ja" aria-pressed="false">日本語</button>'), 1, folder)
            self.assertTrue(os.path.exists(os.path.join(SITE, 'ja', folder, 'index.html')), folder)

    def test_review_page_is_built_with_the_shared_controls(self):
        # built with every release since 2026-12-05; before that a hand-built copy on the live site kept the old one-button switch
        s = page('jpnm-review')
        self.assertEqual(s.count('data-ows-controls'), 1)
        self.assertEqual(s.count('data-lang="ja" lang="ja" aria-pressed="false">日本語</button>'), 1)
        self.assertIn('data-ows-control="big"', s)
        rows = json.load(open(os.path.join(SITE, 'jpnm-review', 'data-mrk.json'), encoding='utf8'))
        self.assertEqual(len(rows), 1)  # only the open rows a native reader has reviewed (three were applied upstream)
        self.assertTrue(all(r.get('review_note') for r in rows))
        # its own address, a link card and a Japanese name, like every other page
        self.assertIn('<link rel="canonical" href="https://open-scripture-systems.github.io/jpnm-review/">', s)
        self.assertIn('<meta property="og:title" content="Freedom Bible Review | Open Scripture Systems">', s)
        self.assertIn('フリーダム・バイブルの訂正案 | みことば工房', s)
        self.assertLess(s.index('owsja'), s.index('<!-- ows-seo -->'))  # the language is set before the Japanese title swap runs
        # the site's own header, footer and colors since 2026-12-15, so it reads like every other page
        self.assertIn('<nav class="a2bar" aria-label="Site"><a class="brandname" href="../">', s)
        self.assertIn('<!-- ows-chrome: design/chrome.css -->', s)
        self.assertIn('class="ows-foot"', s)
        self.assertNotIn('--bg:#f5f6f8', s)  # the page's own palette gave way to the tokens
        ja = open(os.path.join(SITE, 'ja', 'jpnm-review', 'index.html'), encoding='utf8').read()
        self.assertIn('<title>フリーダム・バイブルの訂正案 | みことば工房</title>', ja)

    def test_every_static_link_and_asset_resolves(self):
        from html.parser import HTMLParser
        from urllib.parse import urlparse, unquote

        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.found = []

            def handle_starttag(self, tag, attrs):
                self.found += [v for k, v in attrs if k in ('href', 'src') and v is not None]

        for folder in GROUP + TOOLS + ['sources', 'languages']:
            h = Links()
            h.feed(page(folder))
            for u in h.found:
                if re.match(r'(https?|mailto|data):', u) or u.startswith('#'):
                    continue
                path = unquote(urlparse(u).path)
                # the site is served at the domain root, so /favicon.svg means site/favicon.svg
                target = os.path.normpath(os.path.join(SITE, path.lstrip('/')) if path.startswith('/') else os.path.join(SITE, folder, path))
                if os.path.isdir(target):
                    target = os.path.join(target, 'index.html')
                self.assertTrue(os.path.exists(target), '%s links to %s' % (folder or 'home', u))

    def test_every_reader_word_opens_a_word_study_entry(self):
        known = set()
        for t in ('word-study', 'hebrew'):
            s = page(t)
            known.update(json.JSONDecoder().raw_decode(s[re.search(r'"idx"\s*:\s*', s).end():])[0])
        d = os.path.join(SITE, 'reader', 'data')
        for name in ('Gen.1.json', 'Psa.23.json', 'Dan.3.json', 'Mat.5.json', 'Jhn.1.json', 'Rev.22.json'):
            with open(os.path.join(d, name), encoding='utf8') as f:
                for v in json.load(f)['v']:
                    for w in v[1]:
                        if w[4]:
                            self.assertIn(w[4], known, '%s verse %s' % (name, v[0]))

    def test_no_private_links_or_parity_claims(self):
        for t in GROUP + TOOLS + ['sources']:
            s = page(t)
            self.assertNotIn('claude.ai/artifact', s, t)
            self.assertNotRegex(s[:30000], r'(?i)(better than|as good as|replaces?|same as) Logos', t)


@unittest.skipUnless(BUILT and shutil.which('node'), 'needs site/ and node')
class LatinSearchTests(unittest.TestCase):
    def run_search(self, folder, query):
        """Run the page's real spelling code against its real word list."""
        s = page(folder)
        code = s[s.index('// LATIN-SEARCH-START'):s.index('// LATIN-SEARCH-END')]
        data = s[s.index('const DATA = ') + 13:]
        data = data[:data.index(';\nconst B = DATA.books')]
        script = ('const DATA=%s;const L=DATA.idx;const HE=DATA.lang==="he";%s\n'
                  'const strip=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f\\u0591-\\u05c7]/g,"").toLowerCase();\n'
                  'const q=%s,out=[];for(const k in L){const g=strip(L[k][0]);const t=HE?heKeys(g):[gkKey(g)];'
                  'const r=spellTier(t,q);if(r>=0)out.push([r,k]);}console.log(JSON.stringify(out));') % (data, code, json.dumps(query))
        p = subprocess.run(['node', '-'], input=script, capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[:400])
        return json.loads(p.stdout)

    def assertExact(self, folder, query, key):
        hits = self.run_search(folder, query)
        self.assertIn([0, key], hits, (query, hits[:8]))

    def test_greek_spellings(self):
        for q, k in [('skenoo', 'G4637'), ('dikaiosyne', 'G1343'), ('dikaiosune', 'G1343'), ('dikaios', 'G1342'), ('agape', 'G0026'), ('charis', 'G5485'), ('logos', 'G3056')]:
            self.assertExact('word-study', q, k)

    def test_hebrew_spellings(self):
        for q, k in [('hesed', 'H2617A'), ('chesed', 'H2617A')]:
            self.assertExact('hebrew', q, k)


    @unittest.skipUnless(os.path.exists(os.path.join(SITE, 'workspace', 'index.html')), 'this build leaves the workspace out')
    def test_workspace_is_part_of_the_site_with_one_navigation(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        ws = page('workspace')
        for folder, en, ja in site_parts.TOOLS:
            self.assertIn('"%s"' % folder, ws)  # the rail lists every tool
            self.assertIn('href="../workspace/"', page(folder), folder)  # and every tool links to the workspace
        self.assertIn('href="../workspace/"', page('workshop'))
        self.assertIn('href="../workspace/?word=G746#kougo-draft"', page('read'))  # the Japanese Strong's card opens its draft for one word
        self.assertNotIn('claude.ai', ws)
        c = os.path.join(SITE, 'workspace', 'data', 'c')
        named = os.listdir(c) if os.path.exists(c) else []
        self.assertIn(named, ([], ['study-notes']))  # the old commentaries never (printing not traced), the verse notes only when a build names them
        with open(os.path.join(SITE, 'workspace', 'data', 'manifest.json'), encoding='utf8') as f:
            m = json.load(f)
        self.assertEqual(list(m['commentaries']), named)
        self.assertEqual(m['alignment']['status'], 'unverified')
        if m['alignment']['present']:  # the machine alignment may only be there with the draft banner on from the start
            self.assertEqual(m['alignment']['default'], 'off')  # there, labelled, and off until the reader turns it on
        else:
            self.assertFalse(os.path.exists(os.path.join(SITE, 'workspace', 'data', 'align')))
        with open(os.path.join(SITE, 'ja', 'workspace', 'index.html'), encoding='utf8') as f:
            self.assertIn('../../workspace/?lang=ja', f.read())

    def test_no_permanent_link_is_missing_from_the_build(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        # jpnm-review is built by build_public_review.py and lives only on the live site; the overlay keeps it
        has_ws = os.path.exists(os.path.join(SITE, 'workspace', 'index.html'))
        self.assertEqual([m for m in site_parts.check_permanent(SITE) if not m.startswith('jpnm-review') and (has_ws or 'workspace' not in m)], [])

    def test_feedback_button_only_when_a_form_is_connected_or_in_a_preview(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        self.assertEqual(site_parts.feedback('reader', False) == '', not site_parts.feedback_config()['endpoint'])
        self.assertIn('ows-feedback', site_parts.feedback('reader', True))
        self.assertNotIn('cookie', site_parts.feedback('reader', True).split('<script>')[1].split('var S')[0].lower())


    def test_every_page_can_be_found_in_both_languages_without_tracking(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        has_ws = os.path.exists(os.path.join(SITE, 'workspace', 'index.html'))
        for folder in GROUP + TOOLS + ['sources'] + (['workspace'] if has_ws else []):
            s = page(folder)
            url = site_parts.SITE_URL + (folder + '/' if folder else '')
            self.assertEqual(s.count('<link rel="canonical" href="%s">' % url), 1, folder)
            self.assertIn('hreflang="ja" href="%s?lang=ja"' % url, s, folder)
            self.assertIn('application/ld+json', s, folder)
            self.assertIn({'': 'Open Scripture Systems | ', 'workshop': 'Open Word | ', 'workspace': ' | Open Word', 'join': ' | Open Scripture Systems'}.get(folder, ' | Open Scripture Systems'), re.search(r'<title>(.*?)</title>', s).group(1), folder)
            if folder != 'workspace':  # its description depends on the build (which Japanese text, draft links or not)
                self.assertIn(site_parts.DESCRIBE_JA[folder], s, folder)
            self.assertNotIn('noindex', s, folder)
            for tracker in ('googletagmanager', 'google-analytics', 'gtag(', 'plausible', 'goatcounter', 'document.cookie'):
                self.assertNotIn(tracker, s, (folder, tracker))
        for folder in GROUP + TOOLS + ['sources']:
            self.assertIn(site_parts.NO_DATA, page(folder), folder)
        with open(os.path.join(SITE, 'sitemap.xml'), encoding='utf8') as f:
            sm = f.read()
        self.assertEqual('<loc>%sworkspace/?lang=ja</loc>' % site_parts.SITE_URL in sm, has_ws)
        self.assertIn('<loc>%sreader/?lang=ja</loc>' % site_parts.SITE_URL, sm)
        self.assertIn('<loc>%slearn/</loc>' % site_parts.SITE_URL, sm)  # the learning app is a page people search for
        self.assertNotIn('<loc>%slab/</loc>' % site_parts.SITE_URL, sm)  # only a redirect to the home page
        with open(os.path.join(SITE, 'llms.txt'), encoding='utf8') as f:
            ll = f.read()
        self.assertEqual('workspace/' in ll, has_ws)
        self.assertIn('%slearn/' % site_parts.SITE_URL, ll)
        self.assertIn('Gospelingo', ll.splitlines()[0])
        self.assertEqual('href="../workspace/"' in page('reader'), has_ws)  # no link to a page that is not there
        self.assertEqual('href="../workspace/"' in page('workshop'), has_ws)
        self.assertEqual('href="../workspace/?word=G746#kougo-draft"' in page('read'), has_ws)
        for church in ('Acts 2', 'Acts2', 'Gracepoint'):
            self.assertNotIn(church, ll + page() + page('workshop') + no_example(page('join')))
        if has_ws:
            with open(os.path.join(SITE, 'workspace', 'data', 'manifest.json'), encoding='utf8') as f:
                m = json.load(f)
            # what the pages say about the workspace must match what this build holds
            self.assertEqual('do not cite them as a checked concordance' in ll, m['alignment']['present'])
            self.assertNotIn('machine draft', page('workshop'))  # the tools page says what the workspace is, not how its links were made
            self.assertEqual('Kougo-yaku' in ll, 'kougo' in m['texts'])
            self.assertEqual('Kougo-yaku' in page('workshop'), 'kougo' in m['texts'])
            self.assertEqual(os.path.exists(os.path.join(SITE, 'workspace', 'data', 't', 'kougo')), 'kougo' in m['texts'])
            self.assertIn(m['ja'], m['texts'])

    def test_verse_text_keeps_its_closing_quotes_and_has_no_source_markers(self):
        d = os.path.join(SITE, 'finder', 'data')
        with open(os.path.join(d, 'Mat.json'), encoding='utf8') as f:
            mat = {v[0]: v[1] for v in json.load(f)}
        self.assertTrue(mat[14029].startswith('\u201cCome,\u201d said Jesus.'), mat[14029][:40])
        self.assertIn('three shelters, one for You', mat[17004])
        for name in os.listdir(d):
            with open(os.path.join(d, name), encoding='utf8') as f:
                for v in json.load(f):
                    self.assertNotIn('vvv', v[1], v[0])
                    self.assertNotIn('\u2014', v[1], v[0])
        self.assertNotIn('God s ', page('workbench') + open(os.path.join(SITE, 'workbench', 'data', 'Jhn.1.json'), encoding='utf8').read())
        self.assertIn('NO_BRIEF', page('factbook'))


    def test_update_log_page_and_banner(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import site_parts
        u = site_parts.updates()
        self.assertEqual([e['date'] for e in u], sorted((e['date'] for e in u), reverse=True))  # newest first
        s = page('updates')
        for e in u:
            self.assertIn(e['en'], s)
        latest = u[0]['date'] + '#' + str(len(u))
        for folder in GROUP + TOOLS + ['sources', 'updates', 'workspace']:
            self.assertIn('ows-updates', page(folder), folder)
            self.assertIn(json.dumps(latest), page(folder), folder)
            self.assertIn("if (!seen) { try { localStorage.setItem(KEY, LATEST); }", page(folder), folder)  # a first visit shows no notice
        self.assertIn('href="../updates/"', page('reader'))
        with open(os.path.join(SITE, 'sitemap.xml'), encoding='utf8') as f:
            self.assertIn('updates/', f.read())


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(os.path.exists(os.path.join(SITE, 'workspace', 'data', 'manifest.json')), 'site/ has no workspace')
class OldTestamentHoldTests(unittest.TestCase):
    """The Old Testament ships in every text that has it; the Kougo-yaku Old Testament goes out with the same risk note as
    its New Testament (card k20-1118-bible-29), and --with kougo-ot-hold would leave it out."""

    def test_old_testament_texts(self):
        import json
        m = json.load(open(os.path.join(SITE, 'workspace', 'data', 'manifest.json'), encoding='utf8'))
        ot = [c for c, b in m['books'].items() if b.get('ot')]
        self.assertEqual(len(ot), 39)
        for text in ('hbo', 'bungo', 'kougo'):
            self.assertTrue(os.path.exists(os.path.join(SITE, 'workspace', 'data', 't', text, 'Gen', '1.json')), text)
        self.assertFalse(set(m['texts']['kougo'].get('books') or ot) - set(m['order']))
        kougo = [s for s in m['sources'] if s['id'] == 'kougo'][0]
        self.assertIn('1955', kougo['name'])
        self.assertIn('remove', kougo['license'].lower())  # the risk note and the takedown promise travel with the text

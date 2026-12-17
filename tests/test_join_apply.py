"""The full volunteer application page, /join/apply/ (frontends/home/join-apply.html).

The group's owner, 2026-12-16: "Don't allow quick apply. Make it a long form so if we do get applications, it's legit.
Put all the stuff in there, the verification of language and all that too." And on faith: "I would rather have it
comprehensive. Do the same thing as we put on the form." So the page is long, carries the whole statement of faith of
the Join page (one copy, read from join.html at build time). On 2026-12-16 the owner chose to keep the two Google Form
buttons of the Join page "until /join/apply/ can take answers, then swap everything in one release": since then the
page sends each application as one note to the store of the Feedback button (frontends/apply.json), and the Join page
links no Google Form. These tests read the sources and the page as the build fills it; they need no built site."""
import html as html_mod
import html.parser
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import apply_samples  # noqa: E402
import build_site  # noqa: E402
import site_parts  # noqa: E402

FOLDER = 'join/apply'
SRC = os.path.join(ROOT, 'frontends', 'home', 'join-apply.html')
ROLES = ['japanese-reviewer', 'greek-reviewer', 'designer', 'engineer', 'project-owner', 'other']
CODES = ('ja', 'es', 'zh', 'fr')
DASH = re.compile('[%s%s]' % (chr(0x2014), chr(0x2013)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf8') as f:
        return f.read()


def page(cfg=None, kougo=True):
    return site_parts.apply_page(read('frontends', 'home', 'join-apply.html'), cfg=cfg, kougo=kougo)


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


class Words(html.parser.HTMLParser):
    """The text a reader is shown, as the language script meets it: each piece of text outside script, style, noscript
    and translate="no", and the attributes it translates."""
    VOID = ('meta', 'input', 'br', 'img', 'link', 'hr')

    def __init__(self):
        super().__init__()
        self.stack, self.found = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if not self.quiet() and a.get('translate') != 'no':
            self.found += [norm(a[k]) for k in ('placeholder', 'aria-label', 'title', 'alt') if a.get(k)]
        if tag not in self.VOID:
            self.stack.append((tag, a))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    def quiet(self):
        return any(t in ('script', 'style', 'noscript') or a.get('translate') == 'no' for t, a in self.stack)

    def handle_data(self, data):
        if norm(data) and re.search('[A-Za-z]', data) and not self.quiet():
            self.found.append(norm(data))


class Registered(unittest.TestCase):
    def test_the_page_is_a_page_of_the_site_with_a_name_in_every_language(self):
        self.assertTrue(os.path.exists(SRC))
        self.assertIn(('frontends/home/join-apply.html', FOLDER), build_site.OTHER_PAGES)
        self.assertIn(FOLDER, build_site.DESCRIBE)
        self.assertEqual(site_parts.NAME_EN[FOLDER], 'Apply to volunteer')
        self.assertEqual(site_parts.TITLE[FOLDER][0], 'Apply to volunteer | Open Scripture Systems')
        for table in (site_parts.NAME_JA, site_parts.DESCRIBE_JA):
            self.assertTrue(table[FOLDER])
        for code in ('es', 'zh', 'fr'):
            meta = site_parts.strings(code)['meta']
            for part in ('names', 'titles', 'descriptions'):
                self.assertTrue(meta[part].get(FOLDER), (code, part))
        self.assertIn('<title>Apply to volunteer</title>', read('frontends', 'home', 'join-apply.html'))
        self.assertIn('<body class="ows-page">', read('frontends', 'home', 'join-apply.html'))

    def test_it_is_a_project_page_under_the_landing_page_it_belongs_to(self):
        self.assertIn(FOLDER, site_parts.TIERS['project'])
        for rel in ('join/apply/index.html', 'ja/join/apply/index.html', 'fr/join/apply/index.html'):
            self.assertEqual(site_parts.tier_of(rel), 'project', rel)
        self.assertEqual(site_parts.tier_of('join/index.html'), 'landing')
        self.assertEqual(site_parts.tier_of('ja/join/index.html'), 'landing')
        self.assertEqual(site_parts.tier_of('languages/nagoya/index.html'), 'project')  # a page under a folder still takes its tier

    def test_its_address_is_permanent_in_every_language_and_in_the_sitemap_list(self):
        links = site_parts.links()
        for p in ['join/apply/'] + [c + '/join/apply/' for c in CODES]:
            self.assertIn(p, links['permanent'], p)
            self.assertIn(p, links['not_live_yet'], p)  # until the release that carries it is live
        self.assertIn("'join', 'join/apply', 'read'", read('scripts', 'site_parts.py'))

    def test_each_role_on_the_join_page_has_an_apply_button_and_how_to_join_leads_to_the_application(self):
        join = read('frontends', 'home', 'join.html')
        got = re.findall(r'<a class="ows-btn" href="\./apply/\?role=([a-z-]+)">([^<]+)</a>', join)
        self.assertEqual(sorted(set(r for r, _ in got)), sorted(ROLES))
        self.assertEqual(len(got), 7)
        self.assertEqual(len(set(w for _, w in got)), 7)  # each button says where it goes
        self.assertEqual(join.count('ows-btn-main" href="./apply/"'), 1)  # How to join: the one main button to the application
        self.assertNotIn('__FORM__', join)
        self.assertLess(join.index('<h2 id="form">'), join.index('ows-btn-main" href="./apply/"'))
        self.assertIn('<a class="ows-btn ows-btn-main" href="#paths">See the two ways to join</a>', join)


class Faith(unittest.TestCase):
    def test_the_statement_of_faith_is_the_join_pages_own_word_for_word(self):
        join, src, built = read('frontends', 'home', 'join.html'), read('frontends', 'home', 'join-apply.html'), page()
        section = join[join.index('<h2 id="faith">'):join.index('<h2 id="form">')]
        lines = re.findall(r'<li>(.*?)</li>', section)
        self.assertEqual(len(lines), 6)
        ours = re.findall(r'<li>(.*?)</li>', built[built.index('id="ap-church"'):built.index('name="faith"')])
        self.assertEqual(ours, lines)
        for sentence in ('Everyone who joins agrees to this short statement of faith.', 'Christians from any denomination who agree with this statement are welcome.'):
            self.assertIn('<p>%s</p>' % sentence, section)
            self.assertIn('<p>%s</p>' % sentence, built)
        # one copy: the page's own file holds only the place the build fills, so the two can never drift apart
        self.assertEqual(src.count('__FAITH__'), 1)
        for line in lines:
            self.assertNotIn(line, src)
        # the answer the owner asked for, and no further doctrine question
        self.assertEqual(re.findall(r'name="faith" value="(\w+)"', built), ['yes', 'no', 'question'])
        self.assertIn('<legend>Do you agree with this statement of faith?</legend>', built)

    def test_the_safety_note_is_the_join_pages_own(self):
        join, src, built = read('frontends', 'home', 'join.html'), read('frontends', 'home', 'join-apply.html'), page()
        note = re.search(r'<div class="ows-note"><p><strong>If being known for this.*?</div>', join, re.S).group(0)
        self.assertIn(note, built)
        self.assertLess(built.index(note), built.index('<form'))
        self.assertNotIn('could put you', src)

    def test_the_one_example_of_a_way_of_life_stays_on_the_join_page(self):
        """tests/test_no_church_names.py allows that one sentence on the Join page alone."""
        for s in (read('frontends', 'home', 'join-apply.html'), page(), page(kougo=False)):
            self.assertIsNone(re.search(r'acts ?2|gracepoint', s, re.I))


class Store(unittest.TestCase):
    def test_the_store_is_the_feedback_buttons(self):
        cfg = site_parts.apply_config()
        self.assertEqual(sorted(cfg), ['_readme', 'store'])
        self.assertEqual(cfg['store'], 'feedback')
        fb, got = site_parts.feedback_config(), site_parts.apply_store()
        self.assertEqual(got['endpoint'], fb['endpoint'])
        self.assertRegex(got['endpoint'], r'^https://docs\.google\.com/forms/d/e/[\w-]+/formResponse$')
        self.assertEqual(got['fields'], fb['fields'])
        self.assertEqual(sorted(got['fields']), ['contact', 'lang', 'message', 'page'])
        self.assertEqual(got['page'], 'join/apply')
        self.assertEqual(got['order'], list(site_parts.APPLY_FIELDS))

    def test_the_page_is_open_and_posts_one_note_as_the_feedback_button_does(self):
        s, fb = page(), site_parts.feedback_config()
        self.assertNotIn('id="ap-closed"', s)
        self.assertNotIn('not open yet', s)
        self.assertIn('<button type="submit" class="ows-btn ows-btn-main" id="ap-send">Send my application</button>', s)
        conf = json.loads(re.search(r'var CFG = (\{.*?\});\n', s).group(1))
        self.assertEqual(conf, site_parts.apply_store())
        self.assertIn(json.dumps(fb['endpoint']), s)
        self.assertIn('"page": "join/apply"', s)
        post = "fetch(CFG.endpoint, { method: 'POST', mode: 'no-cors', body: body, credentials: 'omit', referrerPolicy: 'no-referrer' })"
        self.assertIn(post, s)
        self.assertIn(post, site_parts.FEEDBACK)
        # one note: a first line that says what it is, then "<question>: <answer>" for each answer given, in the order of the page
        for line in ("lines = ['Volunteer application'];",
                     "CFG.order.forEach(function (k) { if (a[k]) lines.push(k + ': ' + a[k]); });",
                     "body.set(CFG.fields.message, lines.join('\\n'));",
                     "body.set(CFG.fields.page, CFG.page);",
                     "body.set(CFG.fields.lang, a.page_lang);",
                     "body.set(CFG.fields.contact, a.email);"):
            self.assertIn(line, s)
        self.assertLess(s.index('var bad = check();'), s.index('fetch(CFG.endpoint'))
        self.assertNotIn(' action=', s)  # the form itself goes nowhere

    def test_any_other_store_stops_the_build(self):
        for cfg in ({}, {'store': ''}, {'store': 'apply'}, {'endpoint': 'https://docs.google.com/forms/d/e/x/formResponse'}):
            with self.assertRaises(AssertionError):
                site_parts.apply_store(cfg)
            with self.assertRaises(AssertionError):
                page(cfg)

    def test_every_control_of_the_page_reaches_one_question_of_the_store(self):
        s = page()
        names = set(re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="(\w+)"', s)) - {'website'}
        script = s[s.rindex('<script>'):]
        direct = set(re.findall(r"'(\w+)'", script[script.index('function answers()'):script.index('window.owsApply')]))
        made = {'agree': 'agreements'}
        made.update({'link%d' % i: 'link%d' % i for i in range(1, 6)})
        made.update({'link%d_why' % i: 'link%d' % i for i in range(1, 6)})
        made.update({'ref%d_%s' % (i, part): 'ref%d' % i for i in (1, 2) for part in ('name', 'relation', 'email')})
        fields = set(site_parts.APPLY_FIELDS)
        for n in sorted(names):
            self.assertIn(made.get(n, n), fields, n)
            if n not in made:
                self.assertIn(n, direct, n)
        reached = {made.get(n, n) for n in names} | {'page_lang'}
        self.assertEqual(sorted(fields - reached), [])


class Form(unittest.TestCase):
    def test_it_has_the_eight_parts_in_order(self):
        s = page()
        heads = re.findall(r'<h2 id="\w+">(\d\. [^<]+)</h2>', s)
        self.assertEqual(heads, ['1. You', '2. Role', '3. Faith and church', '4. Experience', '5. Languages', '6. Sample task', '7. Time and references', '8. Agreements'])

    def test_the_six_roles_and_the_link_that_picks_one(self):
        s = page()
        self.assertEqual(re.findall(r'name="role" value="([a-z-]+)"', s), ROLES)
        self.assertIn("var ROLES = %s;" % json.dumps(ROLES).replace('"', "'"), s)
        self.assertIn(r"/[?&]role=([a-z-]+)/.exec(location.search)", s)
        used = set(' '.join(re.findall(r'data-roles="([^"]+)"', s)).split())
        self.assertEqual(sorted(used), sorted(ROLES))  # every role opens something of its own
        whens = re.findall(r'<\w+[^>]*\bdata-when="([^"]+)"', s)
        self.assertEqual(len(whens), 11)  # eight of the first page, and three of the path a person comes by
        for when in whens:
            name, value = re.match(r'^(\w+)~?=([\w-]+)$', when).groups()
            self.assertIn('name="%s" value="%s"' % (name, value), s, when)

    def test_the_language_questions(self):
        s = page()
        self.assertEqual(re.findall(r'name="languages" value="(\w+)"', s), ['ja', 'en', 'grc', 'hbo', 'other'])
        for name in ('ja_native', 'ja_years', 'ja_cefr', 'ja_jlpt', 'en_native', 'en_years', 'en_cefr', 'grc_years', 'grc_level', 'hbo_years', 'hbo_level', 'languages_other'):
            self.assertIn('name="%s"' % name, s)
        cefr = s[s.index('id="ap-ja-cefr"'):s.index('id="ap-ja-jlpt"')]
        self.assertEqual(re.findall(r'<option value="([A-C][12])">', cefr), ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'])
        jlpt = s[s.index('id="ap-ja-jlpt"'):s.index('data-when="languages~=en"')]
        self.assertEqual(re.findall(r'<option value="(N\d)">', jlpt), ['N5', 'N4', 'N3', 'N2', 'N1'])
        self.assertIn("'This role needs New Testament Greek and Japanese.'", s)

    def test_the_four_agreements_are_required_and_the_code_of_conduct_is_linked(self):
        s = page()
        self.assertEqual(re.findall(r'<input type="checkbox" name="agree" value="(\w+)" required>', s), ['unpaid', 'licence', 'conduct', 'adult'])
        self.assertIn('<a href="https://github.com/open-scripture-systems/.github/blob/main/CODE_OF_CONDUCT.md">Read the Code of Conduct</a>', s)
        self.assertIn('name="anything_else"', s)
        self.assertNotIn('required', re.search(r'<textarea[^>]*name="anything_else"[^>]*>', s).group(0))

    def test_no_file_is_taken_a_hidden_field_stands_in_for_a_captcha_and_the_page_says_where_answers_go(self):
        s = page()
        self.assertNotIn('type="file"', s)
        self.assertIn('<p class="ap-web" aria-hidden="true" translate="no"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></p>', s)
        self.assertIn('if (form.elements.website.value) { done(); return; }', s)
        self.assertLess(s.index('form.elements.website.value'), s.index('fetch(CFG.endpoint'))
        line = 'Your answers go to a Google Form, so Google receives them. They are read privately by the project lead and are not published.'
        self.assertIn(line, s)
        self.assertLess(s.index(line), s.index('id="ap-send"'))
        self.assertLess(s.index('id="ap-send"') - s.index(line), 400)

    def test_it_promises_no_date_reply_or_meeting(self):
        s = page()
        # the questions about the path ask a person for a number of weeks; they are held to their own test (Paths)
        s = s[:s.index('<div id="ap-path">')] + s[s.index('<p>We do not ask for your address'):]
        text = re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)>.*?</\1>', ' ', s[s.index('<div class="wrap">'):], flags=re.S))
        for word in (r'within \d', r'\bdays?\b', r'\bweeks\b', 'we will reply', 'get back to you', 'interview', r'\bcall\b', 'meeting', 'soon'):
            self.assertIsNone(re.search(word, text, re.I), word)

    def test_every_question_is_a_part_of_the_design_system(self):
        s = page()
        css, gallery, doc = read('design', 'components.css'), read('design', 'gallery.html'), read('design', 'components.md')
        for cls in ('ows-form', 'ows-field', 'ows-input', 'ows-hint', 'ows-checks', 'ows-check', 'ows-error'):
            self.assertIn('.' + cls, css, cls)
            self.assertIn('class="' + cls, gallery, cls)
            self.assertIn(cls, doc, cls)
        self.assertIn('## Form', doc)
        own = re.search(r'<style>(.*?)</style>', read('frontends', 'home', 'join-apply.html'), re.S).group(1)
        rules = re.findall(r'^([^/\s][^{]*)\{', own, re.M)
        self.assertEqual([r.strip() for r in rules], ['*', '.soon', '.ap-web'])  # the page brings no look of its own
        for tag in re.findall(r'<(?:input|textarea)\b[^>]*>', s):
            if 'type="radio"' in tag or 'type="checkbox"' in tag or 'name="website"' in tag:
                continue
            self.assertIn('class="ows-input"', tag, tag)
        for tag in re.findall(r'<select\b[^>]*>', s):
            self.assertIn('class="ows-select"', tag, tag)
        for m in re.finditer(r'<(?:input|textarea|select)\b[^>]*\bid="([\w-]+)"', s):
            self.assertIn('<label for="%s">' % m.group(1), s, m.group(1))  # every field has its label


class Samples(unittest.TestCase):
    def test_five_word_links_and_one_verse_are_in_the_page_as_the_data_has_them(self):
        d, s = site_parts.apply_samples(), page()
        self.assertEqual(len(d['links']), 5)
        for i, l in enumerate(d['links'], 1):
            self.assertTrue(l['ja'] and l['greek'] and l['strong'].startswith('G'))
            self.assertIn('<p lang="ja" translate="no">%s<b>%s</b>%s</p>' % (l['before'], l['ja'], l['after']), s)
            self.assertIn('<span class="w" lang="grc">%s</span><span class="g" lang="en">%s</span><span class="n">%s</span>' % (l['greek'], l['gloss'], l['strong']), s)
            self.assertEqual(re.findall(r'name="link%d" value="(\w+)" required' % i, s), ['right', 'wrong', 'unsure'])
            self.assertIn('name="link%d_why"' % i, s)
        v = d['verse']
        self.assertIn('<p lang="grc" translate="no">%s</p>' % v['greek'], s)
        self.assertIn('<p lang="ja" translate="no">%s</p>' % v['ja'], s)
        self.assertIn('name="greek_suggestion"', s)
        for credit in ('Kougo-yaku (1954)', 'SBLGNT, CC BY 4.0', 'STEPBible TAGNT, CC BY 4.0', 'Freedom Bible from eBible.org, public domain'):
            self.assertIn(credit, s)
        self.assertEqual(s.count('<a href="../../sources/">Every source and its licence</a>'), 2)
        self.assertNotIn('<rt>', s)  # no readings are shown with the Kougo-yaku (scripts/learn_pack.py, SHOW_KOUGO)

    def test_the_sample_file_names_its_sources_and_holds_only_open_texts(self):
        d = site_parts.apply_samples()
        self.assertEqual(sorted(d['sources']), ['jpnm', 'kougo', 'sblgnt', 'tagnt'])
        self.assertTrue(d['sources']['kougo'].startswith('Public domain in Japan'))
        self.assertTrue(d['sources']['jpnm'].startswith('Public domain'))
        self.assertEqual(d['sources']['sblgnt'], 'CC BY 4.0')
        self.assertEqual(d['sources']['tagnt'], 'CC BY 4.0')
        self.assertEqual([(l['book'], l['chapter'], l['verse'], l['g']) for l in d['links']], list(apply_samples.LINKS))

    @unittest.skipUnless(os.path.exists(os.path.join(apply_samples.DATA, 'manifest.json')), 'needs the Study Workspace data (scripts/build_workspace.py)')
    def test_the_sample_file_is_what_the_workspace_data_gives(self):
        self.assertEqual(apply_samples.build(), site_parts.apply_samples())

    def test_a_build_without_the_kougo_yaku_leaves_its_sample_out(self):
        s = page(kougo=False)
        self.assertNotIn('name="link1"', s)
        self.assertNotIn('Kougo-yaku', s)
        self.assertNotIn(site_parts.apply_samples()['links'][4]['after'], s)
        self.assertIn('id="ap-task" data-roles="greek-reviewer designer engineer project-owner"', s)
        self.assertIn('name="greek_suggestion"', s)


class Languages(unittest.TestCase):
    def shown(self):
        s = page()
        w = Words()
        w.feed(s[s.index('<div class="wrap">'):s.rindex('<script>')])
        script = s[s.rindex('<script>'):]
        said = re.findall(r"(?:mark\(c, |textContent = )'([^']+)'", script)
        self.assertGreaterEqual(len(said), 10)
        join = re.findall(r'href="\./apply/\?role=[a-z-]+">([^<]+)</a>', read('frontends', 'home', 'join.html'))
        return w.found + said + join + ['Apply to volunteer'] + Paths.door_words()

    def test_every_string_has_all_five_languages(self):
        shown = self.shown()
        self.assertGreater(len(set(shown)), 140)
        for code in CODES:
            d = site_parts.strings(code)
            pats = [re.compile(p[0]) for p in d['patterns']]
            for k in shown:
                if isinstance(k, tuple):
                    continue  # a paragraph with a link in it: Paths.test_every_string_of_the_doors_has_all_five_languages
                if re.match(r'^John \d+:\d+$', k):
                    self.assertIn('John', d['books'], code)  # a reference is written from the language's book names
                    continue
                if re.match(r'^N[1-5]$', k):
                    continue  # the levels of the JLPT are their own names
                got = d['text'].get(k)
                if got is None and any(p.match(k) for p in pats):
                    continue
                self.assertTrue(got, (code, k))
                self.assertIsNone(DASH.search(got), (code, k))

    def test_one_word_answers_sit_where_the_language_script_translates_them(self):
        """A key of one word is only swapped inside the elements of oneWordIn (label, legend, option, h3, ...)."""
        s = page()
        for word in ('Yes', 'No', 'Designer', 'Engineer', 'Right', 'Wrong', 'Japanese', 'English'):
            self.assertRegex(s, r'(?:<label class="ows-check"><input [^>]*> |<h3>)%s</(?:label|h3)>' % word, word)
        for sel in ('label', 'legend', 'option', 'h3', 'button'):
            self.assertIn(sel, [x.strip() for x in site_parts.strings('ja')['oneWordIn'].split(',')])

    def test_the_japanese_is_polite_and_names_the_page(self):
        ja = site_parts.strings('ja')['text']
        self.assertEqual(ja['Apply to volunteer'], 'ボランティア応募フォーム')
        self.assertTrue(ja['Which role are you applying for?'].endswith('ますか。'))
        self.assertTrue(ja['Please answer this question.'].endswith('ください。'))
        self.assertNotIn('Applications are not open yet. Nothing is sent from this page.', ja)  # open since 2026-12-16


class Paths(unittest.TestCase):
    """The two doors of the Join page and the question that follows them on the application page. The group's owner,
    2026-12-16: "people who are laid off and don't need to make as much money and want to do something else for Jesus"
    and "college students, master students, or just students who want internship experience, and they can write it in
    the resume as an internship"; "I'm down to give a word of recommendation"; "It's probably 4 weeks minimum, and then
    probably 5 hours a week minimum"; "Maybe we should say it's a volunteer internship". Decided on his board the same
    day, as working numbers he can change: the minimum time is by role (site_parts.JOIN_TERMS, "roles"), not one line
    for everyone; the student door says in four plain lines what a volunteer internship is and is not; and the application
    page no longer says who else reads a sample task. Since 2026-12-16 How to join on the Join page leads to the
    application, and a general question goes to the Feedback button."""
    STUDENT_LINES = ('This is unpaid volunteer work.', 'Open Scripture Systems is a volunteer group, not a company.', 'You can stop at any time.',
                     'No job is offered at the end.')
    DEPENDS = 'The minimum depends on the role.'
    FORM_LINE = 'To join, send the application. You can start from one of the two ways to join at the top of this page, or here.'
    CUT = ('For the Japanese reviewer role, a native speaker of Japanese reads your sample task.',
           'For the Greek reviewer role, we do not have a Greek reader yet. Those applications wait until one joins.')
    KEPT = ('Please name two people who know you and are not your family. Ask them first. We tell you before we write to either of them.',
            'The project lead reads each application.')
    DOORS = (('between-jobs', 'Apply between jobs'), ('student', 'Apply as a student'))
    UNDER = 'This is unpaid volunteer work, and you can stop whenever you need to. Outside the two ways above, there is no minimum amount of time.'

    @staticmethod
    def join():
        return site_parts.join_terms(read('frontends', 'home', 'join.html'))

    @classmethod
    def doors(cls):
        s = cls.join()
        return re.findall(r'<section class="ows-track" id="([a-z-]+)" aria-labelledby="([a-z-]+)"><h3 id="\2">([^<]+)</h3>(.*?)</section>', s, re.S)

    @classmethod
    def door_words(cls):
        """Every piece of text of the goal and the two doors, as the language script meets it (a paragraph with a link
        in it is one block)."""
        s = cls.join()
        part = s[s.index('<div class="ows-statement">'):s.index('<p class="ows-lede">')]
        out = [cls.UNDER]
        for tag, inner in re.findall(r'<(p|h2|h3|a|li|dt|dd)\b[^>]*>(.*?)</\1>', part, re.S):
            if tag == 'p' and '<a ' in inner:
                out.append(('block', norm(re.sub(r'<[^>]+>', '', inner))))
            elif '<' not in inner:
                out.append(norm(html_mod.unescape(inner)))
        return out

    def test_the_goal_is_said_first_and_plainly(self):
        s = self.join()
        self.assertIn('<p class="ows-statement-main">Our goal is to bring people closer to Jesus.</p>', s)
        self.assertIn('<p>We build open source scripture software in many languages. Study tools like Logos and lessons like Duolingo are mostly English only today. We are making them for the gospel, in more languages.</p>', s)
        self.assertEqual(s.count('class="ows-statement"'), 1)  # design/components.md, Statement box: one a page
        self.assertLess(s.index('<h1>'), s.index('class="ows-statement"'))
        self.assertLess(s.index('class="ows-statement"'), s.index('ows-btn'))  # before any button
        self.assertLess(s.index('class="ows-statement"'), s.index('<div class="ows-split">'))
        self.assertLess(s.index('<div class="ows-split">'), s.index('<h2 id="short">'))

    def test_there_are_two_doors_each_with_one_button_to_the_application(self):
        doors = self.doors()
        self.assertEqual([d[0] for d in doors], ['between-jobs', 'student'])
        self.assertEqual([d[2] for d in doors], ['Between jobs', site_parts.JOIN_TERMS['student_name']])
        for (slug, _, _, body), (want, words) in zip(doors, self.DOORS):
            self.assertEqual(re.findall(r'<a class="ows-btn" href="([^"]+)">([^<]+)</a>', body), [('./apply/?path=' + want, words)])
            self.assertEqual(len(re.findall(r'<(p|li)>This is unpaid volunteer work\.</\1>', body)), 1, slug)  # said once in each door
            self.assertEqual(body.count('unpaid'), 1, slug)
            self.assertEqual(body.count('<a href="#roles">the roles below</a>: word link verifier (multi-language), Greek reviewer, designer, engineer or project owner.'), 1, slug)
        s = self.join()
        self.assertIn('<h2 id="roles">', s)
        self.assertEqual(s.count('class="ows-btn" href="./apply/?path='), 2)  # the two doors (the Propose line links path=other in its text)
        # built from parts the design system has; the page brings no look of its own for them
        css = read('design', 'components.css')
        for cls in ('.ows-split {', '.ows-track {', '.ows-statement {'):
            self.assertIn(cls, css)
        own = re.search(r'<style>(.*?)</style>', read('frontends', 'home', 'join.html'), re.S).group(1)
        self.assertEqual([r.strip() for r in re.findall(r'^([^/\s][^{]*)\{', own, re.M)], ['*'])

    def test_each_door_says_its_time_and_the_student_door_what_can_be_listed(self):
        between, student = [d[3] for d in self.doors()]
        self.assertIn('<p>The timeframe is open. We agree on it together by talking it through.</p>', between)
        self.assertIn('<p>The term is fixed. We agree on it together at the start.</p>', student)
        self.assertIn('<p>What you can list on your resume: an internship with Open Scripture Systems, your role by name and the agreed period.</p>', student)
        self.assertIn('<p>When you finish the agreed term, the project lead gives you a word of recommendation.</p>', student)
        self.assertNotIn('recommendation', between)

    def test_the_doors_promise_nothing_else(self):
        s = self.join()
        text = norm(re.sub(r'<[^>]+>', ' ', s[s.index('<div class="ows-statement">'):s.index('<h2 id="short">')]))
        for word in (r'\bpa(?:y|id)\b(?<!unpaid)', 'salary', 'stipend', 'certificate', r'\bjob offer', 'hire', 'we will reply', 'get back to you', r'within \d', r'\bdays?\b',
                     'interview', r'\bcall\b', 'meeting', 'soon', r'20\d\d', 'Kentaro', 'guarantee'):
            self.assertIsNone(re.search(word, text, re.I), word)
        self.assertEqual(text.count('unpaid'), 3)  # each door, and the line under them
        self.assertIn('<p>%s</p>' % self.UNDER, s)

    def test_the_student_door_says_in_four_lines_what_it_is_and_is_not(self):
        between, student = [d[3] for d in self.doors()]
        lines = re.findall(r'<li>([^<]+)</li>', student)
        self.assertEqual(tuple(lines), self.STUDENT_LINES)
        self.assertLess(student.index('<ul>'), student.index('<p>'))  # beside the name: the first thing under it
        self.assertNotIn('<li>', between)
        for code in CODES:
            text = site_parts.strings(code)['text']
            for line in self.STUDENT_LINES:
                self.assertTrue(text.get(line), (code, line))
        ja = site_parts.strings('ja')['text']
        for line in self.STUDENT_LINES:
            self.assertRegex(ja[line], '(?:です|ます|ません)。$', line)  # polite form

    def test_the_minimum_time_is_by_role_and_written_in_one_place(self):
        t = site_parts.JOIN_TERMS
        self.assertEqual(sorted(t), ['roles', 'student_name'])
        # the working numbers of 2026-12-16: weeks and hours a week, each from and to; none for the project owner
        self.assertEqual(t['roles'], (
            ('japanese-reviewer', 'Word link verifier (multi-language)', (4, 4), (2, 2)),
            ('greek-reviewer', 'Greek reviewer', (8, 8), (2, 3)),
            ('designer', 'Designer', (8, 8), (5, 5)),
            ('engineer', 'Engineer', (8, 12), (8, 10)),
            ('project-owner', 'Project owner', None, None)))
        self.assertEqual([r[0] for r in t['roles']], ROLES[:5])  # the roles of the application page, all but Something else
        said = ['4 weeks, at 2 hours a week', '8 weeks, at 2 to 3 hours a week', '8 weeks, at 5 hours a week', '8 to 12 weeks, at 8 to 10 hours a week', 'Agreed by talking it through']
        self.assertEqual([site_parts.role_minimum(w, h) for _, _, w, h in t['roles']], said)
        join, src = read('frontends', 'home', 'join.html'), read('frontends', 'home', 'join-apply.html')
        self.assertEqual(join.count('<p>%s</p>\n      __ROLE_MINIMUMS__\n' % self.DEPENDS), 2)
        self.assertEqual((join.count('__ROLE_MINIMUMS__'), src.count('__ROLE_MINIMUMS__')), (2, 1))
        self.assertEqual((join.count('__STUDENT_NAME__'), src.count('__STUDENT_NAME__')), (1, 1))
        self.assertIn('  var MIN = __ROLE_MINIMUMS__;\n', src)
        for source in (join, src):  # no number of weeks or hours and no copy of the name is typed into a page
            self.assertIsNone(re.search(r'minimum is \d|\d+ (?:to \d+ )?weeks|, at \d|name="(?:student|between)_\w+"[^>]* min="|__MIN_', source))
            self.assertNotIn(t['student_name'], source)
        self.assertIn('site_parts.join_terms(s)', read('scripts', 'build_site.py'))
        built = self.join()
        self.assertNotIn('__', re.sub(r'__SOCIAL__', '', built))
        want = '<dl class="ows-defs">%s</dl>' % ''.join('<dt>%s</dt><dd>%s</dd>' % (r[1], m) for r, m in zip(t['roles'], said))
        for _, _, _, body in self.doors():  # each door: one short line, then the five roles with the minimum of each
            self.assertEqual(body.count('<p>%s</p>\n      %s\n' % (self.DEPENDS, want)), 1)
            self.assertEqual(body.count('<dl'), 1)
            self.assertIsNone(re.search(r'The minimum is \d', body))
        self.assertIn('.ows-track .ows-defs {', read('design', 'components.css'))  # the list is a part of the design system
        self.assertIn('<p>%s</p>' % self.UNDER, built)  # outside the two ways there is still no minimum

    def test_the_application_shows_the_minimum_of_the_chosen_role(self):
        t = site_parts.JOIN_TERMS
        ap = page()
        self.assertIsNone(re.search(r'__[A-Z_]+__', ap))
        data = json.loads(re.search(r'var MIN = (\{.*?\});\n', ap).group(1))
        self.assertEqual(data, {slug: None if w is None else {'weeks': list(w), 'hours': list(h)} for slug, _, w, h in t['roles']})
        self.assertEqual(list(data), ROLES[:5])
        # before a role is chosen, and for a role with no row, the plain sentence; no fixed number in the page itself
        hints = re.findall(r'<p class="ows-hint" id="(ap-(?:st|bt)-(?:weeks|length|hours)-hint)">([^<]+)</p>', ap)
        self.assertEqual([h[0] for h in hints], ['ap-st-weeks-hint', 'ap-st-hours-hint', 'ap-bt-length-hint', 'ap-bt-hours-hint'])
        self.assertEqual(set(h[1] for h in hints), {self.DEPENDS})
        body = ap[:ap.rindex('<script>')]
        self.assertIsNone(re.search(r'The minimum is|minimum for this role|name="(?:student|between)_\w+"[^>]* min="', body))
        script = ap[ap.rindex('<script>'):]
        for words in ("'The minimum for this role is ' + fromTo(m.weeks, 'weeks') + '.'", "'The minimum for this role is ' + fromTo(m.hours, 'hours a week') + '.'",
                      "'For this role, the time is agreed by talking it through.'", "'%s'" % self.DEPENDS,
                      "form.addEventListener('change', function () { show(); minimums(); });"):
            self.assertIn(words, script)
        for hint in ('ap-st-weeks-hint', 'ap-bt-length-hint', 'ap-st-hours-hint', 'ap-bt-hours-hint'):
            self.assertIn("['%s', " % hint, script)
        # a strings file holds the numbers as patterns, so a new number needs no new translation
        lines = ['12 weeks, at 9 hours a week', '12 weeks, at 9 to 11 hours a week', '12 to 16 weeks, at 9 hours a week', '12 to 16 weeks, at 9 to 11 hours a week',
                 'The minimum for this role is 12 weeks.', 'The minimum for this role is 12 to 16 weeks.',
                 'The minimum for this role is 9 hours a week.', 'The minimum for this role is 9 to 11 hours a week.']
        lines += [site_parts.role_minimum(w, h) for _, _, w, h in t['roles'] if w]
        for code in CODES:
            d = site_parts.strings(code)
            pats = [(re.compile(a), b) for a, b in d['patterns']]
            for line in lines:
                hit = [(a, b) for a, b in pats if a.match(line)]
                self.assertEqual(len(hit), 1, (code, line))
                n = len(re.findall(r'\d+', line))
                self.assertEqual(sorted(re.findall(r'\$\d', hit[0][1])), ['$%d' % i for i in range(1, n + 1)], (code, line))
                if code in ('ja', 'zh'):  # the whole line is in the language: no English word is left around the numbers
                    self.assertRegex(hit[0][0].sub(hit[0][1].replace('$', chr(92)), line), r'^[^A-Za-z]*\d[^A-Za-z]*$', (code, line))
                self.assertIsNone(DASH.search(hit[0][1]), (code, line))
            for k in (self.DEPENDS, 'For this role, the time is agreed by talking it through.', site_parts.JOIN_AGREED, t['student_name']) + tuple(r[1] for r in t['roles']):
                self.assertTrue(d['text'].get(k), (code, k))
            for k in d['text']:
                self.assertIsNone(re.search(r'[Mm]inimum[^.]* \d', k), (code, k))  # never as a fixed string
            for a, _ in d['patterns']:
                self.assertNotIn('The minimum is', a, code)  # the one line for everyone is gone

    def test_the_two_cut_lines_are_gone_and_the_two_kept_lines_stay(self):
        ap = page()
        w = Words()
        w.feed(ap[ap.index('<div class="wrap">'):ap.rindex('<script>')])
        for line in self.KEPT:
            self.assertEqual(w.found.count(line), 1, line)
        self.assertIn('<h2 id="after">After you send</h2>\n  <p>The project lead reads each application.</p>', ap)
        for source in (ap, self.join()):
            for words in self.CUT + ('native speaker of Japanese reads', 'Greek reader yet', 'wait until one joins'):
                self.assertNotIn(words, source)
        cut_in = {'ja': ('母語とする者があなたの課題', '読み手が加わるまで'), 'es': ('hablante nativo de japonés lee', 'esperan hasta que se una'),
                  'zh': ('日语母语者阅读你的', '要等到有这样的人加入'), 'fr': ('langue maternelle japonaise lit', "attendent qu'il y en ait un")}
        for code in CODES:
            d = site_parts.strings(code)
            for line in self.CUT:
                self.assertNotIn(line, d['text'], code)
            for line in self.KEPT:
                self.assertTrue(d['text'].get(line), (code, line))
            every = ' '.join(list(d['text'].values()) + list(d['blocks'].values()))
            for words in cut_in[code]:
                self.assertNotIn(words, every, code)
        ja = site_parts.strings('ja')['text']
        self.assertEqual(ja['The project lead reads each application.'], '応募は、代表者がすべて読みます。')
        self.assertTrue(ja[self.KEPT[0]].endswith('あなたにお知らせします。'))

    def test_how_to_join_points_to_the_doors_and_the_application(self):
        s = self.join()
        panel = s[s.index('<h2 id="form">'):]
        line = '<p>To join, send the application. You can start from <a href="#paths">one of the two ways to join</a> at the top of this page, or here.</p>'
        self.assertEqual(s.count(line), 1)
        self.assertLess(panel.index(line), panel.index('<p>The application asks for:</p>'))  # the first thing the panel says
        self.assertEqual(norm(re.sub(r'<[^>]+>', '', line)), self.FORM_LINE)
        self.assertIn('<h2 id="paths">', s)
        start = '<dd>When you are ready to commit to a role, choose one of the two ways to join at the top of this page. Each one opens the application. If you know someone on our team in person, write who in the application. For a general question, use the Feedback button in the corner of the page.</dd>'  # a dd is translated as one string, so it has no link
        self.assertEqual(s.count(start), 1)
        propose = s[s.index('<h2 id="propose">'):s.index('<h2 id="decides">')]
        self.assertIn('<a href="./apply/?path=other&amp;role=other">send the application</a>', propose)
        for words in ('short form', 'form below', 'form at the bottom', 'when the form asks', 'Google Form page'):
            self.assertNotIn(words, s, words)
        dd = start[4:start.index('</dd>')]
        for code in CODES:
            d = site_parts.strings(code)
            got = d['blocks'].get(self.FORM_LINE)
            self.assertTrue(got and got.count('<1>') == 1 and got.count('</1>') == 1, code)
            self.assertIsNone(DASH.search(got), code)
            got = d['text'].get(dd)
            self.assertTrue(got and '<' not in got, code)
            self.assertIsNone(DASH.search(got), code)
        self.assertTrue(site_parts.strings('ja')['blocks'][self.FORM_LINE].endswith('始められます。'))
        self.assertIn('「ご意見」ボタン', site_parts.strings('ja')['text'][dd])

    def test_the_application_asks_the_path_first_and_takes_it_from_the_link(self):
        s = page()
        self.assertEqual(re.findall(r'name="path" value="([a-z-]+)" required', s), ['between-jobs', 'student', 'other'])
        self.assertIn('<legend>Which describes you?</legend>', s)
        self.assertIn('value="student" required> %s</label>' % site_parts.JOIN_TERMS['student_name'], s)
        self.assertLess(s.index('<h2 id="you">'), s.index('name="path"'))
        self.assertLess(s.index('name="path"'), s.index('name="name"'))  # near the top: the first question
        self.assertIn("var PATHS = ['between-jobs', 'student', 'other'];", s)
        self.assertIn(r"/[?&]path=([a-z-]+)/.exec(location.search)", s)
        self.assertIn(r"/[?&]role=([a-z-]+)/.exec(location.search)", s)  # the two work together: each reads its own name

    def test_each_path_opens_its_own_questions(self):
        s = page()
        student = s[s.index('<div data-when="path=student">'):s.index('<div data-when="path=between-jobs">')]
        between = s[s.index('<div data-when="path=between-jobs">'):s.index('<p>We do not ask for your address')]
        self.assertEqual(re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="(\w+)"', student), ['student_school', 'student_weeks', 'student_hours', 'student_written', 'student_written'])
        self.assertEqual(re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="(\w+)"', between), ['between_length', 'between_hours'])
        for part in (student, between):
            self.assertEqual(part.count('required'), len(re.findall(r'<input', part)))
        self.assertIn('<legend>Do you need the period fixed in writing for a resume?</legend>', student)
        self.assertEqual(re.findall(r'name="student_written" value="(\w+)"', student), ['yes', 'no'])
        # the older question about time is for a person on neither path, and it alone says there is no minimum
        self.assertIn('<div class="ows-field" data-when="path=other"><label for="ap-time">About how much time can you give?</label>', s)
        self.assertNotIn('no minimum amount of time', s)
        self.assertEqual(s.count('There is no minimum.'), 1)
        self.assertIn("'Please write a number.'", s)

    def test_the_application_is_open(self):
        s = page()
        self.assertNotRegex(s, r'<button[^>]* id="ap-send"[^>]* disabled')
        self.assertNotIn('"endpoint": ""', s)
        self.assertFalse(hasattr(site_parts, 'APPLY_CLOSED'))

    def test_the_note_lists_the_answers_in_the_order_of_the_page(self):
        s = page()
        made = {'agree': 'agreements', 'website': None}
        made.update({'link%d_why' % i: 'link%d' % i for i in range(1, 6)})
        made.update({'ref%d_%s' % (i, part): 'ref%d' % i for i in (1, 2) for part in ('name', 'relation', 'email')})
        seen = []
        for n in re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="(\w+)"', s):
            k = made.get(n, n)
            if k and k not in seen:
                seen.append(k)
        self.assertEqual(seen + ['page_lang'], list(site_parts.APPLY_FIELDS))
        self.assertEqual(len(site_parts.APPLY_FIELDS), 51)

    def test_every_string_of_the_doors_has_all_five_languages(self):
        words = self.door_words()
        self.assertGreaterEqual(len(words), 40)
        for want in self.STUDENT_LINES + (self.DEPENDS, site_parts.JOIN_AGREED, '8 to 12 weeks, at 8 to 10 hours a week', 'Word link verifier (multi-language)', 'Project owner'):
            self.assertIn(want, words)
        self.assertEqual(len([w for w in words if isinstance(w, tuple)]), 2)
        for code in CODES:
            d = site_parts.strings(code)
            pats = [re.compile(p[0]) for p in d['patterns']]
            for w in words:
                if isinstance(w, tuple):
                    got = d['blocks'].get(w[1])
                    self.assertTrue(got and '<1>' in got, (code, w))
                else:
                    got = d['text'].get(w) or (any(p.match(w) for p in pats) and 'pattern')
                    self.assertTrue(got, (code, w))
                self.assertIsNone(DASH.search(got), (code, w))

    def test_the_japanese_of_the_doors(self):
        ja = site_parts.strings('ja')
        self.assertEqual(ja['text']['Our goal is to bring people closer to Jesus.'], '私たちの目標は、人々をイエス様にもっと近づけることです。')
        self.assertEqual(ja['text']['Volunteer internship'], 'ボランティア・インターン')
        self.assertTrue(ja['text']['Which describes you?'].endswith('ですか。'))
        for v in list(ja['text'].values()) + list(ja['blocks'].values()):
            self.assertNotIn(chr(0x5065) + '太郎', v)  # the owner's name is never written with this first character


class NoDashes(unittest.TestCase):
    def test_the_new_files_hold_no_em_or_en_dash(self):
        for parts in (('frontends', 'home', 'join-apply.html'), ('frontends', 'apply.json'), ('frontends', 'apply-samples.json'), ('scripts', 'apply_samples.py'),
                      ('tests', 'test_join_apply.py'), ('frontends', 'home', 'join.html')):
            self.assertIsNone(DASH.search(read(*parts)), parts)
        self.assertIsNone(DASH.search(page()))


if __name__ == '__main__':
    unittest.main()

"""The full volunteer application page, /join/apply/ (frontends/home/join-apply.html).

The group's owner, 2026-12-16: "Don't allow quick apply. Make it a long form so if we do get applications, it's legit.
Put all the stuff in there, the verification of language and all that too." And on faith: "I would rather have it
comprehensive. Do the same thing as we put on the form." So the page is long, carries the whole statement of faith of
the Join page (one copy, read from join.html at build time), and sends nothing until its store is connected
(frontends/apply.json). These tests read the sources and the page as the build fills it; they need no built site."""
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


def filled():
    return {'endpoint': 'https://docs.google.com/forms/d/e/TEST-not-a-real-form/formResponse',
            'fields': {k: 'entry.%d' % (1000 + i) for i, k in enumerate(site_parts.APPLY_FIELDS)}}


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

    def test_each_role_on_the_join_page_has_an_apply_button_and_the_short_form_stays(self):
        join = read('frontends', 'home', 'join.html')
        got = re.findall(r'<a class="ows-btn" href="\./apply/\?role=([a-z-]+)">([^<]+)</a>', join)
        self.assertEqual(sorted(set(r for r, _ in got)), sorted(ROLES))
        self.assertEqual(len(got), 7)
        self.assertEqual(len(set(w for _, w in got)), 7)  # each button says where it goes
        self.assertNotIn('ows-btn-main" href="./apply/', join)  # the one main button of the page is still its own form's
        self.assertEqual(join.count('__FORM__'), 1)
        self.assertIn('<a class="ows-btn ows-btn-main" href="#form">Go to the form</a>', join)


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
        for s in (read('frontends', 'home', 'join-apply.html'), page(), page(filled()), page(kougo=False)):
            self.assertIsNone(re.search(r'acts ?2|gracepoint', s, re.I))


class Store(unittest.TestCase):
    def test_the_committed_config_is_empty_and_names_every_question(self):
        cfg = site_parts.apply_config()
        self.assertEqual(cfg['endpoint'], '')
        self.assertEqual(list(cfg['fields']), list(site_parts.APPLY_FIELDS))
        self.assertEqual(set(cfg['fields'].values()), {''})
        self.assertFalse(site_parts.apply_open(cfg))

    def test_while_the_config_is_empty_the_button_is_disabled_and_the_page_says_so(self):
        s = page()
        self.assertIn('<p class="soon" id="ap-closed">Applications are not open yet. Nothing is sent from this page.</p>', s)
        self.assertIn('<button type="submit" class="ows-btn ows-btn-main" id="ap-send" disabled aria-describedby="ap-closed">Send my application</button>', s)
        self.assertLess(s.index('id="ap-closed"'), s.index('id="ap-send"'))
        self.assertLess(s.index('id="ap-send"') - s.index('id="ap-closed"'), 200)  # next to the button
        self.assertIn('var CFG = {"endpoint": "", "fields": {}};', s)
        self.assertIn("if (!CFG.endpoint) return;", s)
        self.assertNotIn('docs.google.com', s)
        self.assertNotIn('formResponse', s)
        self.assertNotIn(' action=', s)  # the form itself goes nowhere

    def test_a_filled_config_opens_it_and_posts_as_the_feedback_button_does(self):
        cfg = filled()
        s = page(cfg)
        self.assertNotIn('id="ap-closed"', s)
        self.assertNotIn('not open yet', s)
        self.assertIn('<button type="submit" class="ows-btn ows-btn-main" id="ap-send">Send my application</button>', s)
        self.assertIn(json.dumps(cfg['endpoint']), s)
        post = "fetch(CFG.endpoint, { method: 'POST', mode: 'no-cors', body: body, credentials: 'omit', referrerPolicy: 'no-referrer' })"
        self.assertIn(post, s)
        self.assertIn(post, site_parts.FEEDBACK)

    def test_a_config_filled_in_halfway_stops_the_build(self):
        for change in ({'endpoint': ''}, {'endpoint': 'https://example.org/formResponse'}, {'endpoint': 'https://docs.google.com/forms/d/e/x/viewform'}):
            with self.assertRaises(AssertionError):
                site_parts.apply_open(dict(filled(), **change))
        cfg = filled()
        cfg['fields']['church'] = ''
        with self.assertRaises(AssertionError):
            site_parts.apply_open(cfg)
        cfg = filled()
        cfg['fields']['church'] = cfg['fields']['name']
        with self.assertRaises(AssertionError):
            site_parts.apply_open(cfg)
        cfg = filled()
        del cfg['fields']['ref2']
        with self.assertRaises(AssertionError):
            site_parts.apply_open(cfg)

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
        self.assertEqual(len(whens), 8)
        for when in whens:
            name, value = re.match(r'^(\w+)~?=(\w+)$', when).groups()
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
        return w.found + said + join + ['Apply to volunteer', site_parts.APPLY_CLOSED]

    def test_every_string_has_all_five_languages(self):
        shown = self.shown()
        self.assertGreater(len(set(shown)), 120)
        for code in CODES:
            d = site_parts.strings(code)
            pats = [re.compile(p[0]) for p in d['patterns']]
            for k in shown:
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
        self.assertEqual(ja['Applications are not open yet. Nothing is sent from this page.'], '応募の受付は、まだ始まっていません。このページからは何も送信されません。')


class NoDashes(unittest.TestCase):
    def test_the_new_files_hold_no_em_or_en_dash(self):
        for parts in (('frontends', 'home', 'join-apply.html'), ('frontends', 'apply.json'), ('frontends', 'apply-samples.json'), ('scripts', 'apply_samples.py'),
                      ('tests', 'test_join_apply.py')):
            self.assertIsNone(DASH.search(read(*parts)), parts)
        self.assertIsNone(DASH.search(page()))


if __name__ == '__main__':
    unittest.main()

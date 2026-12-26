/* The ways to practice in WebKit, the engine of Safari and of every browser on an iPhone, at 375 by 667 with touch.
   Python's Playwright on this project runs Chromium (tests/test_learn_play.py); this pilot needs a Playwright for Node whose
   WebKit is installed:

     node scripts/learn_play_webkit.mjs http://127.0.0.1:8795 OUT_DIR /path/to/node_modules/playwright-core

   It taps, as a finger does, through every way for a course from left to right, one from right to left and one of a pair, takes
   pictures, and ends with PROBLEMS: n. It is not a phone: no real voice, microphone or touch screen is behind it. */
import { createRequire } from 'module';
import fs from 'fs';
const [base, out, lib] = process.argv.slice(2);
const { webkit } = createRequire(import.meta.url)(lib);
fs.mkdirSync(out, { recursive: true });
const problems = [], note = (t, m) => { problems.push(t + ': ' + m); console.log('PROBLEM', t, m); };
const b = await webkit.launch();
console.log('WebKit', b.version());
for (const [f, t, lang, id, script, unit] of [['en', 'ja', 'en', 'read-Jhn.1.1', 'kanji', 3], ['en', 'ur', 'en', 'ur-r6', 'urdu', 0], ['es', 'zh', 'es', 'read-mx-es-zh-Psa.23.1', '', 4]]) {
  const tag = f + '-' + t, c = await b.newContext({ viewport: { width: 375, height: 667 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }), p = await c.newPage();
  p.setDefaultTimeout(15000);
  await p.route(u => !u.href.startsWith(base), r => r.abort());
  p.on('pageerror', e => /Transition/.test(String(e)) || note(tag, 'page error ' + e));
  const u = `${base}/learn/?lang=${lang}&from=${f}&to=${t}`;
  await p.goto(u + '#reading'); await p.waitForSelector('.ows-steps');
  await p.evaluate(s => { const q = JSON.parse(localStorage.getItem('ows-learn')); document.querySelectorAll('a.ows-step').forEach(a => { q.done[decodeURIComponent(a.getAttribute('href').slice(8))] = true; }); delete q.setup.auto; if (s) q.setup.script = s; localStorage.setItem('ows-learn', JSON.stringify(q)); }, script);
  await p.reload(); await p.waitForSelector('.ows-steps');
  const go = async h => { await p.evaluate(x => { location.hash = x; }, h); await p.waitForTimeout(700); };
  const look = async n => {
    const w = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]); if (w[0] > w[1] + 1) note(tag, `sideways scroll at ${n}: ${w}`);
    await p.waitForTimeout(250); await p.screenshot({ path: `${out}/${tag}-${n}.png` });
  };
  await go('pairs/' + id);
  const ks = await p.$$eval('.lr-pairs [data-side=w]', e => e.map(x => x.dataset.k)), cell = (s, k) => p.tap(`.lr-pairs [data-side="${s}"][data-k="${k}"]`);
  await cell('w', ks[0]); await cell('m', ks[0]); await cell('w', ks[1]); await cell('m', ks[2]); await look('pairs');
  for (const k of ks.slice(1)) { await cell('w', k); await cell('m', k); }
  if (!await p.$('#lp-done')) note(tag, 'the pairs did not end');
  await go('memory/' + id); await p.tap('#lp-go'); await look('memory');
  await p.tap('.lr-hid'); if (await p.$eval('.lr-hid-in', e => getComputedStyle(e).visibility) !== 'visible') note(tag, 'a hidden part did not show');
  for (let i = 0; i < 3; i++) { await p.tap('#lp-go'); await p.waitForTimeout(60); }
  if (!await p.$('#lp-again')) note(tag, 'from memory did not end');
  await go('friend/' + id); await p.tap('#lp-go'); await p.waitForTimeout(80); await p.tap('#lp-go'); await look('friend');
  for (let i = 0; i < 80 && !await p.$('#lp-again'); i++) { await p.tap('#lp-go'); await p.waitForTimeout(40); }
  if (!await p.$('#lp-again')) note(tag, 'with a friend did not end');
  await go('say/' + id); await p.tap('#lp-go'); await look('say');
  for (let i = 0; i < 80 && !await p.$('#lp-again'); i++) { await p.tap('#lp-go'); await p.waitForTimeout(40); }
  if (!await p.$('#lp-again')) note(tag, 'say did not end');
  if (unit) {
    await go('story/' + unit); await look('story'); await p.tap('#lp-go'); await p.waitForTimeout(80);
    const n = await p.locator('#lr-pool .ows-tile').count();
    for (let i = 0; i < n; i++) await p.locator('#lr-pool .ows-tile').first().tap();
    await p.tap('#lp-go'); await look('story-order');
    if (await p.locator('.is-kept').count()) { await p.tap('#lp-show'); await p.waitForTimeout(80); }
    if (!await p.$('#lp-again')) note(tag, 'the story did not end');
  }
  if (id === 'ur-r6') {  /* the parts put in order inside a lesson, right to left */
    await go('lesson/' + id); await p.waitForSelector('#lr-pool');
    const n = await p.locator('#lr-pool .ows-tile').count();
    for (let i = 0; i < n; i++) await p.locator('#lr-pool .ows-tile').first().tap();
    await p.tap('#lr-go'); await look('order');
    if (await p.$('#lp-show')) { await p.tap('#lp-show'); if (!await p.$('.ows-result')) note(tag, 'the answer did not show'); }
  }
  await go('home'); await look('home'); await c.close();
}
await b.close();
console.log('PROBLEMS: ' + problems.length);
process.exit(problems.length ? 1 : 0);

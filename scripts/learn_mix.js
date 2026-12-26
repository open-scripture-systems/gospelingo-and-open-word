/* The lessons of a pair as the app makes them, without a browser: node scripts/learn_mix.js BASE.json from to
   It runs mixCourse out of frontends/learn/index.html itself, so the tests read what a learner sees. */
'use strict';
var fs = require('fs'), path = require('path');
var html = fs.readFileSync(path.join(__dirname, '..', 'frontends', 'learn', 'index.html'), 'utf8');
function cut(a, b) { var i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw new Error('not found: ' + a); return html.slice(i, j); }
var BASE = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
var code = cut('  function pairLang(code)', '  function laneOf(') + cut('  function wordIn(', '  function courseOf(');
var make = new Function('PAIRS', 'COURSES', code + '\nreturn mixCourse;')(BASE.pairs, BASE.courses || {});
var f = process.argv[3], t = process.argv[4], own = (BASE.courses || {})[t];
var base = f === 'en' && (BASE.pairs.extend || []).indexOf(t) >= 0 ? own : undefined, m = make(f, t, base);
process.stdout.write(JSON.stringify({ own: base ? base.words : [], verses: m.verses }));  /* own: the words of the hand-cut lessons that come first */

"""MTS pipeline: separate roles that draft a passage and check each other, with written hand-offs.

mts/roles/roles.json says for each role what it sees, what it must not see, what it writes and when it stops. This script
builds the prompt of one role from exactly the inputs on that list, checks the answer against the role's shape, and logs
the run. It calls no model itself: a model (or a person) gets the prompt file and returns JSON. So the same run can be done
with any tool, and the hand-offs are files anyone can read.

  python3 -I mts/pipeline.py new RUN Jhn.3.16-21 ja-nagoya [--open-text jpnm] [--base Byz] [--brief-from pilot/runs/OTHER]
  python3 -I mts/pipeline.py prepare RUN source-reader               # writes RUN/prompts/01-source-reader.txt
  python3 -I mts/pipeline.py record RUN source-reader ANSWER.json --model MODEL
  python3 -I mts/pipeline.py check RUN                               # the script role (and again after the editor)
  python3 -I mts/pipeline.py decide RUN DECISION.json                # a wording a person chose after the roles were done
  python3 -I mts/pipeline.py verify RUN                              # prompts and outputs still match the log
  python3 -I mts/pipeline.py status RUN

What can be repeated: the inputs and prompts byte for byte (`verify` rebuilds and compares them), the script role exactly.
What cannot: a model's answer. Each answer is kept with the sha256 of its prompt, the model's name and the time.

People outrank every role. Wording that people agreed on both ways, how it sounds and what it means (mts/review.py, decisions.jsonl), goes into
the prompts as fixed, and the script role reports an error when a draft departs from it.

Field names for an edit follow the Codex editor (genesis-ai-dev/codex-editor, MIT): type, author, timestamp. Names only, no
code. Standard library only.
"""
import argparse, datetime, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), 'packages', 'numbers-names', 'src'))
import numbers_names  # noqa: E402
import passage_context  # noqa: E402
import render  # noqa: E402
import review  # noqa: E402

ROLES = os.path.join(HERE, 'roles')
LABEL = 'DRAFT, NOT SCRIPTURE. A machine draft that no person has checked.'
DASHES = (chr(0x2014), chr(0x2013))  # em dash, en dash


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def sha(text):
    """A digest in the usual written form, sha256:<64 hex>, so that nobody (and no secret scanner) takes it for a key."""
    return 'sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest()


def roles():
    return load(os.path.join(ROLES, 'roles.json'))['roles']


def role(rid):
    for r in roles():
        if r['id'] == rid:
            return r
    raise ValueError('no role %r; roles are %s' % (rid, ', '.join(r['id'] for r in roles())))


# ---------------------------------------------------------------- output shape

TYPES = {'object': dict, 'array': list, 'string': str}


def variant(name):
    """A variant of a role: another prompt in that role's place, with its own inputs, for a test such as the single-prompt control.
    Its answer has the role's own output shape, so every later role reads it as it would read the role's answer."""
    spec = load(os.path.join(ROLES, 'roles.json')).get('variants', {}).get(name)
    if not spec:
        raise LookupError('no variant %r in roles.json' % name)
    return spec


def run_variant(run, rid):
    """The variant a run uses in the place of role rid, or None."""
    name = (load(os.path.join(run, 'run.json')).get('variants') or {}).get(rid)
    return (name, variant(name)) if name else (None, None)


def shape_problems(value, schema, path='answer'):
    """Problems with a value against the small subset of JSON Schema that roles.json uses."""
    want = TYPES[schema['type']]
    if not isinstance(value, want):
        return ['%s: should be %s, is %s' % (path, schema['type'], type(value).__name__)]
    out = []
    if schema['type'] == 'object':
        for k in schema.get('required', []):
            if k not in value:
                out.append('%s: missing "%s"' % (path, k))
        for k, s in schema.get('properties', {}).items():
            if k in value:
                out += shape_problems(value[k], s, '%s.%s' % (path, k))
    elif schema['type'] == 'array' and 'items' in schema:
        for i, v in enumerate(value):
            out += shape_problems(v, schema['items'], '%s[%d]' % (path, i))
    elif 'enum' in schema and value not in schema['enum']:
        out.append('%s: %r is not one of %s' % (path, value, ', '.join(schema['enum'])))
    return out


def example(schema):
    """The shape written out for the prompt, e.g. {"id": "...", "status": "kept|changed"}."""
    if schema['type'] == 'object':
        return {k: example(s) for k, s in schema.get('properties', {}).items()}
    if schema['type'] == 'array':
        return [example(schema['items'])]
    return '|'.join(schema['enum']) if 'enum' in schema else '...'


# ---------------------------------------------------------------- run folder

def output_path(run, rid):
    r = role(rid)
    return os.path.join(run, 'outputs', '%02d-%s.json' % (r['order'], rid))


def prompt_path(run, rid):
    r = role(rid)
    return os.path.join(run, 'prompts', '%02d-%s.txt' % (r['order'], rid))


def output(run, rid):
    path = output_path(run, rid)
    if not os.path.exists(path):
        raise LookupError('%s has not run yet (no %s)' % (rid, os.path.relpath(path, run)))
    return load(path)


def new_run(run, passage, profile, open_text=None, decisions=None, base='Byz', brief_from=None, product='translation', variants=None):
    tail = '' if base == 'NA28' else '.' + base
    man = {'label': LABEL, 'passage': passage, 'profile': profile, 'product': product, 'open_standard_text': open_text,
           'base': base, 'stage_b': 'pilot/stage_b/%s%s.json' % (passage, tail), 'context': 'pilot/context/%s%s.json' % (passage, tail),
           'profile_file': 'profiles/%s.json' % profile, 'preface': 'TRANSLATORS-PREFACE.md',
           'decisions': decisions or 'pilot/review/decisions.jsonl'}
    if product not in load(os.path.join(ROLES, 'roles.json'))['products']:
        raise ValueError('no product %r' % product)
    if product == 'commentary' and not open_text:
        raise ValueError('a commentary stands beside an existing open Bible: name it with --open-text')
    for k in ('stage_b', 'context', 'profile_file', 'preface'):
        if not os.path.exists(os.path.join(HERE, man[k])):
            raise LookupError('missing input mts/%s' % man[k])
    if os.path.exists(os.path.join(run, 'run.json')):
        raise ValueError('%s already exists; a new attempt is a new run' % run)
    if brief_from:
        man['source_brief_from'] = brief_from
    for rid, name in (variants or {}).items():
        spec = variant(name)
        if spec['role'] != rid:
            raise ValueError('variant %s stands in for %s, not %s' % (name, spec['role'], rid))
    if variants:
        man['variants'] = dict(variants)
    dump(man, os.path.join(run, 'run.json'))
    if brief_from:
        reuse_brief(run, man)
    return man


def reuse_brief(run, man):
    """The source reader reads Greek only, so its brief serves every target language. Copy it from another run of the same passage and
    base text, with its prompt and log line; the line says where it came from."""
    src = os.path.join(HERE, man['source_brief_from'])
    other = load(os.path.join(src, 'run.json'))
    if (other['passage'], other['base']) != (man['passage'], man['base']):
        raise ValueError('the brief is for %s %s' % (other['passage'], other['base']))
    entry = next(e for e in read_log(src) if e['role'] == 'source-reader' and e['accepted'])
    dump(output(src, 'source-reader'), output_path(run, 'source-reader'))
    os.makedirs(os.path.join(run, 'prompts'), exist_ok=True)
    with open(prompt_path(src, 'source-reader'), encoding='utf-8') as f, open(prompt_path(run, 'source-reader'), 'w', encoding='utf-8') as g:
        g.write(f.read())
    log(run, dict(entry, note='reused from %s' % man['source_brief_from']))


def human_decisions(man, decisions=None):
    """What people decided about this profile's verses, {ref: {...}}:

      fixed     the wording, only when at least one person said yes to how it sounds and one said yes to what it means, for the same words, and
                nobody's latest answer says otherwise. One yes of one kind fixes nothing.
      rejected  every wording somebody rejected
      said      every person's latest answer of each kind, so that a disagreement between people stays visible

    Decisions on earlier drafts count here: the wording a person agreed to is the wording, whichever draft it came from."""
    recs = review.read_decisions(os.path.join(HERE, man['decisions'])) if decisions is None else decisions
    latest, rejected = {}, {}
    books = {v: k for k, v in review.BOOK_ID.items()}
    for d in recs:
        if d['contextId']['groupId'] != man['profile']:
            continue
        r = d['contextId']['reference']
        ref = '%s.%d.%d' % (books.get(r['bookId'], r['bookId']), r['chapter'], r['verse'])
        who = (d['userName'], d['judged'])
        latest[(ref,) + who] = d  # the file is append-only, so the last line is the latest
        # A no stands against the wording it was about, until the same person says yes to that very wording.
        if d['decision'] != 'accept' and d['verseBefore'] != d['verseAfter']:  # whoever changes a wording says no to the old one
            rejected.setdefault(ref, {}).setdefault(d['verseBefore'], set()).add(who)
        if d['decision'] != 'reject':
            rejected.get(ref, {}).get(d['verseAfter'], set()).discard(who)
    out = {}
    for (ref, _, judged), d in latest.items():
        o = out.setdefault(ref, {'fixed': None, 'rejected': sorted(w for w, by in rejected.get(ref, {}).items() if by), 'said': []})
        o['said'].append({'judged': judged, 'decision': d['decision'], 'wording': d['verseAfter'], 'reason': d['reason']})
    for o in out.values():
        yes = [x for x in o['said'] if x['decision'] != 'reject']
        wordings = {x['wording'] for x in yes}
        refused = wordings & set(o['rejected'])
        if len(wordings) == 1 and not refused and {'sound', 'meaning'} <= {x['judged'] for x in yes}:
            o['fixed'] = next(iter(wordings))
        o['people_disagree'] = len(wordings) > 1 or bool(refused)
    return out


# ---------------------------------------------------------------- inputs a role may see

PREFACE_FOR_ROLES = ('## The rules', '## What a dialect edition may and may not change', '## Open questions')


def preface_text(man):
    with open(os.path.join(HERE, man['preface']), encoding='utf-8') as f:
        parts = re.split(r'(?m)^(?=## )', f.read())
    return '\n'.join(p.strip() for p in parts if p.startswith(PREFACE_FOR_ROLES))


def dialect(man):
    """The dialect folder of the profile's edition (mts/dialects/<id>/), or None for a standard-language profile."""
    d = load(os.path.join(HERE, man['profile_file'])).get('dialect')
    return load(os.path.join(HERE, 'dialects', '%s.json' % d)) if d else None


def person_edits(run):
    """What a person decided about this draft after the roles were done (RUN/person.json), or None. See decide()."""
    path = os.path.join(run, 'person.json')
    return load(path) if os.path.exists(path) else None


def current_verses(run, person=True):
    """The draft as it stands: the drafter's, then the editor's corrections, then what a person decided (left out with person=False)."""
    verses = {v['ref']: v for v in output(run, 'drafter')['verses']}
    order = list(verses)
    if os.path.exists(output_path(run, 'editor')):
        for v in output(run, 'editor')['revised_verses']:
            verses[v['ref']] = v
    if person and person_edits(run):
        for v in person_edits(run)['revised_verses']:
            verses[v['ref']] = v
    return [verses[r] for r in order]


def finding_list(run):
    """Every finding of every checking role with one id each, so that the editor can answer each exactly once."""
    out = []
    def add(rid, item, **kw):
        if re.fullmatch(r'\D{0,5}\d{1,2}\D?', item.get('ref', '')):  # a blind role only knows line numbers
            item = dict(item, ref=line_ref(run, item['ref']))
        out.append(dict({'finding': '%s-%d' % (rid, 1 + sum(1 for o in out if o['role'] == rid)), 'role': rid}, **dict(item, **kw)))
    for f in output(run, 'shape-and-terms')['findings']:
        add('shape-and-terms', f)
    for v in output(run, 'back-translator')['verses']:
        for w in v['unclear_words']:
            add('back-translator', {'ref': line_ref(run, v['n']), 'draft_words': w['word'], 'problem': w['why']}, category='unclear-word')
    acc = output(run, 'accuracy-checker')
    for u in acc['units']:
        if u['status'] != 'kept':
            add('accuracy-checker', {'unit': u['id'], 'problem': u['why']}, category='unit-' + u['status'])
    for a in acc['added_meaning']:
        add('accuracy-checker', {'ref': a['ref'], 'draft_words': a['words'], 'problem': a['why']}, category='added-meaning')
    for rid in ('accuracy-checker', 'doctrine-reader', 'adversarial-reader'):
        for f in output(run, rid)['findings']:
            add(rid, {k: v for k, v in f.items() if k != 'id'})
    doc = output(run, 'doctrine-reader')
    for a in doc['answers']:
        if a['answer'] != 'kept':
            add('doctrine-reader', {'ref': a['ref'], 'problem': a['why'], 'rule': a['checkpoint']}, category='checkpoint-' + a['answer'])
    for n in doc['not_covered_by_checkpoints']:
        add('doctrine-reader', {'ref': n['ref'], 'problem': n['what']}, category='no-checkpoint')
    if os.path.exists(output_path(run, 'dialect-checker')):
        d = output(run, 'dialect-checker')
        for m in d['mixing']:
            add('dialect-checker', {'ref': m['ref'], 'draft_words': m['form'], 'problem': 'looks like ' + m['looks_like'], 'evidence': m['source']}, category='mixing')
        for c in d['caricature_risk']:
            add('dialect-checker', {'ref': c['ref'], 'draft_words': c['what'], 'problem': c['why']}, category='caricature-risk')
        for f in d['forms']:
            if f['status'] not in ('described-for-this-place', 'shared-with-neighbors'):
                add('dialect-checker', {'ref': f['ref'], 'draft_words': f['form'], 'problem': f['question_for_a_speaker'], 'evidence': f['source']}, category=f['status'])
        for s in d['left_standard']:
            add('dialect-checker', {'ref': s['ref'], 'draft_words': s['words'], 'problem': s['question_for_a_speaker']}, category='left-standard')
    return out


def line_ref(run, n):
    verses = output(run, 'drafter')['verses']
    digits = re.sub(r'\D', '', n)
    return verses[int(digits) - 1]['ref'] if digits and 0 < int(digits) <= len(verses) else n


def open_standard_text(man, texts_dir=None):
    """The open Bible a commentary stands beside, or a draft is laid beside: {'id', 'name', 'licence', 'verses': {ref: text}}. Refused
    unless its target file says that its text may be published."""
    root = os.path.dirname(HERE)
    meta = load(os.path.join(root, 'bench', 'text', 'targets', man['open_standard_text'] + '.json'))
    if not meta['can_publish_text']:
        raise ValueError('%s may not be published' % meta['id'])
    refs = [v['ref'] for v in load(os.path.join(HERE, man['stage_b']))['verses']]
    with open(os.path.join(texts_dir or os.path.join(root, 'data', 'bench-texts'), meta['id'] + '.jsonl'), encoding='utf-8') as f:
        got = {x['ref']: x['text'] for x in map(json.loads, f) if x['ref'] in refs}
    return {'id': meta['id'], 'name': meta['name'], 'licence': meta['licence'], 'source_url': meta['source_url'], 'verses': {k: got[k] for k in refs}}


def sourced_notes(sb, ctx):
    """Everything a commentary may rest on, with its id: verse notes, key terms, the scene, the introductions, the listener's questions."""
    out = [{'source_id': n['source_id'], 'ref': v['ref'], 'about': n['about'], 'note': n['note']}
           for v in sb['verses'] for n in v['stage_b']['context_notes'] if not n['source'].startswith(('OSS', 'MACULA', 'unfoldingWord Translation Words'))]
    out += [{'source_id': t['source_id'], 'ref': ' '.join(t['refs']), 'about': t['term'], 'note': t['definition'][:400]} for t in ctx['key_terms'] + ctx['scene']['terms']]
    out += [{'source_id': n['source_id'] + ' ' + n['topic'], 'ref': n['scope'], 'about': n['topic'], 'note': n['note']} for n in ctx['setting']]
    out += [{'source_id': q['source_id'], 'ref': q['ref'], 'about': q['question'], 'note': q['answer']} for q in ctx['scene']['questions'] + ctx['comprehension_questions']]
    seen, uniq = set(), []
    for n in out:
        if n['source_id'] not in seen:
            seen.add(n['source_id'])
            uniq.append(n)
    return uniq


def local_facts(man):
    """The local guide for this region and passage (mts/guides), the only place a commentary may take local information from."""
    path = os.path.join(HERE, 'guides', '%s.%s.json' % (man['profile'], man['passage']))
    return [{k: n[k] for k in ('id', 'ref', 'heading', 'text', 'sources')} for n in load(path)['notes']] if os.path.exists(path) else []


def commentary_problems(run, man, sb, data):
    """What a script can see: the words quoted stand in the Bible text, every source exists, local information comes only from the guide."""
    std = open_standard_text(man)['verses']
    known = {n['source_id'] for n in sourced_notes(sb, load(os.path.join(HERE, man['context'])))}
    local = {f['id'] for f in local_facts(man)}
    out, ids = [], []
    if [v['ref'] for v in data['verses']] != list(std):
        out.append('verses are not those of the passage')
    for v in data['verses']:
        if not 1 <= len(v['notes']) <= 4:
            out.append('%s: one to four notes, not %d' % (v['ref'], len(v['notes'])))
        for n in v['notes']:
            ids.append(n['id'])
            if n['about'] not in std.get(v['ref'], ''):
                out.append('%s: "%s" is not in the Bible text' % (n['id'], n['about']))
            if len(n['says']) > 120:
                out.append('%s: longer than 120 characters (%d)' % (n['id'], len(n['says'])))
            if not n['sources']:
                out.append('%s: no source' % n['id'])
            for s in n['sources']:
                if s not in known and s not in local and not re.fullmatch(r'[1-3]?[A-Z][a-z]{1,2}\.\d+\.\d+(-\d+)?', s):
                    out.append('%s: no source %r' % (n['id'], s))
            if (n['kind'] == 'local') != bool(set(n['sources']) & local):
                out.append('%s: a local note rests on the local facts, and only a local note does' % n['id'])
    if len(ids) != len(set(ids)):
        out.append('a note id is used twice')
    return out


def inputs(run, man):
    """name -> function that gives the text of that input. Names are the ones used in roles.json."""
    sb = load(os.path.join(HERE, man['stage_b']))
    ctx = load(os.path.join(HERE, man['context']))
    prof = load(os.path.join(HERE, man['profile_file']))
    js = lambda x: json.dumps(x, ensure_ascii=False)
    lines = lambda vs, key: '\n'.join('%s %s' % (key(i, v), v['text']) for i, v in enumerate(vs))
    drafted = lambda: output(run, 'drafter')['verses']
    return {
        'stage_b': lambda: js(render.slim_stage_b(sb)),
        'context': lambda: js(passage_context.slim(ctx)),
        'stage_b_open': lambda: js(render.slim_stage_b(sb, notes=False)),
        'context_open': lambda: js(passage_context.slim_open(ctx)),
        'profile': lambda: js(prof),
        'preface': lambda: preface_text(man),
        'keyterms': lambda: js(render.key_terms(prof, sb)),
        'checkpoints': lambda: js([{'ref': v['ref'], 'checkpoints': [{'id': c['id'], 'question': c['question']} for c in v['stage_b']['checkpoints']]}
                                   for v in sb['verses']]),
        'source_brief': lambda: js(output(run, 'source-reader')),
        'draft': lambda: js(output(run, 'drafter')),
        # The blind roles get numbered lines, not verse references.
        'draft_text_only': lambda: lines(drafted(), lambda i, v: '%d.' % (i + 1)),
        'back_translation': lambda: js([dict(v, ref=line_ref(run, v['n'])) for v in output(run, 'back-translator')['verses']]),
        'dialect_reference': lambda: js({k: v for k, v in dialect(man).items() if not k.startswith('negatives')}) if dialect(man) else 'none: this profile is standard language',
        'human_decisions': lambda: js(human_decisions(man)) if human_decisions(man) else 'none yet',
        'all_findings': lambda: js(finding_list(run)),
        'open_standard_text': lambda: js(open_standard_text(man)),
        'sourced_notes': lambda: js(sourced_notes(sb, ctx)),
        'local_facts': lambda: js(local_facts(man)) or 'none',
        'commentary': lambda: js(output(run, 'commentator')),
        'edits': lambda: js([{k: e[k] for k in ('ref', 'before', 'after')} for e in output(run, 'editor')['edits']]),
        'revised_text_only': lambda: lines(current_verses(run, person=False), lambda i, v: v['ref']),
        'person_edits': lambda: js([{k: e[k] for k in ('ref', 'before', 'after')} for e in person_edits(run)['edits']]),
        'decided_text_only': lambda: lines(current_verses(run), lambda i, v: v['ref']),
    }


def build_prompt(run, rid, version=None):
    """version: the role text of an earlier run, so that changed_since() rebuilds what was sent then."""
    man, r = load(os.path.join(run, 'run.json')), role(rid)
    if r['kind'] != 'model':
        raise ValueError('%s is done by a %s, not by a prompt' % (rid, r['kind']))
    if set(r['sees']) & set(r['must_not_see']):
        raise ValueError('%s lists an input as both seen and not seen' % rid)
    vname, spec = run_variant(run, rid)
    if spec:  # another prompt in this role's place; the output shape stays the role's
        r = dict(r, sees=spec['sees'], must_not_see=spec['must_not_see'], stop_rule=spec['stop_rule'], version=spec['version'])
        if set(r['sees']) & set(r['must_not_see']):
            raise ValueError('variant %s lists an input as both seen and not seen' % vname)
        name = '%s_v%d.md' % (vname, version or spec['version'])
    else:
        name = '%s_v%d.md' % (rid, version or r['version'])
    with open(os.path.join(ROLES, name), encoding='utf-8') as f:
        text = f.read().split('\n=== PROMPT ===\n', 1)[1].strip()
    have = inputs(run, man)
    parts = [text, 'You stop here: ' + r['stop_rule']]
    for name in r['sees']:
        parts.append('=== INPUT: %s ===\n%s' % (name, have[name]()))
    parts.append('=== OUTPUT SHAPE (return exactly this JSON shape; "a|b" means one of these words; a list may be empty) ===\n'
                 + json.dumps(example(r['output']), ensure_ascii=False, indent=1))
    return '\n\n'.join(parts) + '\n'


def prepare(run, rid):
    path = prompt_path(run, rid)
    text = build_prompt(run, rid)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return path


# ---------------------------------------------------------------- recording an answer

def log(run, entry):
    with open(os.path.join(run, 'log.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + '\n')


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def read_log(run):
    path = os.path.join(run, 'log.jsonl')
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def answer_problems(run, rid, data):
    """Shape, forbidden characters, and the stop rules a script can check."""
    man, r = load(os.path.join(run, 'run.json')), role(rid)
    out = shape_problems(data, r['output'])
    if out:
        return out
    if any(d in json.dumps(data, ensure_ascii=False) for d in DASHES):
        out.append('contains an em dash or an en dash')
    sb = load(os.path.join(HERE, man['stage_b']))
    refs = [v['ref'] for v in sb['verses']]
    if rid == 'drafter':
        out += render.validate(data, sb)
    elif rid == 'back-translator' and len(data['verses']) != len(refs):
        out.append('%d lines answered, %d given' % (len(data['verses']), len(refs)))
    elif rid == 'accuracy-checker':
        want, got = {u['id'] for u in output(run, 'source-reader')['units']}, {u['id'] for u in data['units']}
        if want != got:
            out.append('units without a status: %s; unknown units: %s' % (sorted(want - got), sorted(got - want)))
    elif rid == 'doctrine-reader':
        want = {(v['ref'], c['id']) for v in sb['verses'] for c in v['stage_b']['checkpoints']}
        got = {(a['ref'], a['checkpoint']) for a in data['answers']}
        if want - got:
            out.append('checkpoints not answered: %s' % sorted(want - got))
    elif rid == 'adversarial-reader' and len(data['findings']) > 12:
        out.append('more than 12 findings')
    elif rid == 'editor':
        want, got = [f['finding'] for f in finding_list(run)], [d['finding'] for d in data['decisions']]
        if sorted(want) != sorted(got):
            out.append('findings without exactly one decision: %s; unknown: %s'
                       % (sorted(set(want) - set(got)) + sorted({g for g in got if got.count(g) > 1}), sorted(set(got) - set(want))))
        # A fix changes the verse text (an edit, and the verse in revised_verses) or only its record: term_map, links, dialect_forms,
        # notes, uncertain (the verse in revised_verses with its text unchanged, and no edit). Editor prompt version 2 says so.
        edited, revised = {e['ref'] for e in data['edits']}, {v.get('ref'): v for v in data['revised_verses']}
        drafted = {v['ref']: v for v in output(run, 'drafter')['verses']}
        if edited - set(revised):
            out.append('"edits" change %s, which "revised_verses" does not hold' % sorted(edited - set(revised)))
        for ref, v in revised.items():
            out += shape_problems(v, role('drafter')['output']['properties']['verses']['items'], 'revised %s' % ref)
            if ref not in edited and ref in drafted and v.get('text') != drafted[ref]['text']:
                out.append('%s: the verse text changed but "edits" does not say how' % ref)
        for e in data['edits']:
            if e['ref'] in revised and e['ref'] in drafted and revised[e['ref']].get('text') == drafted[e['ref']]['text']:
                out.append('%s: the verse text is unchanged, so this is not an edit; a fix to the record only goes in "revised_verses" alone' % e['ref'])
            elif e['ref'] in drafted and e['before'] not in drafted[e['ref']]['text']:
                out.append('%s: "before" is not in the draft' % e['ref'])
        if any(len(d['sides']) < 2 for d in data['disagreements']):
            out.append('a disagreement needs two sides')
    elif rid == 'commentator':
        out += commentary_problems(run, man, sb, data)
    elif rid == 'commentary-checker':
        want = [n['id'] for v in output(run, 'commentator')['verses'] for n in v['notes']]
        if sorted(want) != sorted(n['id'] for n in data['notes']):
            out.append('every note needs exactly one status')
    elif rid in ('recheck', 'recheck-person'):
        edits = output(run, 'editor')['edits'] if rid == 'recheck' else person_edits(run)['edits']
        if {e['ref'] for e in edits} - {e['ref'] for e in data['edits']}:
            out.append('an edit was not rechecked')
    return out


def record(run, rid, answer_text, model, note='', when=None):
    """Store one answer. A refused answer goes to refused/ and the refusal, with its reasons, into the log."""
    prompt = open(prompt_path(run, rid), encoding='utf-8')
    with prompt:
        ptext = prompt.read()
    vname, spec = run_variant(run, rid)
    entry = {'role': rid, 'version': spec['version'] if spec else role(rid)['version'], 'type': 'llm-generation', 'author': model,
             'timestamp': when or now(),
             'prompt_sha256': sha(ptext), 'answer_sha256': sha(answer_text)}
    if vname:
        entry['variant'] = vname
    if note:
        entry['note'] = note
    if os.path.exists(output_path(run, rid)):
        raise ValueError('%s already has an answer in this run; a new attempt is a new run' % rid)
    try:
        data = render.parse_json_reply(answer_text)
        problems = answer_problems(run, rid, data)
    except ValueError as e:
        data, problems = None, ['not JSON: %s' % e]
    entry['accepted'], entry['problems'] = not problems, problems
    if problems:  # a refused answer is kept too, so that nothing a model wrote disappears
        n = 1 + sum(1 for e in read_log(run) if e['role'] == rid and not e['accepted'])
        path = os.path.join(run, 'refused', '%02d-%s-%d.txt' % (role(rid)['order'], rid, n))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(answer_text)
    if not problems:
        dump(data, output_path(run, rid))
        entry['output_sha256'] = sha(json.dumps(data, ensure_ascii=False, sort_keys=True))
    log(run, entry)
    return problems


# ---------------------------------------------------------------- the script role

def count_matches(pattern, text):
    return len(re.findall(pattern, text))


# ou, me and what is built from them (not even, nobody, never, not yet, no longer, nor)
NEGATORS = {'G3756', 'G3361', 'G3364', 'G3365', 'G3366', 'G3367', 'G3368', 'G3369', 'G3371', 'G3380', 'G3383', 'G3761', 'G3762', 'G3763', 'G3764', 'G3765', 'G3768', 'G3777', 'G3780'}
# Negative forms at the end of a word. A short list written for MTS; a speaker should check it. ん counts only after the vowel of a verb stem.
NEGATIVES = {'ja': r'(?:ない|なかっ|なく|ません|ずに|ぬ(?=[。、]))'}


def script_findings(run, verses, man):
    """Consistency, key terms, repetition, links, dialect markers, human decisions, negatives, numbers and names: what a script can see."""
    sb = load(os.path.join(HERE, man['stage_b']))
    prof = load(os.path.join(HERE, man['profile_file']))
    ctx = load(os.path.join(HERE, man['context']))
    out = []
    def add(ref, category, severity, words, problem, evidence, rule=''):
        out.append({'id': 'S%d' % (len(out) + 1), 'ref': ref, 'category': category, 'severity': severity,
                    'draft_words': words, 'problem': problem, 'evidence': evidence, 'rule': rule})
    for p in render.validate({'verses': verses}, sb):
        add(p.split(':')[0], 'shape', 'major', '', p, 'render.validate')
    by = {v['ref']: v for v in verses}
    edition = prof.get('keyterm_edition', prof['language_code'])
    path = os.path.join(HERE, 'keyterms', '%s.json' % prof['language_code'].split('-')[0])
    terms = load(path)['terms'] if os.path.exists(path) else []
    checked = kept = 0
    occ = {}
    for v in sb['verses']:
        for c in v['stage_b']['clauses']:
            for w in c['words']:
                occ.setdefault(w['strong'], {}).setdefault(v['ref'], []).append(w['greek'])
    for t in terms:
        ed = t['editions'].get(edition)
        if not ed:
            continue
        for s in t['strong']:
            for ref, forms in occ.get(s, {}).items():
                mapped = [m for m in by.get(ref, {}).get('term_map', []) if m['strong'] == s]
                said = [x for m in mapped for x in m['words_in_draft']]
                plain = review.plain(by.get(ref, {}).get('text', ''))
                checked += len(forms)
                good = [x for x in sorted(set(said)) if re.search(ed['match'], x) for _ in range(min(said.count(x), plain.count(x)))]
                kept += min(len(good), len(forms))
                wrong = [x for x in said if x not in plain or not re.search(ed['match'], x)]
                if wrong:
                    add(ref, 'key-term', 'major', '、'.join(wrong), '%s should be %s' % (t['lemma'], ed['rendering']),
                        'keyterms, pattern %s' % ed['match'], 'P3')
                if len(good) < len(forms):
                    add(ref, 'repetition', 'question', '、'.join(said),
                        '%s stands %d time(s) in the Greek, the draft says it %d time(s)' % (t['lemma'], len(forms), len(good)),
                        'TAGNT words %s' % ' '.join(forms), 'P4')
    # A content word the author repeats but that is no key term: the same words in the draft each time.
    listed = {s for t in terms for s in t['strong']}
    for e in ctx['repetition']['lemmas']:
        if e['strong'] in listed:
            continue
        said = sorted({x for r in e['refs'] for m in by.get(r, {}).get('term_map', []) if m['strong'] == e['strong'] for x in m['words_in_draft']})
        if len(said) != 1:
            add(sorted(e['refs'])[0], 'repetition', 'question', '、'.join(said), '%s stands %d times; the draft renders it: %s'
                % (e['lemma'], e['count'], '、'.join(said) or 'not said in term_map'), 'passage context, repetition', 'P4')
    links = missing_links = 0
    for c in ctx['connections']:
        links += 1
    for r in by:
        want = sum(1 for c in ctx['connections'] if c['ref'] == r)
        got = [l for l in by[r].get('links', []) if l['words_in_draft'] and l['words_in_draft'] in review.plain(by[r]['text'])]
        if len(got) < want:
            missing_links += want - len(got)
            add(r, 'links', 'question', '', '%d linking words in the Greek, %d named and found in the draft' % (want, len(got)),
                'passage context, connections', 'P2')
    d = dialect(man)
    mix = []
    if d:
        declared = {f['form'] for v in verses for f in v.get('dialect_forms', [])}
        for v in verses:
            text = review.plain(v['text'])
            for m in d['markers']:
                for hit in re.finditer(m['pattern'], text):
                    if m['kind'] == 'shared':
                        continue
                    mix.append(m['id'])
                    add(v['ref'], 'dialect-' + m['kind'], 'question', hit.group(0), m['says'], m['source'], 'D1' if m['kind'] == 'caricature' else 'D2')
            for f in v.get('dialect_forms', []):
                if f['form'] not in text:
                    add(v['ref'], 'dialect-form-not-in-text', 'minor', f['form'], 'declared, but the verse does not have it', 'dialect_forms', 'D4')
                if f['sure'] == 'sourced' and f['reference'] not in {x['id'] for x in d['features']}:
                    add(v['ref'], 'dialect-source', 'major', f['form'], 'called sourced, but %r is not a feature in the reference' % f['reference'], 'mts/dialects', 'D4')
    for ref, h in human_decisions(man).items():
        if ref in by and h['fixed'] and by[ref]['text'] != h['fixed']:
            add(ref, 'human-decision', 'critical', by[ref]['text'], 'people decided another wording: %s' % h['fixed'], 'decisions.jsonl', 'human')
        if ref in by and by[ref]['text'] in h['rejected']:
            add(ref, 'human-decision', 'critical', by[ref]['text'], 'a person rejected this wording', 'decisions.jsonl', 'human')
        if ref in by and h['people_disagree']:
            add(ref, 'people-disagree', 'question', by[ref]['text'], 'people gave different answers about this verse', 'decisions.jsonl', 'human')
    # Negation: as many negatives in the verse as in the Greek, no fewer and no more. そうじゃなくて ("but") is a link and does not count. The idea is Aquilla's (MIT); the forms come from the dialect file or the language list below.
    negatives = (d or {}).get('negatives') or NEGATIVES.get(prof['language_code'].split('-')[0])
    neg_greek = neg_draft = 0
    if negatives:
        for v in sb['verses']:
            greek = sum(w['strong'] in NEGATORS for c in v['stage_b']['clauses'] for w in c['words'])
            here = count_matches(negatives, review.plain(by.get(v['ref'], {}).get('text', '')))
            neg_greek, neg_draft = neg_greek + greek, neg_draft + here
            if here != greek:
                add(v['ref'], 'negation', 'question', '', '%d negatives in the Greek, %d found in the draft' % (greek, here), 'TAGNT: %s' % ', '.join(sorted(NEGATORS)), 'P13')
    # Numbers and names: each number and each name of the Greek verse stands in the draft verse, and the draft adds none. Aquilla's
    # checks N1, N2, P1 and P5 (MIT), ported in packages/numbers-names. Japanese only so far: the numerals and the name forms are Japanese.
    nn_counts = {'numbers_in_greek': 0, 'numbers_found_in_draft': 0, 'names_in_greek': 0, 'names_found_in_draft': 0}
    if prof['language_code'].split('-')[0] == 'ja':
        table = numbers_names.load_names('ja')
        words = [[w for c in v['stage_b']['clauses'] for w in c['words']] for v in sb['verses']]
        for i, v in enumerate(sb['verses']):
            near = {w['strong'] for k in (i - 1, i + 1) if 0 <= k < len(words) for w in words[k]}
            draft = by.get(v['ref'], {})
            others = [x for m in draft.get('term_map', []) if m['strong'] not in numbers_names.NUMBER_STRONGS for x in m['words_in_draft']]
            found, got = numbers_names.check_verse(words[i], draft.get('text', ''), table, near, others)
            for f in found:
                add(v['ref'], f['category'], 'question', f['draft_words'], f['problem'], f['evidence'], {'number': 'P6', 'name': 'P7'}[f['category']])
            nn_counts = {k: nn_counts[k] + got[k] for k in nn_counts}
    forms = [f for v in verses for f in v.get('dialect_forms', [])]
    chars = sum(len(re.sub(r'[。、，．「」\s]', '', review.plain(v['text']))) for v in verses)
    counts = {'key_term_places': checked, 'key_term_places_kept': kept, 'linking_words': links, 'linking_words_not_found': missing_links,
              'added_spans': sum(len(v['added']) for v in verses), 'characters': chars,
              'dialect_forms': len(forms), 'dialect_forms_sourced': sum(f['sure'] == 'sourced' for f in forms),
              'dialect_forms_unsure': sum(f['sure'] == 'unsure' for f in forms), 'dialect_marker_hits': len(mix),
              'negatives_in_greek': neg_greek, 'negatives_found_in_draft': neg_draft, **nn_counts}
    return {'findings': out, 'counts': counts}


def check(run):
    """The script role on the drafter's text, or, after the editor, on the edited text (written beside it)."""
    man = load(os.path.join(run, 'run.json'))
    after = os.path.exists(output_path(run, 'editor'))
    person = person_edits(run) is not None
    data = script_findings(run, current_verses(run), man)
    path = output_path(run, 'shape-and-terms')
    if after:
        path = path.replace('.json', '-after-person.json' if person else '-after-editor.json')
    dump(data, path)
    log(run, {'role': 'shape-and-terms', 'version': role('shape-and-terms')['version'], 'type': 'script', 'author': 'mts/pipeline.py',
              'timestamp': now(), 'after_editor': after, 'after_person': person,
              'accepted': True, 'problems': [], 'output_sha256': sha(json.dumps(data, ensure_ascii=False, sort_keys=True))})
    return data, path


def changed_since(run):
    """Roles whose prompt would be different today, because an input (preface, key terms, role text) has been improved since.
    The stored prompt stays the record of what was sent. An empty list means that the run can be rebuilt byte for byte."""
    out = []
    for e in read_log(run):
        if e['accepted'] and e['type'] not in ('script', 'user-edit'):
            with open(prompt_path(run, e['role']), encoding='utf-8') as f:
                if build_prompt(run, e['role'], e['version']) != f.read():
                    out.append(e['role'])
    return out


def latest_script_result(run):
    """The script's findings about the draft as it stands now."""
    base = output_path(run, 'shape-and-terms')
    for end in ('-after-person.json', '-after-editor.json', '.json'):
        if os.path.exists(base.replace('.json', end)):
            return load(base.replace('.json', end))
    raise LookupError('the script has not run')


def settled_disagreements(run):
    """The editor's questions a person has answered by choosing the wording: read from the editor's reasons for the findings the decision names."""
    person = person_edits(run)
    if not person:
        return set()
    why = {d['finding']: d['reason'] for d in output(run, 'editor')['decisions']}
    return {d for e in person['edits'] for f in e['because_of'] for d in re.findall(r'\bD\d+\b', why.get(f, ''))}


def decide(run, data):
    """Put a person's decision into a finished draft: data = {'said_by', 'date', 'how', 'decision', 'edits': [{ref, before, after, because_of}], 'revised_verses'}.
    It is for a wording a person chose, after the roles are done. It says nothing about the rest of the draft: the draft stays a machine draft, and the role
    recheck-person, a reader with the Greek, has to look at the change before the gate counts the point as settled. Returns problems; with none it is written once."""
    out = []
    if person_edits(run):
        raise ValueError('a person has already decided something in this run; a further decision is a new run')
    for k in ('said_by', 'date', 'how', 'decision'):
        if not data.get(k):
            out.append('missing "%s"' % k)
    if not review.is_person_name(data.get('said_by')):
        out.append('said_by must be a person, by role or by a code they chose')
    before = {v['ref']: v for v in current_verses(run)}
    known = {f['finding'] for f in finding_list(run)}
    for e in data['edits']:
        if e['before'] not in before.get(e['ref'], {}).get('text', ''):
            out.append('%s: "before" is not in the draft' % e['ref'])
        if set(e['because_of']) - known:
            out.append('%s: unknown findings %s' % (e['ref'], sorted(set(e['because_of']) - known)))
        new = next((v for v in data['revised_verses'] if v['ref'] == e['ref']), None)
        if not new or new['text'] != before.get(e['ref'], {}).get('text', '').replace(e['before'], e['after'], 1):
            out.append('%s: the revised verse is not the old one with only this change' % e['ref'])
    if {e['ref'] for e in data['edits']} != {v['ref'] for v in data['revised_verses']}:
        out.append('"edits" and "revised_verses" are not the same verses')
    for v in data['revised_verses']:
        out += shape_problems(v, role('drafter')['output']['properties']['verses']['items'], 'revised %s' % v.get('ref'))
    if not out:
        dump(data, os.path.join(run, 'person.json'))
        log(run, {'role': 'person', 'version': role('person')['version'], 'type': 'user-edit', 'author': data['said_by'], 'timestamp': now(), 'accepted': True, 'problems': [],
                  'note': data['how'], 'output_sha256': sha(json.dumps(data, ensure_ascii=False, sort_keys=True))})
    return out


def verify(run):
    """Problems when a stored prompt or answer, a script result included, is not the one in the log, or has no line in the log."""
    out, logged = [], set()
    last = {}
    for e in read_log(run):
        if e['accepted']:
            last[(e['role'], 'person' if e.get('after_person') else 'editor' if e.get('after_editor') else '')] = e  # the script may run again; its last result is the stored one
    for (rid, after), e in last.items():
        path = os.path.join(run, 'person.json') if e['type'] == 'user-edit' else output_path(run, rid)
        if after:
            path = path.replace('.json', '-after-%s.json' % after)
        logged.add(os.path.basename(path))
        if not os.path.exists(path):
            out.append('%s: the answer is missing' % rid)
            continue
        if sha(json.dumps(load(path), ensure_ascii=False, sort_keys=True)) != e['output_sha256']:
            out.append('%s: the stored answer is not the one in the log' % rid)
        if e['type'] not in ('script', 'user-edit'):
            if not os.path.exists(prompt_path(run, rid)):
                out.append('%s: the prompt is missing' % rid)
                continue
            with open(prompt_path(run, rid), encoding='utf-8') as f:
                if sha(f.read()) != e['prompt_sha256']:
                    out.append('%s: the stored prompt is not the one in the log' % rid)
    folder = os.path.join(run, 'outputs')
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name not in logged:
            out.append('%s: an output without a line in the log' % name)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('new'); p.add_argument('run'); p.add_argument('passage'); p.add_argument('profile'); p.add_argument('--open-text'); p.add_argument('--base', default='Byz'); p.add_argument('--brief-from'); p.add_argument('--product', default='translation'); p.add_argument('--variant', action='append', default=[], help='ROLE=VARIANT, for example drafter=single-prompt')
    for c in ('prepare', 'record'):
        p = sub.add_parser(c); p.add_argument('run'); p.add_argument('role')
        if c == 'record':
            p.add_argument('answer'); p.add_argument('--model', required=True); p.add_argument('--note', default='')
    p = sub.add_parser('decide'); p.add_argument('run'); p.add_argument('decision')
    for c in ('check', 'verify', 'status'):
        p = sub.add_parser(c); p.add_argument('run')
    a = ap.parse_args(argv)
    if a.cmd == 'new':
        print(json.dumps(new_run(a.run, a.passage, a.profile, a.open_text, base=a.base, brief_from=a.brief_from, product=a.product,
                                 variants=dict(v.split('=', 1) for v in a.variant)), ensure_ascii=False))
    elif a.cmd == 'prepare':
        print(prepare(a.run, a.role))
    elif a.cmd == 'record':
        with open(a.answer, encoding='utf-8') as f:
            problems = record(a.run, a.role, f.read(), a.model, a.note)
        print('\n'.join(problems) if problems else 'recorded: %s' % output_path(a.run, a.role))
        return 1 if problems else 0
    elif a.cmd == 'decide':
        problems = decide(a.run, load(a.decision))
        print('\n'.join(problems) or 'written to person.json; now prepare recheck-person, then check')
        return 1 if problems else 0
    elif a.cmd == 'check':
        data, path = check(a.run)
        print('%s: %d findings; %s' % (path, len(data['findings']), json.dumps(data['counts'])))
    elif a.cmd == 'verify':
        problems = verify(a.run)
        print('\n'.join(problems) or 'every stored prompt and answer is the one in the log')
        try:
            changed = changed_since(a.run)
        except FileNotFoundError as e:
            print('the prompts were not rebuilt: %s is not here (scripts/fetch_data.sh, then the importers)' % os.path.relpath(e.filename))
            return 1 if problems else 0
        print('inputs changed since the run for: %s' % ', '.join(changed) if changed else 'every prompt can be rebuilt from the inputs of today')
        return 1 if problems else 0
    else:
        done = {e['role'] for e in read_log(a.run) if e['accepted']}
        product = load(os.path.join(a.run, 'run.json')).get('product', 'translation')
        for r in roles():
            if r['product'] != product:
                continue
            print('%2d %-20s %-7s %s' % (r['order'], r['id'], r['kind'], 'done' if r['id'] in done else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())

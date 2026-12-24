"""Make src/ows/verb_forms.txt: the English verb forms that the word pages count as one word (received = receive).

One verb a line: the plain verb, then the forms of it that the translations in data/ows.sqlite really use and that the
plain cutting in ows.api would leave apart from it. Regular forms come from the spelling (a dropped e, y to i, a doubled
letter) and count only when the plain verb is itself used in the data; irregular ones from IRREGULAR below. NOT_VERBS and
the ambiguous forms in APART are left out by hand. Read the file after every run: python3 scripts/verb_forms.py"""
import os, re, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from ows import api

IRREGULAR = '''
abide abode
arise arose arisen
awake awoke
bear bore borne born
become became
beget begot begotten
begin began begun
behold beheld
bend bent
bid bade bidden
bind bound
bite bit bitten
blow blew blown
break broke broken
breed bred
bring brought
build built
burn burnt
buy bought
catch caught
choose chose chosen
cling clung
clothe clad
come came
creep crept
deal dealt
dig dug
draw drew drawn
dream dreamt
drink drank drunk
drive drove driven
die dying
dwell dwelt
eat ate eaten
fall fell fallen
feed fed
feel felt
fight fought
find found
flee fled
fling flung
fly flew flown
forbid forbade forbidden
foreknow foreknew foreknown
foresee foresaw foreseen
foretell foretold
forget forgot forgotten
forgive forgave forgiven
forsake forsook forsaken
forswear forswore
freeze froze frozen
get got gotten
give gave given
go went gone
grind ground
grow grew grown
hang hung
hear heard
hew hewed hewn
hide hid hidden
hold held
interweave interwoven
keep kept
kneel knelt kneeled
know knew known
lay laid
lead led
leap leapt
learn learnt
leave left
lend lent
light lit
live lived living
lose lost
make made
mean meant
meet met
melt melted molten
mislead misled
mistake mistook
mow mowed mown
outrun outran
overcome overcame
overtake overtook overtaken
overthrow overthrew overthrown
partake partook partaken
pay paid
rebuild rebuilt
repay repaid
ride rode ridden
ring rang
rise rose risen
run ran
say said
see saw seen
seek sought
sell sold
send sent
shake shook shaken
shear sheared shorn
shine shone
shoot shot
show showed shown
sing sang sung
sink sank sunk
sit sat
slay slew slain
sleep slept
slide slid
sling slung
smite smote smitten
sow sowed sown
speak spoke spoken
speed sped
spend spent
spill spilt
spin spun
spoil spoilt
spring sprang sprung
stand stood
steal stole stolen
stick stuck
sting stung
strew strewn
stride strode
strike struck stricken
strive strove striven
swear swore sworn
sweep swept
swell swelled swollen
swim swam
take took taken
teach taught
tear tore torn
tell told
think thought
throw threw thrown
tread trod trodden
undergo underwent
understand understood
undertake undertook undertaken
uphold upheld
wake woke woken
wear wore worn
weave wove woven
weep wept
win won
wind wound
withdraw withdrew withdrawn
withhold withheld
withstand withstood
wring wrung
write wrote written
'''
# One spelling, two words: "left" is also a side, "lay" is a form of lie and a verb of its own, "flies" are insects,
# "bit" is mostly "a bit", "bears" are animals too, "tears" are wept, "means" is a way, "drunk" is mostly a state, "trapping" is horse gear, "fined" has no plain verb here.
APART = set('left lay lain lies lied lying ground wound born clothing clothes leaves flies seed bit bears sticks tears means lives spoils springs rings fined drunk trapping abode'.split())
# Plain words the spelling rule finds that are not the verb of the form (see is no seed, fine is no fined, Jared is a name).
NOT_VERBS = set('base bit bore cares declaring divine doe ear er far fee fine gave incense jar like low man mat mere mine own pen '
                'pin race route sat saw severe zer'.split())
# "-s" forms the plain cutting misses. Short plural nouns (sins, arms, gods) are left alone: one and many may differ in sense.
S_FORMS = 'adds asks begs dies owes ties uses cries dries tries blesses confesses crushes passes perishes possesses touches washes wishes establishes '\
           'puts cuts sets calls causes lifts pours turns looks stirs spreads stretches covers casts wraps'


def regular(w, used):
    c = []
    for suffix in ('ing', 'ed'):
        t = w[:-len(suffix)]
        if w.endswith(suffix) and len(t) > 1 and re.search('[aeiouy]', t):
            c += [t + 'e', t] + ([t[:-1]] if t[-1] == t[-2] else [])
    if w.endswith('ied'):
        c.append(w[:-3] + 'y')
    c = [b for b in c if used[b] > 1 and b not in api.STOP and b not in NOT_VERBS]
    return max(c, key=lambda b: used[b]) if c else None


def table(used):
    irregular = {}
    for line in IRREGULAR.strip().splitlines():
        plain, *forms = line.split()
        irregular.update({f: plain for f in forms})
    verbs = {}
    for w in sorted(used):
        plain = None if w in APART or w in api.STOP else irregular.get(w) or regular(w, used)
        if plain and api.cut(w) != api.cut(plain):
            verbs.setdefault(plain, []).append(w)
    strong = [line.split()[0] for line in IRREGULAR.strip().splitlines()]
    pairs = [(b, b + ('es' if re.search('(s|x|ch|sh|o)$', b) else 's')) for b in strong]  # "gives", "goes"
    for s in S_FORMS.split():  # "asks", "cries", "touches"
        pairs.append((next(b for b in (s[:-3] + 'y' if s.endswith('ies') else s, s[:-1], s[:-2]) if b != s and used[b]), s))
    for plain, s in pairs:
        if used[s] and s not in APART and s not in api.STOP and s not in verbs.get(plain, []):
            verbs.setdefault(plain, []).append(s)
    lines = [w for p in verbs for w in [p] + verbs[p]]
    assert len(lines) == len(set(lines)), [w for w, n in Counter(lines).items() if n > 1]  # a form belongs to one verb
    return verbs


def main():
    con = api.connect()
    used = Counter(w for t in ('rendering', 'hrendering') for (n,) in con.execute('SELECT norm FROM ' + t) for w in n.split())
    verbs = table(used)
    with open(os.path.join(ROOT, 'src', 'ows', 'verb_forms.txt'), 'w') as f:
        f.writelines(' '.join([p] + sorted(verbs[p])) + '\n' for p in sorted(verbs))
    print(len(verbs), 'verbs,', sum(map(len, verbs.values())), 'forms')


if __name__ == '__main__':
    main()

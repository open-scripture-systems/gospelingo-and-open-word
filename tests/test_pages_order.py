"""make pages must run the lexicon exports before the export scripts that read their output.

On a fresh clone a bare glob ran export_compare.py before export_lexicon.py and failed on the missing
frontends/lexicon.json. No build is run here: the Makefile and the scripts are read as text.
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rel(p):
    return os.path.relpath(p, ROOT)


def all_exports():
    return sorted(rel(p) for p in glob.glob(os.path.join(ROOT, 'scripts', 'export_*.py')))


def pages_order():
    """The export scripts in the order the pages target runs them: EXPORT_FIRST, then the glob rest."""
    mk = open(os.path.join(ROOT, 'Makefile'), encoding='utf8').read()
    first = re.search(r'^EXPORT_FIRST\s*=\s*(.+)$', mk, re.M).group(1).split()
    recipe = re.search(r'^pages:\n((?:\t.*\n)+)', mk, re.M).group(1)
    assert '$(EXPORT_FIRST)' in recipe and 'filter-out $(EXPORT_FIRST)' in recipe, 'pages must run EXPORT_FIRST, then the rest'
    return first + [p for p in all_exports() if p not in first]


def producers():
    """Generated frontends/*.json file name -> the export script that writes it."""
    out = {}
    for p in all_exports():
        src = open(os.path.join(ROOT, p), encoding='utf8').read()
        for name in re.findall(r"""['"]frontends/([\w-]+\.json)['"]""", src):
            if re.search(r"open\(\s*['\"]frontends/%s['\"]\s*,\s*['\"]w" % re.escape(name), src) or "dst = 'frontends/%s'" % name in src:
                out[name] = p
    return out


def consumers():
    """(script, json name) for every export script that reads a generated frontends/*.json."""
    found = []
    for p in all_exports():
        src = open(os.path.join(ROOT, p), encoding='utf8').read()
        for name in re.findall(r"""open\(os\.path\.join\(ROOT,\s*'frontends',\s*'([\w-]+\.json)'\)""", src):
            found.append((p, name))
    return found


class PagesOrder(unittest.TestCase):
    def test_every_export_runs_once(self):
        order = pages_order()
        self.assertEqual(len(order), len(set(order)))
        self.assertEqual(sorted(order), all_exports())

    def test_producers_run_before_their_consumers(self):
        order = pages_order()
        prod = producers()
        cons = consumers()
        self.assertTrue(cons, 'expected export_compare and export_reader to read generated json')
        for script, name in cons:
            self.assertIn(name, prod, '%s reads frontends/%s but no export script writes it' % (script, name))
            self.assertLess(order.index(prod[name]), order.index(script),
                            '%s must run before %s (it reads frontends/%s)' % (prod[name], script, name))


if __name__ == '__main__':
    unittest.main()

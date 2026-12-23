"""Does a Bible translation keep the numbers and the names of the Greek New Testament? See README.md.

The names in __all__ are the interface that stays; everything else may change."""
from .check import NUMBER_STRONGS, check_verse, greek_names, greek_numbers, japanese_numbers, load_names
from .check import form_spans  # noqa: F401  (for __main__)
from .tagnt import read_tagnt

__version__ = '0.1.0'
__all__ = ['check_verse', 'greek_numbers', 'greek_names', 'japanese_numbers', 'load_names', 'read_tagnt', 'NUMBER_STRONGS']

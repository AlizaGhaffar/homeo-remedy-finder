"""Turn a typed sentence (English or Roman Urdu) into repertory search words.

Purely rule-based: a word list (vocabulary.csv) maps everyday words and phrases to
the words the repertory uses, and marks filler words to ignore. No guessing: a word
that is not in the list is searched as typed.
"""

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.importers.parsing import DataFormatError

COMMENT = "#"
# Where one symptom ends and the next begins: commas, semicolons, new lines, "and", "aur".
_PART_BREAK = re.compile(r"[,;\n]+|\b(?:and|aur)\b", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


@dataclass(frozen=True)
class Vocabulary:
    """phrase (tuple of words) -> repertory words; an empty tuple means 'ignore'."""

    meanings: dict[tuple[str, ...], tuple[str, ...]]

    @property
    def longest(self) -> int:
        return max((len(p) for p in self.meanings), default=1)


def words_of(text: str) -> list[str]:
    """Lowercase words of text; punctuation such as '>' or '?' is dropped."""
    return _WORD.findall(text.lower())


def parse_vocabulary(lines: Iterable[str]) -> Vocabulary:
    """Read 'phrase,means' CSV rows, skipping '#' notes. Duplicate phrases are an error."""
    rows = csv.reader(line for line in lines if not line.lstrip().startswith(COMMENT))
    header = next(rows, None)
    if header != ["phrase", "means"]:
        raise DataFormatError("vocabulary: first row must be 'phrase,means'")
    meanings: dict[tuple[str, ...], tuple[str, ...]] = {}
    for row in rows:
        if not row:
            continue
        if len(row) != 2 or not words_of(row[0]):
            raise DataFormatError(f"vocabulary: bad row {row!r}")
        phrase = tuple(words_of(row[0]))
        if phrase in meanings:
            raise DataFormatError(f"vocabulary: {row[0]!r} is listed twice")
        meanings[phrase] = tuple(words_of(row[1]))
    return Vocabulary(meanings)


@lru_cache
def load_vocabulary(path: Path) -> Vocabulary:
    """Load and cache the word list file."""
    with path.open(encoding="utf-8", newline="") as f:
        return parse_vocabulary(f)


def split_parts(sentence: str) -> list[str]:
    """Split a sentence into symptom parts at commas, semicolons, 'and' and 'aur'."""
    return [p.strip() for p in _PART_BREAK.split(sentence) if words_of(p)]


def translate(part: str, vocabulary: Vocabulary) -> list[str]:
    """Replace known phrases (longest first) with repertory words; drop filler words.

    Unknown words are kept as typed. The result has no repeated words.
    """
    words = words_of(part)
    out: list[str] = []
    i = 0
    while i < len(words):
        for size in range(min(vocabulary.longest, len(words) - i), 0, -1):
            phrase = tuple(words[i : i + size])
            if phrase in vocabulary.meanings:
                out.extend(vocabulary.meanings[phrase])
                i += size
                break
        else:
            out.append(words[i])
            i += 1
    return list(dict.fromkeys(out))

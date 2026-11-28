"""Tests for turning a typed sentence into repertory search words."""

import pytest

from app.config import get_settings
from app.importers.parsing import DataFormatError
from app.services.phrases import (
    load_vocabulary,
    parse_vocabulary,
    split_parts,
    translate,
    words_of,
)

VOCAB = parse_vocabulary(
    [
        "# notes are skipped",
        "phrase,means",
        "sar,head",
        "dard,pain",
        "sar dard,head pain",
        "neend nahi aati,sleeplessness",
        "leucorrhoea,leucorrhea",
        "ko,",
        "hai,",
        "",
    ]
)


class TestWords:
    def test_lowercase_and_punctuation_dropped(self):
        assert words_of("HEAD > Pain, agg. can't?") == ["head", "pain", "agg", "can't"]


class TestParseVocabulary:
    def test_phrases_and_filler(self):
        assert VOCAB.meanings[("sar", "dard")] == ("head", "pain")
        assert VOCAB.meanings[("ko",)] == ()
        assert VOCAB.longest == 3

    @pytest.mark.parametrize(
        ("lines", "message"),
        [
            (["word,meaning", "a,b"], "first row"),
            (["phrase,means", "a,b", "A,c"], "listed twice"),
            (["phrase,means", "a,b,c"], "bad row"),
            (["phrase,means", ">,b"], "bad row"),
        ],
    )
    def test_errors(self, lines, message):
        with pytest.raises(DataFormatError, match=message):
            parse_vocabulary(lines)

    def test_bundled_word_list_loads(self):
        vocabulary = load_vocabulary(get_settings().vocabulary_path)
        assert vocabulary.meanings[("short", "height")] == ("dwarfishness",)
        assert vocabulary.meanings[("leucorrhoea",)] == ("leucorrhea",)


class TestSplitParts:
    def test_splits_at_commas_and_and_aur(self):
        text = "raat ko ghabrahat aur pyaas, head pain AND vertigo;\nnausea"
        assert split_parts(text) == ["raat ko ghabrahat", "pyaas", "head pain", "vertigo", "nausea"]

    def test_words_containing_and_are_not_split(self):
        assert split_parts("hands wandering") == ["hands wandering"]

    def test_empty_parts_dropped(self):
        assert split_parts(" , and > ;") == []


class TestTranslate:
    def test_longest_phrase_wins(self):
        assert translate("sar dard", VOCAB) == ["head", "pain"]

    def test_filler_dropped_unknown_kept_no_repeats(self):
        assert translate("raat ko neend nahi aati hai sar sar", VOCAB) == [
            "raat",
            "sleeplessness",
            "head",
        ]

    def test_spelling_variant(self):
        assert translate("Leucorrhoea", VOCAB) == ["leucorrhea"]

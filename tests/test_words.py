"""The one question everything depends on: do two STTs mean the same word?"""
import pytest

from words import same, show, words


@pytest.mark.parametrize("a, b", [("medical", "மெடிக்கல்"), ("22", "ட்வெண்ட்டிடூ"), ("5000", "ஐயாயிரம்"), ("monday", "மண்டே"), ("family", "ஃபேமிலிக்கு"), ("madam", "maam"), ("maam", "மேடம்"), ("okay", "ஓகே"), ("இன்னைக்கு", "இன்னைக்கி")])
def test_same_word_in_another_spelling(a, b): assert same(a, b) and same(b, a)


@pytest.mark.parametrize("a, b", [("ஐயாயிரம்", "ஆறாயிரம்"), ("பதினஞ்சு", "பதினாறு"), ("கட்டிட்டேன்", "கட்டிடுவேன்"), ("கட்டிட்டேன்", "கட்டல"), ("நாளைக்கு", "இன்னைக்கு"), ("monday", "sunday"), ("madam", "மாடல்"), ("list", "லாஸ்ட்")])
def test_words_that_look_close_but_mean_something_else(a, b): assert not same(a, b) and not same(b, a)


def test_words_removes_marks_and_keeps_numbers(): assert words("₹5,000 கட்டிட்டேன், [noise] Madam.") == ["5000", "கட்டிட்டேன்", "madam"]


def test_show_writes_english_words_in_english(): assert [show(w) for w in ("மெடிக்கல்", "emi", "சரி")] == ["medical", "EMI", "சரி"]

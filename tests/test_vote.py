from vote import Word, line_up, vote
from words import words


def said(text, reply=None): return [Word(w, reply) for w in words(text)]


def test_all_agree_gives_a_sure_word():
    place, = vote([said("madam", 4), said("madam", 4), said("மேடம்")])
    assert (place.votes, place.options, place.reply) == (3, [], 4)


def test_two_of_three_win_and_get_a_mark():
    places = vote([said("சரி madam", 0), said("சரி நாளைக்கு", 0), said("சரி மேடம்")])
    assert [p.votes for p in places] == [3, 2] and places[1].words[0].text == "madam" and len(places[1].options) == 3


def test_sarvam_decides_when_all_differ():
    place, = vote([said("கம்பனா", 2), said("somewhere", 2), said("தகுங்க")])
    assert (place.votes, place.words[0].text, place.words[0].reply) == (1, "தகுங்க", 2)


def test_two_different_amounts_are_a_risk():
    place, = vote([said("ஐயாயிரம்", 0), said("ஆறாயிரம்", 0), said("ஐயாயிரம்")])
    assert place.votes == 2 and place.risk == "number"


def test_line_up_finds_the_missing_word():
    steps = line_up(["நான்", "நாளைக்கு", "கட்டிடுவேன்"], ["நான்", "கட்டிடுவேன்"])
    assert [ok for _, _, ok in steps] == [True, False, True]

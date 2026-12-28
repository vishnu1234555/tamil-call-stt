"""The whole way from 3 texts to the lines of a transcript, with made-up STTs instead of the real ones."""
import numpy as np

from cut import RATE, Call, Piece, join
from run import lines_of, listen
from vote import vote


def make_call():
    replies = [Piece(10.0, 11.0, np.full(RATE, 1, np.int16)), Piece(20.0, 22.0, np.full(2 * RATE, 2, np.int16))]
    return Call(30.0, replies, join(replies), [Piece(5.0, 9.0, np.zeros(RATE, np.int16)), Piece(15.0, 18.0, np.zeros(RATE, np.int16))])


def kili(sound):
    """hears "ok madam" in the first reply, "22 madam" in the second one, and both in the long piece"""
    if len(sound) == RATE: return [("ok", 0.1, 0.3), ("madam", 0.4, 0.8)]
    if len(sound) == 2 * RATE: return [("twenty", 0.2, 0.6), ("two", 0.7, 1.0), ("madam", 1.1, 1.5)]
    return [("ok", 0.1, 0.3), ("madam.", 0.4, 0.8), ("twenty", 1.7, 2.1), ("two", 2.2, 2.5), ("madam", 2.6, 3.0)]


def test_words_go_back_to_their_own_reply_and_unsure_words_get_brackets():
    call = make_call()
    texts = listen(call, kili, lambda sound, mode: "ஓகே மேடம் ட்வெண்ட்டி டூ சார்")
    lines = lines_of(call, [vote(t) for t in texts], ["வணக்கம்", "எப்போ கட்டுவீங்க"])
    assert [(x["time"], x["who"]) for x in lines] == [(5.0, "Bot"), (10.0, "Customer"), (15.0, "Bot"), (20.0, "Customer")]
    assert lines[1]["text"] == "ok madam" and lines[3]["text"] == "twenty two [madam]"


def test_it_also_works_with_kili_alone():
    call = make_call()
    texts = listen(call, kili, None)
    assert len(texts[0]) == 2 and [x["text"] for x in lines_of(call, [vote(t) for t in texts], ["", ""])] == ["ok madam", "twenty two madam"]

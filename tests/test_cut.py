import numpy as np
import soundfile

from cut import GAP, LONG, RATE, Piece, Vad, find_bot, find_replies, join, read_sides


def test_a_pause_ends_a_reply():
    sure = [0.0] * 20 + [0.9] * 40 + [0.0] * 30 + [0.9] * 30 + [0.0] * 40   # 32 ms each
    assert find_replies(sure, len(sure) * 512) == [(0.44, 2.12), (2.68, 4.04)]


def test_a_reply_over_25_seconds_is_cut():
    assert all(e - s <= LONG for s, e in find_replies([0.9] * 2000, 2000 * 512))


def test_long_pieces_stay_under_the_limit_and_keep_every_reply():
    replies = [Piece(i * 5.0, i * 5.0 + 4, np.ones(4 * RATE, np.int16)) for i in range(12)]
    long = join(replies)
    assert [n for p in long for n in p.replies] == list(range(12))
    assert all(len(p.sound) <= LONG * RATE for p in long) and long[0].starts[1] == 4 + GAP


def test_no_speech_gives_no_pieces():
    quiet = np.random.default_rng(0).normal(0, 300, 3 * RATE).astype(np.int16)
    assert find_replies(Vad()(quiet), len(quiet)) == [] and join([]) == []


def test_bot_parts_are_found_by_loudness():
    side = np.zeros(5 * RATE, np.int16); side[RATE:2 * RATE] = 5000
    (start, end), = find_bot(side)
    assert 0.8 < start < 1 and 2 < end < 2.3


def test_left_is_the_customer_and_8000_a_second_becomes_16000(tmp_path):
    soundfile.write(tmp_path / "a.wav", np.stack([np.full(8000, 1000), np.full(8000, 2000)], 1).astype(np.int16), 8000)
    mine, bot = read_sides(tmp_path / "a.wav")
    assert len(mine) == RATE and abs(int(mine[RATE // 2]) - 1000) < 20 and abs(int(bot[RATE // 2]) - 2000) < 20


def test_a_wav_with_decimal_numbers_is_not_read_as_silence(tmp_path):
    side = np.full(RATE, 0.25, np.float32)
    soundfile.write(tmp_path / "a.wav", np.stack([side, side * 2], 1), RATE, subtype="FLOAT")
    mine, bot = read_sides(tmp_path / "a.wav")
    assert mine[0] == 8192 and bot[0] == 16384

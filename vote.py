"""vote.py: 3 texts of the same sound -> 1 text, and how sure we are of every word.

all 3 texts have the word  -> take it, it is sure
2 of 3 have the same word  -> take it, but mark it
all 3 are different        -> take the last text (Sarvam's), and mark it
"""
from __future__ import annotations

from dataclasses import dataclass, field

from words import day, number, same, tense, words


@dataclass
class Word:
    text: str
    reply: int | None = None                                          # which reply of the customer it belongs to, if we know


@dataclass
class Place:
    """One place in the text: the words we took, and how many texts have them"""
    words: list[Word]
    votes: int
    options: list[str] = field(default_factory=list)                  # what each text has here, when they differ
    risk: str | None = None                                           # "number", "day" or "yes or no" when the difference can cost money
    reply: int | None = None                                          # which reply of the customer this place is in


def line_up(a: list[str], b: list[str]) -> list[tuple[range, range, bool]]:
    """Put two word lists side by side in the way that needs the fewest changes.

    Returns steps: (words of a, words of b, are they the same?). One word can match two joined words: worldla = world la.
    "?" in a is a word nobody could hear, it matches anything (score.py uses it)."""
    cost = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    step: list[list] = [[None] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            if i == j == 0: continue
            moves = []                                                # (cost, words of a, words of b, same?)
            free = i > 0 and a[i-1] == "?"
            if i and j:
                ok = free or same(a[i-1], b[j-1])
                moves.append((cost[i-1][j-1] + (not ok), 1, 1, ok))
            if i > 1 and j and "?" not in a[i-2:i] and same(a[i-2] + a[i-1], b[j-1]): moves.append((cost[i-2][j-1], 2, 1, True))
            if i and j > 1 and not free and same(a[i-1], b[j-2] + b[j-1]): moves.append((cost[i-1][j-2], 1, 2, True))
            if j: moves.append((cost[i][j-1] + 1, 0, 1, False))       # b has an extra word
            if i: moves.append((cost[i-1][j] + (not free), 1, 0, free))  # b misses a word
            best = min(moves, key=lambda m: m[0])
            cost[i][j], step[i][j] = best[0], best[1:]
    steps, i, j = [], len(a), len(b)
    while i or j:                                                     # walk back along the cheapest way
        n, m, ok = step[i][j]
        steps.append((range(i - n, i), range(j - m, j), ok))
        i, j = i - n, j - m
    return steps[::-1]


def find_places(texts: list[list[str]]) -> list[tuple[list[slice], bool]]:
    """Cut the texts at the words that ALL of them have. Returns [(which words of each text, do all agree?)]"""
    first, others = texts[0], texts[1:]
    found = [{x[0]: (y[0], y[-1] + 1, len(x)) for x, y, ok in line_up(first, t) if ok} for t in others]
    out, start = [], [0] * len(texts)
    for i in range(len(first)):
        hits = [f.get(i) for f in found]
        if not all(hits) or len({n for _, _, n in hits}) > 1: continue   # not every text has this word
        begin, end = [i] + [h[0] for h in hits], [i + hits[0][2]] + [h[1] for h in hits]
        if any(s < b for s, b in zip(start, begin)): out.append(([slice(s, b) for s, b in zip(start, begin)], False))
        out.append(([slice(b, e) for b, e in zip(begin, end)], True))
        start = end
    if any(s < len(t) for s, t in zip(start, texts)): out.append(([slice(s, len(t)) for s, t in zip(start, texts)], False))
    return out


def same_text(a: list[str], b: list[str]) -> bool:
    return "".join(a) == "".join(b) or (len(a) == len(b) and all(same(x, y) for x, y in zip(a, b)))


def find_risk(options: list[str]) -> str | None:
    """Do the options differ in a number, a day, or yes / no / paid / will pay? A person must listen to these first."""
    for name, read in (("number", number), ("day", day), ("yes or no", tense)):
        found = [{read(w) for w in words(o)} - {None} for o in options]
        if name == "yes or no": found = [f for f in found if f]       # only when two options both say something
        if any(f != found[0] for f in found): return name
    return None


def vote(texts: list[list[Word]]) -> list[Place]:
    """texts = [kili on short pieces, kili on the long piece, Sarvam on the long piece]. The last one decides when all differ."""
    out = []
    for cuts, agree in find_places([[w.text for w in t] for t in texts]):
        parts = [t[c] for t, c in zip(texts, cuts)]
        reply = next((w.reply for p in parts for w in p if w.reply is not None), None)
        if agree:
            out.append(Place(parts[0], len(texts), reply=reply))
            continue
        plain = [[w.text for w in p] for p in parts]
        votes = [sum(same_text(a, b) for b in plain) for a in plain]   # how many texts have the same as this one
        best = votes.index(max(votes)) if max(votes) > 1 and votes.count(max(votes)) == max(votes) else len(texts) - 1
        options = [" ".join(p) for p in plain]
        taken = parts[best] if parts[best] and parts[best][0].reply is not None else lend_reply(parts, best)
        out.append(Place(taken, votes[best], options, find_risk(options), reply))
    return out


def lend_reply(parts: list[list[Word]], best: int) -> list[Word]:
    """Sarvam gives no times. Its words get the reply number of kili's words in the same place."""
    known = next((p for p in (parts[1], parts[0]) if p and p[0].reply is not None), []) if len(parts) > 1 else []
    return [Word(w.text, known[n * len(known) // len(parts[best])].reply if known else None) for n, w in enumerate(parts[best])]

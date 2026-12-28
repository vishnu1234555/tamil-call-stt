"""score.py: our transcripts against the correct text that a person typed -> results/accuracy.md

python score.py                      uses transcripts/ and data/correct_text.csv

Wrong in 100 = (wrong words + missing words + extra words) for every 100 correct words. Lower is better.
Words that an STT writes on noise count as extra. The same word in Tamil or English letters is not a mistake.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path

from vote import line_up
from words import day, number, words

HOW = {"typed from zero": "typed by ear, from zero", "fixed on the page": "corrected on a page that showed our text", "two people talking": "other people talk in the background"}


def correct_words(text: str) -> list[str]:
    """[?] in the typed text is a word nobody could hear. It matches anything and is not counted."""
    return ["?" if w == "qqq" else w for w in words(text.replace("[?]", " qqq "))]


def count_wrong(right: list[str], ours: list[str]) -> int:
    return sum(max(sum(right[i] != "?" for i in a), len(b)) for a, b, ok in line_up(right, ours) if not ok)


def is_big(word: str) -> bool:
    """an amount, a number, a day or a month"""
    return number(word) is not None or day(word) is not None


def read_correct(file: Path) -> tuple[dict[str, list[str]], dict[str, str]]:
    """{call: correct words}, {call: how it was typed}. (noise) = the customer said nothing there."""
    rows = collections.defaultdict(list)
    for r in csv.DictReader(file.open(encoding="utf-8-sig")): rows[r["call"]].append(r)
    text, how = {}, {}
    for call, rs in rows.items():
        rs.sort(key=lambda r: float(r["start"]))
        text[call] = [w for r in rs if r["text"] != "(noise)" for w in correct_words(r["text"])]
        kinds = {r["how"] for r in rs}
        how[call] = next(k for k in ("two people talking", "typed from zero", "fixed on the page") if k in kinds)
    return text, how


def check_marks(right: list[str], places: list[dict], seen: dict) -> None:
    """Were the sure words right? Was every wrong amount or date marked?"""
    ours, votes, gaps = [], [], set()
    for p in places:
        if not p["words"]: gaps.add(len(ours))                        # one text has a word here, we took nothing
        for w in p["words"]: ours.append(w["text"]); votes.append(0 if not p["options"] else 3 - p["votes"])
    for a, b, ok in line_up(right, ours):
        marked = any(votes[j] for j in b) if len(b) else b.start in gaps
        for j in b: seen["words", votes[j]][0] += ok; seen["words", votes[j]][1] += 1
        for i in a:
            if right[i] != "?" and is_big(right[i]): seen["big"]["right" if ok else "marked" if marked else "not marked"] += 1
        for j in b:
            if is_big(ours[j]) and not votes[j]: seen["big"]["sure and right" if ok else "sure and wrong"] += 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--transcripts", type=Path, default=Path("transcripts"))
    ap.add_argument("--correct", type=Path, default=Path("data/correct_text.csv"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    a = ap.parse_args()
    right, how = read_correct(a.correct)
    calls: dict[str, dict] = {}
    for f in sorted(a.transcripts.glob("*.json")):
        j = json.loads(f.read_text(encoding="utf-8"))
        name = j["call"].split(" ")[0]                                # "call_x (1)" is a copy of call_x, count it once
        if name in right and j["places"]: calls.setdefault(name, j)
    if missing := set(right) - set(calls): print("no transcript for", ", ".join(sorted(missing)))
    names = [*next(iter(calls.values()))["texts"], "final"]
    size = {c: sum(w != "?" for w in right[c]) for c in calls}
    wrong = {c: {n: count_wrong(right[c], words(" ".join(j["texts"][n]))) for n in names[:-1]} | {"final": count_wrong(right[c], [w["text"] for p in sum(j["places"], []) for w in p["words"]])} for c, j in calls.items()}

    def row(title: str, cs: list[str]) -> str:
        n = sum(size[c] for c in cs)
        return f"| {title} | {len(cs)} | {n} | " + " | ".join(f"{100 * sum(wrong[c][x] for c in cs) / n:.1f}" for x in names) + " |" if n else ""

    def table(rows: list[str]) -> list[str]:
        return ["| | Calls | Words | " + " | ".join(names[:-1]) + " | **final** |", "|---|" + "---|" * (len(names) + 2), *filter(None, rows), ""]

    normal = [c for c in calls if how[c] != "two people talking"]
    out = ["# Accuracy", "", "Customer's side only. Wrong in 100 = wrong + missing + extra words for every 100 correct words. Lower is better.", "", "## By how the correct text was typed", ""]
    out += table([row(t, [c for c in calls if how[c] == k]) for k, t in HOW.items()] + [row("**all normal calls** (first two rows)", normal)])
    out += ["## By ViH's own folders", ""]
    folders = sorted({j["folder"] for j in calls.values()}, reverse=True)
    out += table([row(f, [c for c in normal if calls[c]["folder"] == f]) for f in folders] + [row("the noisy calls, all from " + ", ".join(sorted({calls[c]["folder"] for c in calls if c not in normal})), [c for c in calls if c not in normal])])

    seen = collections.defaultdict(lambda: [0, 0]); seen["big"] = collections.Counter()
    for c in normal: check_marks(right[c], sum(calls[c]["places"], []), seen)
    out += ["## Can we trust the words without a mark? (normal calls)", "", "| | Right | Written | Right in 100 |", "|---|---|---|---|"]
    for k, t in ((0, "all texts agree, no mark"), (1, "2 of 3 agree, marked [ ]"), (2, "all differ, marked [ ]")):
        ok, n = seen["words", k]
        if n: out.append(f"| {t} | {ok} | {n} | {100 * ok / n:.0f} |")
    b = seen["big"]
    out += ["", f"Amounts, numbers and dates the customer said: {b['right'] + b['marked'] + b['not marked']}. Right: {b['right']}. Wrong or missing, but marked: {b['marked']}. Wrong or missing, without a mark: {b['not marked']}.",
            f"Amounts, numbers and dates we wrote without a mark: {b['sure and right'] + b['sure and wrong']}, right: {b['sure and right']}.", "",
            "## Every call", "", "| Call | Folder | Correct text | Words | Wrong in 100 | Texts agree on |", "|---|---|---|---|---|---|"]
    for c in sorted(calls, key=lambda c: -calls[c]["agree"]):
        out.append(f"| {c} | {calls[c]['folder']} | {HOW[how[c]]} | {size[c]} | {100 * wrong[c]['final'] / max(1, size[c]):.1f} | {calls[c]['agree']} of 100 words |")
    a.out.mkdir(exist_ok=True)
    (a.out / "accuracy.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()

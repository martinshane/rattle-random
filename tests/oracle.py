#!/usr/bin/env python3
"""Exact reduction, finite draw and shuffle checks, plus reduced-width TSV fixtures."""

import sys

M = 1 << 64
D = 256
S = M // D


def attempt(word, bound):
    high, low = divmod(word * bound, M)
    return None if low < M % bound else high


def table():
    # Build each block from the right endpoints of its accepted intervals.
    # This generator never calls attempt().
    for j in (0, S - 1):
        for d in range(1, D):
            width = D // d
            answers = [None] * D
            for v in range(d):
                end = ((v + 1) * D + d - 1) // d
                for x in range(end - width, end):
                    if not 0 <= x < D or answers[x] is not None:
                        raise AssertionError((j, d, v, x))
                    answers[x] = j * d + v
            for x, answer in enumerate(answers):
                yield j * D + x, d * S, answer


def finite(words, lo, hi):
    for used, word in enumerate(words, 1):
        value = attempt(word, hi - lo)
        if value is not None:
            return lo + value, used
    return None


def check_draws():
    b, top = 3 << 62, M - 1
    words = [0, 4, 2, 3]
    cases = [
        ([], 0, 1, None),
        ([], 10, 11, None),
        ([0, 4], 0, b, None),
        ([0, 4], 10, 10 + b, None),
        ([1, 2], 0, b, (0, 1)),
        ([1, 2], 10, 10 + b, (10, 1)),
        ([0, 4, 2], 0, b, (1, 3)),
        (words, 0, b, (1, 3)),
        (words, 10, 10 + b, (11, 3)),
        ([top], top - 1, top, (top - 1, 1)),
        ([top], top - 2, top, (top - 1, 1)),
        ([0, top], 0, top, (top - 1, 2)),
    ]
    for ws, lo, hi, expected in cases:
        actual = finite(ws, lo, hi)
        if actual != expected:
            raise AssertionError((ws, lo, hi, expected, actual))
    _, used = finite(words, 0, b)
    if finite(words[used:], 10, 10 + b) != (12, 1):
        raise AssertionError("resumed draw")
    print("oracle passed 13 finite draws")


def shuffle_ref(items, words):
    result = list(items)
    active, used = len(result), 0
    while active > 1:
        draw = finite(words[used:], 0, active)
        if draw is None:
            return result, len(words), active
        j, spent = draw
        used += spent
        active -= 1
        result[active], result[j] = result[j], result[active]
    return result, used, active


def check_shuffles():
    h, top = 1 << 63, M - 1
    three = [10, 20, 30]
    four = [10, 20, 30, 40]
    cases = [
        ([], [0], ([], 0, 0)),
        ([42], [0], ([42], 0, 1)),
        ([1, 2], [0, 99], ([2, 1], 1, 1)),
        ([1, 2], [top], ([1, 2], 1, 1)),
        (three, [], (three, 0, 3)),
        (three, [0, 0], (three, 2, 3)),
        (three, [0, 1, 0, 99], ([20, 30, 10], 3, 1)),
        ([7, 7, 2, 7, 2], [1, 0, 0, 1, 0, 99], ([7, 2, 7, 2, 7], 5, 1)),
        (four, [0, 0], ([40, 20, 30, 10], 2, 3)),
        (four, [0, 0, 1, 0], ([20, 30, 40, 10], 4, 1)),
    ]
    for xs, ws, expected in cases:
        actual = shuffle_ref(xs, ws)
        if actual != expected or sorted(actual[0]) != sorted(xs):
            raise AssertionError((xs, ws, expected, actual))

    outputs = ([20, 30, 10], [30, 20, 10], [30, 10, 20],
               [10, 30, 20], [20, 10, 30], [10, 20, 30])
    for i, first in enumerate((1, h, top)):
        for j, second in enumerate((0, h)):
            actual = shuffle_ref(three, [first, second])
            if actual != (outputs[2 * i + j], 2, 1):
                raise AssertionError((first, second, actual))

    partial, used, active = shuffle_ref(four, [0, 0])
    front, spent, left = shuffle_ref(partial[:active], [1, 0])
    resumed = front + partial[active:], used + spent, left
    if (spent, left) != (2, 1) or resumed != shuffle_ref(four, [0, 0, 1, 0]):
        raise AssertionError(resumed)
    print("oracle passed shuffle vectors, six three-item choices and resumption")


def self_test():
    check_draws()
    check_shuffles()
    for word, bound, expected in (
        (0, 1, 0),
        (M - 1, 1, 0),
        (0, M - 1, None),
        (1, M - 1, 0),
        (M - 1, M - 1, M - 2),
        (M // 2, 2, 1),
    ):
        if attempt(word, bound) != expected:
            raise AssertionError((word, bound, expected))

    if [attempt(r, 3 * (M // 4)) for r in range(4)] != [None, 0, 1, 2]:
        raise AssertionError("three-quarter bound")

    accepted = rejected = blocks = 0
    for word, bound, expected in table():
        j, x = divmod(word, D)
        d = bound // S
        if x == 0:
            counts = [0] * d
            misses = 0
        actual = attempt(word, bound)
        if actual != expected or (M - bound) % bound != M % bound:
            raise AssertionError((word, bound, expected, actual))
        if actual is None:
            rejected += 1
            misses += 1
        else:
            accepted += 1
            counts[actual - j * d] += 1
        if x == D - 1:
            if misses != D % d or counts != [D // d] * d:
                raise AssertionError((j, d, misses, counts))
            blocks += 1

    if (blocks, accepted, rejected) != (510, 107642, 22918):
        raise AssertionError((blocks, accepted, rejected))
    print(f"oracle passed {blocks} blocks, {accepted} accepted, {rejected} rejected")


if __name__ == "__main__":
    if sys.argv[1:] == ["self-test"]:
        self_test()
    elif len(sys.argv) == 3 and sys.argv[1] == "differential":
        from pathlib import Path
        # Isolated mode omits the script directory from the import path.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from linked import differential
        differential(sys.argv[2], table, attempt, finite, shuffle_ref)
    elif sys.argv[1:] == ["table"]:
        print("word", "bound", "expected", sep="\t")
        for word, bound, answer in table():
            print(word, bound, answer, sep="\t")
    else:
        raise SystemExit("usage: oracle.py self-test | table | differential PICK")

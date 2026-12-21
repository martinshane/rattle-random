"""Exact stdin/stdout regression checks for the linked pick executable."""

import struct
import subprocess
from pathlib import Path

M = 1 << 64
TOP = M - 1
BATCH = 4096
FRAME = struct.Struct("<cBB16Q")


def frame(tag, words, args):
    n, k = len(words), len(args)
    if n > 8 or k > 8:
        raise ValueError((n, k))
    # Poison unused slots so accidental extra attempts are visible.
    return FRAME.pack(tag, n, k, *words, *([TOP] * (8 - n)),
                      *args, *([TOP] * (8 - k)))


def line(tag, *fields):
    return (tag + "".join(f"{x:016x}" for x in fields) + "\n").encode("ascii")


def single(word, bound, expected):
    reply = b"N\n" if expected is None else line("A", expected)
    return frame(b"A", [word], [bound]), reply


def boundaries(attempt):
    pairs = [(3, 1), (7, 2), ((1 << 63) + 1, 1),
             (3 << 62, 3 << 61), (TOP, M - 3)]
    for bound, v in pairs:
        q, t = divmod(M, bound)
        start = (v * M + t + bound - 1) // bound
        for x in (start - 1, start, start + q - 1, start + q):
            answer = attempt(x, bound)
            if (answer == v) != (start <= x < start + q):
                raise AssertionError((x, bound, v, answer))
            yield single(x, bound, answer)


def draws(finite):
    b = 3 << 62
    ws = [0, 4, 2, 3]
    _, used = finite(ws, 0, b)
    cases = [
        ([], [1]), ([], [10, 11]),
        ([0, 4], [b]), ([0, 4], [10, 10 + b]),
        ([1, 2], [b]), ([1, 2], [10, 10 + b]),
        ([0, 4, 2], [b]), (ws, [b]), (ws, [10, 10 + b]),
        ([TOP], [TOP - 1, TOP]), ([TOP], [TOP - 2, TOP]),
        ([0, TOP], [0, TOP]), (ws[used:], [10, 10 + b]),
    ]
    for words, args in cases:
        below = len(args) == 1
        result = finite(words, 0 if below else args[0], args[-1])
        reply = b"N\n" if result is None else line("D", *result)
        yield frame(b"B" if below else b"R", words, args), reply


def shuffles(shuffle_ref):
    three = [10, 20, 30]
    four = [10, 20, 30, 40]
    paused, _, active = shuffle_ref(four, [0, 0])
    cases = [
        ([], [0]), ([42], [0]),
        ([1, 2], [0, 99]), ([1, 2], [TOP]),
        (three, []), (three, [0, 0]), (three, [0, 1, 0, 99]),
        ([7, 7, 2, 7, 2], [1, 0, 0, 1, 0, 99]),
        (four, [0, 0]), (four, [0, 0, 1, 0]),
        (paused[:active], [1, 0]),
    ]
    for items, words in cases:
        result, used, left = shuffle_ref(items, words)
        yield frame(b"S", words, items), line("S", used, left, *result)


def invoke(exe, payload, status, label):
    proc = subprocess.run([exe], input=payload, capture_output=True, timeout=30)
    if proc.returncode != status or proc.stderr:
        raise AssertionError((label, status, proc.returncode,
                              proc.stdout[:180], proc.stderr[:500]))
    return proc.stdout


def compare(exe, rows, label):
    payload = b"".join(request for request, _ in rows)
    actual = invoke(exe, payload, 0, label)
    expected = b"".join(reply for _, reply in rows)
    if actual == expected:
        return
    lines = actual.splitlines(keepends=True)
    for index, (request, reply) in enumerate(rows):
        got = lines[index] if index < len(lines) else None
        if got != reply:
            raise AssertionError((label, index, FRAME.unpack(request), reply, got))
    raise AssertionError((label, "extra bytes", actual[len(expected):][:180]))


def invalid_batches(exe):
    good = frame(b"A", [1], [3])
    bad = [
        b"", good[:-1], good + good[:-1], good * BATCH + b"x",
        good + frame(b"?", [], []),
        frame(b"A", [], [1]), frame(b"A", [1], []),
        frame(b"A", [1], [0]), frame(b"B", [], [0]),
        frame(b"B", [], [1, 2]), frame(b"R", [], [1]),
        frame(b"R", [], [1, 1]), frame(b"R", [], [2, 1]),
        b"S\x09\x00" + good[3:], b"S\x00\x09" + good[3:],
    ]
    for index, payload in enumerate(bad):
        actual = invoke(exe, payload, 2, ("invalid", index))
        if actual != b"ERR\n":
            raise AssertionError(("invalid", index, actual[:180]))
    return len(bad)


def differential(binary, table, attempt, finite, shuffle_ref):
    exe = str(Path(binary).resolve(strict=True))
    rows = []
    accepted = rejected = batches = 0
    # table() computes by inverse intervals, without calling attempt().
    for word, bound, answer in table():
        rows.append(single(word, bound, answer))
        if answer is None:
            rejected += 1
        else:
            accepted += 1
        if len(rows) == BATCH:
            compare(exe, rows, ("table", batches))
            batches += 1
            rows.clear()
    if rows:
        compare(exe, rows, ("table", batches))
        batches += 1

    edges = list(boundaries(attempt))
    selections = list(draws(finite))
    orders = list(shuffles(shuffle_ref))
    counts = (accepted, rejected, batches, len(edges), len(selections), len(orders))
    if counts != (107642, 22918, 32, 20, 13, 11):
        raise AssertionError(counts)
    mixed = edges + selections + orders
    compare(exe, mixed, "mixed")
    invalid = invalid_batches(exe)
    if invalid != 15:
        raise AssertionError(invalid)
    total = accepted + rejected + len(mixed)
    print(f"differential passed {total} requests in {batches + 1} batches "
          f"({accepted + rejected} table, {accepted} accepted, {rejected} rejected, "
          f"{len(edges)} boundary, {len(selections)} draw, {len(orders)} shuffle), "
          f"{invalid} invalid batches")

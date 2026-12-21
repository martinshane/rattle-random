# Rattle Random: bounded random integers and Fisher–Yates shuffles

[Run the checks](#build-and-check) · [Library API](#library-api) · [Proof limits](TRUST.md) · [0BSD](LICENSE)

`rand_range` is a library for [Anthropic’s Rattle language](https://github.com/anthropics/rattle).
You supply 64-bit words. The library uses them to pick an integer in a range
or shuffle a slice in place. If the words run out, you can resume the shuffle
without disturbing the part you already finished.

**Why reject a draw?** Imagine picking among three items with two random bits.
There are four possible inputs. If you map all four directly to three items,
one item must get more chances than another. Reject one input and each item
can have exactly one way to win.

For every positive `u64` bound, the checked proof counts the accepted inputs
out of all `2^64` possibilities. Each output has exactly the same count.
A separate proof shows that shuffling never loses or duplicates an item,
even if it stops halfway. The library does not generate random bits or
verify the quality of your source.

**Would a shuffle that does nothing pass?** In [experiment G4](MUTATIONS.md),
we changed both the code and its specification to swap each item with itself.
The proof that every item survived still passed. A [separate check](rand_range/lemmas/ShuffleWitness.antt)
required `[10, 20, 30]` to become `[20, 30, 10]` for the words `[1, 0]`.
That check caught the mistake.

## A draw in three attempts

With bound `3 × 2^62`, the words `0` and `4` are rejected. Word `2`
gives value `1`. The fourth word is still available for another draw.

```rust
use rand_range::{draw_below, draw_range};

#[test]
fn first_and_suffix() {
    let b: u64 = 0xc000_0000_0000_0000;
    let words: &[u64] = &[0, 4, 2, 3];

    let (value, used): (u64, usize) = draw_below(words, b).unwrap();
    assert!(value == 1);
    assert!(used == 3);

    assert!(draw_range(words, 10, 0xc000_0000_0000_000a) == Some((11, 3)));

    let rest = words.split_at(used).1;
    assert!(draw_range(rest, 10, 0xc000_0000_0000_000a) == Some((12, 1)));
}
```

This [test](rand_range/src/draw_tests.rt) unwraps a known successful
draw. Handle `None` explicitly when the caller can run out of words.

## What the proof establishes

Lemire's multiply-and-reject method uses the full product of the input
word and the bound. Write `M = 2^64`, `b = bound` and `p = word × b`.
Reject if `p mod M < M mod b`. Otherwise return `floor(p / M)`.

For every `0 < b < M` and `0 ≤ v < b`, the checked
[counting theorems](rand_range/lemmas/Count.antt) give

- `equal_fibers_u64` — exactly `floor(M / b)` words return `Some(v)`.
- `rejection_count_u64` — exactly `M mod b` words return `None`.

The [interval proof](rand_range/lemmas/Fibers.antt) identifies all words
for a given value. The count proof gives inverse maps between those
words and the integers from zero through `floor(M / b) - 1`.

**Where probability enters.** Fix the bounds or shuffle length and the
word budget. With independent, uniformly distributed input words, a draw
is uniform conditional on success. A shuffle is uniform over permutations
of positions conditional on completion. Each statement requires the
conditioning event to have positive probability.
These probability statements and the source assumption are outside the
proof. No security or unpredictability guarantee follows.

## Library API

To use the library in this workspace, add `"//rand_range:rand_range"` to
your target’s `deps`, as in [pick/BUILD.bazel](pick/BUILD.bazel). Import
the functions you need with `use rand_range::{attempt_u64, draw_below,
draw_range, shuffle};`. The [pick executable](pick/src/main.rt) uses all four.

The following declarations and contracts are quoted from the source.
All four operations are total under their stated preconditions.
`words.now` is the supplied slice. `items.old` and `items.new` describe
the slice before and after the mutable borrow.

### One word

[attempt_u64](rand_range/src/lib.rt) accepts or rejects one word.
A rejection lets the caller decide whether to retry.

```rust
#[total]
pub fn attempt_u64(word: u64, bound: u64) -> Option<u64>
    requires { 0 < bound }
    ensures exact {
        result ≡ specs.attempt_at (2 ^ 64) word bound
    }
    ensures range {
        (v : ℕ) → result ≡ Some v → v < bound
    }
    ensures rejection {
        (result ≡ None)
        ↔ ((word * bound) % (2 ^ 64) < (2 ^ 64) % bound)
    }
```

### Finite draws

[draw_below](rand_range/src/draw.rt) returns the first accepted value
and the number of words through that acceptance. The [first-acceptance
theorem](rand_range/lemmas/First.antt) identifies the rejected prefix
and the unused suffix. `None` means every word was rejected, including
the case of an empty slice.

```rust
#[total]
pub fn draw_below(words: &[u64], bound: u64) -> Option<(u64, usize)>
    requires { 0 < bound }
    ensures consumed {
        result ≡ first_accept words.now bound
    }
    ensures bounds {
        in_bounds bound (length words.now) result
    }
    ensures exhausted {
        (result ≡ None) ↔ (all_rejected words.now bound ≡ true)
    }
```

[draw_range](rand_range/src/draw.rt) draws below `hi - lo` and adds
`lo` on success. It preserves consumption and exhaustion. The exclusive
endpoint must fit in a `u64`, so `hi = 2^64` is outside this API.
The [range laws](rand_range/lemmas/DrawLaws.antt) also give the exact
one-word count for each value in `[lo, hi)`.

```rust
#[total]
pub fn draw_range(words: &[u64], lo: u64, hi: u64) -> Option<(u64, usize)>
    requires { lo < hi }
    ensures exact {
        result ≡ shifted lo (first_accept words.now (hi - lo))
    }
    ensures range {
        (v used : ℕ) → result ≡ Some (v, used) →
            (lo ≤ v) × (v < hi) × (0 < used) × (used ≤ length words.now)
    }
```

### In-place shuffle

[shuffle](rand_range/src/fisher_yates.rt) returns `(used, active)`.
Each accepted index selects a partner for the last active item.
A rejection consumes one word and leaves the active prefix unchanged.
The [permutation proof](rand_range/proofs/Shuffle.antt) composes swaps
independently of the exact shuffle model. Every item is preserved with
its multiplicity, even when the words run out.

```rust
#[total]
pub fn shuffle<T>(items: &mut [T], words: &[u64]) -> (usize, usize)
    ensures exact {
        let out = shuffle_spec items.old words.now in
        (items.new ≡ out.0) × (result.0 ≡ out.1) × (result.1 ≡ out.2)
    }
    ensures permutation { Perm items.new items.old }
    ensures size { length items.new ≡ length items.old }
    ensures consumed { result.0 ≤ length words.now }
    ensures remaining { result.1 ≤ length items.old }
    ensures exhausted { 1 < result.1 → result.0 ≡ length words.now }
    ensures progress {
        (0 < length items.old → 0 < result.1)
        × (length items.old ≤ result.0 + result.1)
    }
```

If `active <= 1`, the shuffle is complete. Otherwise all supplied words
were consumed. Pass `items.split_at_mut(active).0` and fresh words to
the next call. Keep the finished suffix in place and add the two
consumption counts. [Resume](rand_range/lemmas/Resume.antt) proves
composition of batches on the full model state. The [resumption test](rand_range/src/shuffle_tests.rt)
checks the concrete split-slice call against a single uninterrupted run.

## Build and check

Use Bash, Git and Docker with a Linux/amd64 environment that supports AVX2.
Allow 16 GiB of memory for the container. The first build downloads the
compiler image and Bazel modules. This checks the committed tree at `HEAD`,
not uncommitted edits. Docker removes the container on exit.

```bash
set -euo pipefail
git clone https://github.com/martinshane/rattle-random.git
cd rattle-random
image=ghcr.io/martinshane/rattle-toolchain@sha256:31c9d8ccd5b2340cdeeaab08a767a8aa426a063632bd0c123c2c7d358234e137
docker pull --platform linux/amd64 "$image"
git archive HEAD | docker run --rm --init -i --platform linux/amd64 \
  --pull=never --workdir /opt/site "$image" bash -euo pipefail -c '
    tar -xf -
    bash scripts/check.sh
    python3 -BSc "from tests.linked import frame; import sys; sys.stdout.buffer.write(frame(b\"B\", [0,4,2,3], [3 << 62]))" | bazel-bin/pick/pick
  '
```

The last line runs the draw above. Expect `D00000000000000010000000000000003`:
`D` for a successful draw, then the value `1` and the number of words used, `3`,
each printed as 16 hexadecimal digits. See [the wire format](TRUST.md#session-5-linked-consumer).

The [check script](scripts/check.sh) verifies Bazel `9.3.1`, Rattle
revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` and compiler SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The [module override](MODULE.bazel) resolves the sibling checkout at
`/opt/rattle/rattle` from `/opt/site`.

## Checked consumer and test evidence

[pick](pick/src/main.rt) reads batches of 131-byte binary requests and
prints one ASCII line per request in a valid batch. It exercises all four operations.
The proofs cover the exact response bytes for decoded arguments and a
663,552-byte bound on successful batch results. The unconfined I/O code
is checked for absence of panics. Input routing, delivered bytes and
exit statuses are tested on the corpus. There is no end-to-end I/O
theorem or guarantee that blocking calls finish. See the
[wire format and trust boundary](TRUST.md#session-5-linked-consumer).

| Check | Result |
| --- | --- |
| Local run with cached actions | 21 Rattle tests passed |
| Linked verdicts | Both the test harness and `pick` matched their verdicts byte for byte. Neither had a `.verdict.axioms` file. |
| Python differential | 130,604 valid requests in 33 batches and 15 invalid batches passed |
| Clean archive run | Passed: `git archive` into a fresh `--rm` container from the pinned toolchain image (4 CPUs, 16 GiB, no cache), `bash scripts/check.sh` exit 0, oracle, 21 tests, differential and both verdict hashes identical to the local run. Peak memory 10.9 GB, no OOM kill. |
| [GitHub Actions](https://github.com/martinshane/rattle-random/actions/workflows/check.yml) | The [workflow](.github/workflows/check.yml) checks pushes to `main`, pull requests and manual runs. |

The [Python oracle](tests/oracle.py) builds the reduced-width table from
interval endpoints. For each bound `d × 2^56` with `d = 1…255`, it
enumerates the first and last 256 words. Those 130,560 cases include
107,642 acceptances and 22,918 rejections. The [linked checks](tests/linked.py)
add 20 boundary positions, 13 draws and 11 shuffles. They compare
stdout byte for byte, check status and require empty stderr. Empty
stdin is one invalid batch and gives `ERR` followed by LF with status 2.

## Mutation evidence

The [mutation catalog](MUTATIONS.md) records each experiment against
its own baseline. Across sessions 1 to 5, proofs rejected **20**
non-control changes, including five coordinated code and specification
changes. For each of those five changes, the only reported proof failures
were in a separate theorem or witness module. The G01 control removed both
the `Fibers` module and the rejection clause, so it does not isolate which
check was necessary. Two further consumer changes (M16, M17) passed the
proofs by design and were caught only by the Python differential; they
are counted as test catches, not proof rejections. All **6** control
builds passed. The five coordinated controls then failed executable
tests or the differential. The sixth was a positive build control for
copying elements.

## Why rejection matters

A local probe of [rattle-seeds fastrand at 93962b7](https://github.com/apenugon/rattle-seeds/blob/93962b78623c50eece71e7803cc2682968bd0d36/fastrand/src/lib.rt#L70-L90)
motivated the counting theorem. At that revision, `next_u64_bounded`
returns the high half of the product without a rejection step. With
bound `3 × 2^62`, four consecutive inputs starting at `4k` map to
`3k, 3k, 3k+1, 3k+2`. The first output has twice as many inputs.

Starting with seed `20261220`, the compiled probe observed **14,893
multiples of three in 30,000 draws (49.6%)**. A uniform draw over
that range has probability `1/3` of being a multiple of three.
This observation concerns that revision and that run. In `rand_range`,
the first word of each such group is rejected, leaving one input per
output at this bound.

## Credits and license

[Shane Martin](https://github.com/martinshane) directed this independent project.
Claude and Codex wrote and checked the implementation, proofs and tests.
The sampling method is due to Daniel Lemire, *Fast Random Integer Generation
in an Interval*. The shuffle uses Durstenfeld’s in-place version of Fisher–Yates.

The original code and documentation in this repository are available under
[Zero-Clause BSD (0BSD)](LICENSE). You may use, modify and distribute them,
including commercially, without requiring attribution. The Rattle toolchain
and other external dependencies retain their own licenses. No third-party
random library is bundled here.

# Verification and trust boundary

## Session 1 scope

The library accepts a caller-supplied 64-bit word and a positive
64-bit bound. A single attempt returns an accepted value below the
bound or reports rejection with None.

The local check of the released implementation passed on x86-64 Linux using Rattle
revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
The results below distinguish checked contracts, executable tests
and assumptions about the caller and environment.

## Executable contract

`rand_range/src/lib.rt` defines the private threshold calculation
and the public `attempt_u64` operation.

For word-space size M = 2^64, input word r and bound b, the
specification rejects exactly when

    (r * b) % M < M % b

An accepted result is the mathematical quotient `(r * b) / M`.

The caller must prove that b is positive. The implementation uses
the standard library's widening product and wrapping negation.

## Independent semantic properties

`rand_range/lemmas/Arithmetic.antt` contains the arithmetic bridges
between the implementation operations and mathematical quotients,
remainders and ceiling division.

`rand_range/lemmas/Fibers.antt` proves an interval characterization
of the accepted preimages of each output.

For 0 < b < M and v < b, define

    q = M / b
    L = ceil((v * M + M % b) / b)

A word r maps to Some(v) exactly when L <= r < L + q.
The entire interval lies in the word space since L + q <= M.

## Session 2 exact counts and inverses

`rand_range/lemmas/Count.antt` defines a recursive count of the
indices r below n for which the public reduction specification
returns Some(v). Its zero and successor equations expose the
meaning of the count.

For every natural n, the checked prefix identity is

    count_at M b v n + (n - (L + q)) = n - L

Both subtractions are truncated natural subtraction. For every
positive b below M and every v below b, the full-domain identity is

    count_at M b v M = M / b

For each fixed v below b, unrank(k) = L + k and rank(r) = r - L
are inverse maps between indices k below q and words r below M
accepted as v. The proof checks both inverse laws and the bounds.

A separate recursive count includes every rejected word and all
accepted outputs below a cutoff. At cutoff zero it counts precisely
the rejections. Successive cutoffs add one accepted fiber each.
The full-domain rejection count is M % b.

`equal_fibers_u64` and `rejection_count_u64` specialize these
claims to M = 2^64. The recursive counts remain closed at that
size. A separate four-word example computes a small count directly.

The count and inverse statements refer to the same public
`specs.attempt_at` used in the executable contract. The existing
contract of `attempt_u64` is unchanged.

These theorems concern one deterministic attempt.
See [the mutation catalog](MUTATIONS.md) for separate experiments.

## Session 3 finite draws

The finite draw operations take an immutable caller-supplied word
slice. Both operations are proved total under their preconditions.

For a positive bound b, draw_below returns None exactly when every
word is rejected. This includes empty input. A result Some((v, k))
means the input has a rejected prefix of length k - 1, followed by
a word accepted as v, followed by the suffix beginning at k.
The checked bounds are v < b and 0 < k <= length of the input.

The caller may resume at words.split_at(k).1 after a success.
After None the whole slice is exhausted. Consumption describes the
logical prefix needed for a draw. The slice is never modified.

For lo < hi, draw_range uses bound hi - lo. It adds lo to a
successful value and preserves the count and exhaustion outcome.
The upper endpoint is excluded and must fit in a u64.

DrawLaws connects exhaustion to per-word rejection and translates
the session-2 one-word counts to half-open ranges. First identifies
the exact rejected prefix, accepted word and remaining suffix.

Uniformity of the returned value conditional on success, for a fixed
bound and fixed finite input length with positive success probability,
assumes uniform independent input words. This is an assumption about
the caller's source. No source distribution or probability theorem
is verified here.

## Session 4 shuffle and resumption

shuffle takes a mutable slice and a finite slice of caller-supplied words.
It returns (used, active). Start with the full length active. While
active exceeds one, each attempted word costs one. A rejection leaves
the list and active length unchanged. An accepted index j exchanges
positions active - 1 and j, then reduces active by one.

The checked exact contract covers the whole resulting list and both
counters. A separate Perm proof composes the actual slice swaps, including
on exhaustion. Zero or one active element means completion. Otherwise
all words were used. Resume on items.split_at_mut(active).0 with fresh
words, preserve the suffix and add the two used counts.

Resume.shuffle_append states composition of word batches on the full
model state. The split-slice calling pattern is tested separately.
ShuffleWitness fixes all six three-item choices and examples of retry,
partial progress and stopping before a spare word.

With independent uniform words, the equal accepted counts of session 2
give uniform indices conditional on acceptance. The standard Fisher-Yates
argument then gives a uniform permutation of positions with continued
supply, or conditional on completion with a fixed word budget when that
event has positive probability. This argument and the source assumption
are outside the checked claims.

## Session 5 linked consumer

The x86-64 Linux target `//pick:pick` links rand_range and std.
The local build checked the linked executable under the declared
contracts.

read64 specifies a little-endian word at a checked offset. The total
operation helpers specify the exact bytes appended to any prior output
for their decoded arguments, using attempt_at, first_accept, shifted
and shuffle_spec. The hex digits use the pinned std definition.
Witness fixes a byte pair and a complete accepted line.

The dispatcher and batch functions are proved total. A successful
batch result is bounded by 663552 bytes. The contracts do not specify
how the dispatcher interprets an entire frame or routes a batch.

The unconfined main and output helpers are checked for absence of
panics. They make no syscall trace, delivery, exit-status or termination
promise. An I/O operation can block or fail. Allocation failure may abort.
The protocol below describes the implementation. The differential
exercises selected valid and invalid batches without injecting I/O faults.

A batch has 1 to 4096 records of 131 bytes each. Bytes 0, 1 and 2
hold the ASCII operation, word count and argument count. Eight
little-endian u64 word slots start at byte 3 and eight argument slots
at byte 67. Both counts are at most eight. Unused slots are ignored.

| Tag | Words | Arguments | Successful line |
| --- | --- | --- | --- |
| A | One | Positive bound | A then value |
| B | Any | Positive bound | D then value and used |
| R | Any | lo and hi with lo < hi | D then value and used |
| S | Any | Items | S then used, active and all resulting items |

A rejected attempt or exhausted draw gives N. Each numeric output
field is 16 lowercase hex digits. Each line ends in LF. There are no
separators. A partial shuffle still gives S. The batch output limit
is 663552 bytes. A valid batch exits 0. Malformed input discards
pending results and gives only ERR followed by LF with status 2.
A reported I/O failure gives status 1 and can leave partial output.
The input limit is 536576 bytes. Reads retry Linux EINTR.

The differential compares complete stdout, status and empty stderr.
The table uses inverse intervals for both extreme blocks of each of
255 scaled bounds. The other probes use exact Python arithmetic and
a shuffle that repeatedly searches for the first accepted word.
The caller supplies all words. No new claim about their source is made.

## Execution evidence

`scripts/check.sh` checks the pinned toolchain, runs the Python
self-test, builds the library, test harness and pick with rechecking
enabled, and runs the Rattle tests. It compares each executable to
its verdict, checks for absent axiom lists and runs the differential
against the newly built pick executable.

`tests/oracle.py` generates reduced-width cases embedded in the
64-bit domain. Its self-test compares two Python calculations and
checks exact counts. The separate differential mode runs the same
130560 table cases plus 20 boundary positions, 13 draws, 11 shuffles
and 15 invalid batches against pick.

### Local verification

The local run used cached Bazel actions and passed all 21 Rattle
tests in one test target. Both executables matched their linked verdicts
byte for byte. Neither had a `.verdict.axioms` file or symlink.

| Verdict | SHA-256 from this run |
| --- | --- |
| rand_range_test_harness | `2aa68bf344e69659dfd185dd3737fe891ca05d65473f176c55eb9f9a3c858500` |
| pick | `4a59222271dbdca8a01352777536529ce2cfe979cedee8762e23c8eaee645afb` |

The differential passed 130604 valid requests in 33 batches and
15 invalid batches. The table accounted for 107642 acceptances and
22918 rejections. These results describe the local run only.

## Session 6 reproduction

The [workflow](.github/workflows/check.yml) checks a committed archive
inside the pinned image. A first build needs network access for Bazel
modules. See the [README](README.md#checked-consumer-and-test-evidence)
for the separate clean-build and hosted CI status.

## Limits

There is no entropy source, generator or unbounded sampling loop
in sessions 1 through 5.

The library makes no claim about the distribution, independence,
unpredictability or security of supplied words. A caller may supply
the same rejected word indefinitely.

The Python self-test also checks deterministic draw and shuffle vectors.
It does not execute the Rattle implementation.

The ordinary Rattle trust boundary applies, including AnTT, the
front end, the mathematical definitions, the machine model, the
toolchain and build machinery. See upstream
`rattle/docs/THREAT_MODEL.md`.

The project requests no additional axioms or proof exemptions.

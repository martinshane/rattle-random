# Mutation catalog

## Reading this record

This repository publishes a source snapshot. The short revision identifiers
below label local development baselines, not public Git refs. Later sessions
added checks, so the first failing diagnostic in this snapshot may differ.
The [release check](scripts/check.sh) tests the unmodified project. The fault
experiments below are separate, manual tests on disposable copies.

## Procedure

Establish a passing baseline with `bash scripts/check.sh`.
Use a disposable copy for each mutation, preserving the dependency
layout and pinned toolchain.

For sessions 1–4, run the proof-enabled library build with rechecking.

```sh
bazel build --config=recheck //rand_range:rand_range
```

Record the baseline revision, exit status, failing declaration and
first relevant diagnostic for each row. Record executable test
results separately.

Count a semantic rejection only when the diagnostic identifies a
false proof obligation introduced by the mutation. A parse error,
unresolved import, stale output, missing generated goal, resource
limit or interrupted build is inconclusive.

Coordinated controls keep the changes to the implementation and
specification while removing the checks listed in the row. G01C removes
both the rejection clause and Fibers. M13C is a separate positive
control for the Copy bound needed by M13.

No experiment may introduce an axiom or proof exemption.

## Recorded outcomes through session 4

Across the four baselines, all 18 non-control changes were rejected
by proofs. These comprise M01–M14 and G01, G2, G3 and G4. There were
zero test-only catches among the non-controls.

All five controls built. G01C, G2C, G3C and G4C subsequently failed
executable tests. Only the build result is recorded for M13C.
Session 5 adds two proof rejections (M15, G5), two test-only catches
(M16, M17) and one control (G5C) that built and then failed the table
differential. Totals through session 5: 20 proof rejections, 2 test-only
catches, 6 successful control builds, 5 controls failing tests.

## Session 1

Baseline revision `ec9e1d8`. Run 2026-12-20 in the pinned toolchain image (compiler f33002fb…), each mutation in a disposable copy with `bazel --batch build --config=recheck --jobs=4`; pristine tree hash-checked after the run (15 files OK). Five of five non-control rows rejected at a named proof location.

| ID | Change | Library status | First relevant diagnostic | Test status |
| --- | --- | --- | --- | --- |
| M01 | Remove the final remainder by bound from threshold | Rejected (rc 1) | `rand_range/proofs/Lib.antt:20:6` threshold-returns: `grind_qf`: the goal does not follow (counterexample bound = 1: `wrapping_neg` result 2^64-1 vs `2 ^ 64 % b` = 0) | Not run (build rejected) |
| M02 | Reject when lo is less than or equal to t | Rejected (rc 1) | `rand_range/src/lib.rt:28:1` goal `returns-then-lo-t-clause-exact, line 57`: result `None` ≢ `specs.attempt_at (2 ^ 64) word bound` | Not run (build rejected) |
| M03 | Return Some(lo) in the first acceptance branch | Rejected (rc 1) | `rand_range/src/lib.rt:28:1` goal `returns-then-lo-bound-clause-exact, line 52`: result `Some carrying_mul-lo.result.0` ≢ spec | Not run (build rejected) |
| M04 | Return the low product in the specification | Rejected (rc 1) | `rand_range/lemmas/Fibers.antt:19:29` (`selected`): `grind_qf` finds no proof, goal `r * b / m ≡ v` fails at m = 2, b = 1, r*b = 1, v = 0 | Not run (build rejected) |
| G01 | Change the rejection comparison in the implementation and specification together (`lo <= t`, `leb`), retaining the rejection contract and Fibers | Rejected (rc 1) | `rand_range/lemmas/Fibers.antt:20:11` (`selected`, the independent quotient/remainder restatement): `grind_qf` finds no proof, goal `attempt_at m r b ≡ Some v` fails where `leb (r * b % m) (m % b)` = true. Only this location was reported | Not run (build rejected) |
| G01C | G01 plus the `rejection` ensures removed and Fibers unwired and moved out of the tree | Build rc 0 (code still equals the mutated spec) | none | `bazel test` rc 3: all 4 session-1 tests panic (e.g. bound 3·2^62, word 3 now `None`, expected `Some(2)`) |

## Session 2

Baseline revision `7133232`. Same procedure as session 1 (disposable copies, `bazel --batch build --config=recheck --jobs=4`); pristine tree hash-checked after the run (18 files OK). M05-M08 and G2 rejected; G2C control builds.

| ID | Planned change | Expected detection | Actual result |
| --- | --- | --- | --- |
| M05 | Change the successor equation of count_at to omit the newest word | count_step or four_word_count | Rejected (rc 1): `Count.antt:57:22` count_step `refl` has type `count_at m b v (suc n) ≡ count_at m b v (suc n)`, expected `… + hit v (attempt_at m n b)` |
| M06 | Change unrank from L + k to L + k + 1 | rank_unrank or unrank_rank | Rejected (rc 1): `Count.antt:147:7` and `:150:6` (rank_unrank): `omega` goal fails, e.g. `rank m b v (unrank m b v k)` = 1 with k = 0 |
| M07 | Give None a zero contribution in included | included_zero | Rejected (rc 1): `Count.antt:176:22` included_zero: `Path ℕ 0 1`, `included 0 None ≢ reject None` |
| M08 | Count only words strictly inside the left endpoint by changing the claimed prefix formula from L to L + 1 | prefix_count | Rejected (rc 1): `Count.antt:110:10` prefix_count: types differ at `start m b v` vs `(start m b v + 1)` |
| G2 | Remap accepted output 1 to 0 in the implementation and public specification together | Count, with a concrete contradiction at four_word_count | Rejected (rc 1), only in Count: first `Count.antt:64:19` four_word_count `Path ℕ 0 2` vs `Path ℕ 0 0` (mutated count of output 1 over words 0..3 at b = 2 is 0, not 2); also conversion failures at `:109:10` (prefix_count), `:149:6` (rank_unrank), `:158:56` (unrank_rank) where the public spec no longer equals `Reduction.attempt_at`. The executable contract itself still held |
| G2C | Apply G2 without the Count module, retaining Arithmetic and Fibers | Library build should succeed | Build rc 0 (no proof failure); `bazel test` rc 3: 6 of 9 tests panic (three_quarter_bound, maximum_bound, power_of_two_bound, boundary three/seven/half_plus_one) |

### G2 coordinated remapping

The executable contract names the public `specs.attempt_at`.
The session-1 interval theorem names `specs.Reduction.attempt_at`
directly. The unmodified public name re-exports that definition.

For this experiment, replace the public export with a definition
that performs the remapping. Keep the original Reduction module,
Arithmetic and Fibers unchanged.

This distinction matters. Changing the body of Reduction itself
would already contradict the quotient characterization in
Fibers.selected. Removing Count alone would then be an ineffective
control.

The following two replacement triples apply to the original
`ec9e1d8` files and also to those files after the session-2
production edits. Each old string must occur exactly once.

```json
[
  [
    "rand_range/src/lib.rt",
    "    // The threshold is strictly below bound.",
    "    let hi = if hi == 1 { 0 } else { hi };\n    // The threshold is strictly below bound."
  ],
  [
    "rand_range/specs/Lib.antt",
    "pub from Reduction use attempt_at",
    "from RattleGenerated.Prelude use\n    None, Option, Some, cond, eqb, ltb, ℕ, ◌%◌, ◌*◌, ◌/◌\n\nabbrev pub attempt_at : (m r b : ℕ) → Option ℕ\nattempt_at m r b =\n    let p = r * b in\n    let hi = p / m in\n    cond (ltb (p % m) (m % b)) None (Some (cond (eqb hi 1) 0 hi))"
  ]
]
```

The remapping follows the existing product proof in the executable,
so that proof still describes the actual high and low product words.
Both acceptance branches subsequently return the remapped value.

The rejection decision is unchanged. The remapped output remains
below every positive bound whenever the original output was below
that bound. Equality to the newly defined public specification is
the intended executable behavior under the mutation.

At m = 4 and b = 2, the unmodified outputs are 0, 0, 1, 1.
The mutated outputs are 0, 0, 0, 0. Thus the literal count of
output 1 changes from 2 to 0.

At m = 2^64 and b = 2, the mutated count of output 1 is also zero,
while the required count is 2^63.

Record the diagnostic for `four_word_count` if available. A failure
to identify the public specification with the original interval
theorem may also occur in Count. A numerical count contradiction
provides stronger evidence than a failed conversion alone.

### G2C control

Start with the same session-2 baseline and apply the same two G2
replacements.

Omit the newly added `rand_range/lemmas/Count.antt` from the
disposable copy and remove its `pub mod Count` declaration from
`rand_range/specs/Lemmas.antt`. Leave all other production edits,
the original Arithmetic and Fibers modules, the executable contracts
and the proof module in place.

The declaration removal against the session-2 baseline is

```json
[
  [
    "rand_range/specs/Lemmas.antt",
    "pub mod Fibers\npub mod Count",
    "pub mod Fibers"
  ]
]
```

Omitting the file as well as its declaration avoids an unmounted
AnTT source being included by the Bazel glob.

Run the proof-enabled library build. A successful G2C build and a
semantic G2 failure in Count are both required to attribute this
detection to the new theorem layer.

If G2C fails in the executable proof, investigate that failure before
classifying G2. If the public replacement itself fails to elaborate,
the experiment is inconclusive.

Run the tests separately if desired. Existing exact-output tests
should detect the remapping even in the control. Test failures and
proof failures measure different properties.

## Exact boundary vectors

The following calculation reproduces all positions and expected
answers in `rand_range/src/boundary_tests.rt` using Python integers.

```python
M = 1 << 64

pairs = [
    (3, 1),
    (7, 2),
    ((1 << 63) + 1, 1),
    (3 << 62, 3 << 61),
    (M - 1, M - 3),
]

for b, v in pairs:
    q, t = divmod(M, b)
    L = (v * M + t + b - 1) // b

    print(f"bound={b:#_x} v={v:#_x} L={L:#_x} q={q:#_x}")

    for r in (L - 1, L, L + q - 1, L + q):
        assert 0 <= r < M

        hi, lo = divmod(r * b, M)
        out = None if lo < t else hi

        assert (out == v) == (L <= r < L + q)

        expected = "None" if out is None else f"Some({out:#_x})"
        print(f"  {r:#_x} -> {expected}")
```

The calculation obtains the expected answer from the full product
and rejection comparison. The interval formula supplies the probe
positions and an independent check of membership.

The two interior positions coincide whenever q = 1. The Rattle tests
evaluate that word once. There are 20 positions and 17 distinct
calls across the five selected pairs.

## Session 3

Baseline revision `6fbbd6d`. Same procedure (disposable copies, `bazel --batch build --config=recheck --jobs=4`); pristine tree hash-checked after the run (24 files OK). M09-M11 and G3 rejected; G3C control builds.

| ID | Change | Expected proof result | Actual |
| --- | --- | --- | --- |
| M09 | Charge an extra word if one remains | Success return, clause consumed | Rejected (rc 1): `draw.rt:11:1` goal `returns-in-Some-clause-consumed, line 28`: result `Some (value, charged)` ≢ `first_accept words.now bound` |
| M10 | Return the zero-based index | Clause consumed or bounds | Rejected (rc 1): `draw.rt:11:1` goal `returns-in-Some-clause-consumed, line 27`: result `Some (value, used - 1)` ≢ `first_accept words.now bound` |
| M11 | Reduce the range width by one | Positive-bound precondition at width one or exact translation | Rejected (rc 1): `draw.rt:36:1` goal `draw_below-requires, line 47`: `0 < bound` where bound = `hi - lo - 1` |
| G3 | Always charge one word on success in both code and scan | First.delayed_success or the general first-acceptance proof | Rejected (rc 1), only in First: first `First.antt:23:19` (delayed_success): `first_accept (0 ∷ 4 ∷ 2 ∷ 3 ∷ []) (3·2^62)` no longer `≡ Some (1, 3)`; also `First.antt:50:61` and `:77:9` (general first-acceptance proofs) |
| G3C | Apply G3 and exclude only First | Library builds with DrawLaws and executable contracts intact | Build rc 0 (no proof failure); `bazel test` rc 3: draw_tests last_word, first_and_suffix, high_endpoints panic. Control method: `pub mod First` removed and `lemmas/First.antt` moved out of the tree (not the BUILD glob edit above, whose `specs` attribute was not verified) |

Apply each experiment independently to the session-3 baseline. For
G3C apply G3, remove the module declaration using the G3C edit and
move `rand_range/lemmas/First.antt` outside the disposable workspace.
The recorded run used no BUILD change.

```json
{"M09":[["rand_range/src/draw.rt","return Some((value, used));","let charged = if used < words.len() { used + 1 } else { used };\n            return Some((value, charged));"]],"M10":[["rand_range/src/draw.rt","return Some((value, used));","return Some((value, used - 1));"]],"M11":[["rand_range/src/draw.rt","let width = hi - lo;","let width = hi - lo - 1;"]],"G3":[["rand_range/src/draw.rt","return Some((value, used));","return Some((value, 1));"],["rand_range/specs/Draw.antt","choose (Some v) used _ = Some (v, used)","choose (Some v) _ _ = Some (v, 1)"]],"G3C":[["rand_range/specs/Lemmas.antt","pub mod DrawLaws\npub mod First","pub mod DrawLaws"]]}
```

On [0, 4, 2, 3] at bound 3 * 2^62, the correct answer is (1, 3). M09 reports (1, 4) within the length bound, M10 reports (1, 2), and G3 reports (1, 1) even though the first word was rejected. G3 preserves the value, rejection decision and basic count bounds. Keep the independent witness and the prefix decomposition fixed for G3.

Require a semantic failure in First and a successful G3C proof-enabled library build before crediting G3. The control excludes the file from the Bazel inputs as well as removing its module declaration. Run tests separately.

## Session 4

Baseline revision `995e6db`. Same procedure; pristine tree hash-checked after the run (30 files OK). M12, M13 (with passing M13C), M14 and G4 rejected; G4C control builds.

| ID | Change | Expected check | Actual |
| --- | --- | --- | --- |
| M12 (M5) | Draw below active - 1 | advance accepted return, exact | Rejected (rc 1): `fisher_yates.rt:19:1` goals `returns-in-Some-clause-exact, line 32` and `returns-clause-exact, line 34` (result ≢ `step items.old active word`) |
| M13C | Restrict advance and shuffle to Copy | Library and tests pass | Positive control: library build rc 0 |
| M13 (M6) | Duplicate instead of swapping | advance accepted return, permutation and/or exact | Rejected (rc 1) on top of the passing M13C: `fisher_yates.rt:19:1` goals `returns-in-Some-clause-exact, line 33` and `returns-in-Some-clause-permutation, line 33` (`Perm items.new items.old`) |
| M14 | Charge the first unused word | shuffle early return, exact | Rejected (rc 1): `fisher_yates.rt:42:1` goal `returns-then-active-le1-clause-exact, line 61` (result `(used + 1, active)` ≢ `shuffle_spec`) |
| G4 | Make every exchange a self-swap in code and model | ShuffleWitness.partners_00 | Rejected (rc 1), only in ShuffleWitness: five of six partner checks failed (lines 19, 22, 25, 28 and 31). The first expected `shuffle_spec three (1 ∷ 0 ∷ [])` to give `(20 ∷ 30 ∷ 10 ∷ [], 2, 1)`. Three more checks failed at lines 38, 45 and 49. Code still met the mutated spec and Perm |
| G4C | Apply G4 and exclude only ShuffleWitness | Library passes with permutation and Resume intact | Build rc 0 (ShuffleWitness moved out + unwired); `bazel test` rc 3: shuffle_tests two_items, three_items, duplicates, pause_and_resume panic |

Start each experiment from the passing session-4 baseline. Apply M13C before M13 to make indexed copying legal. Require a passing M13C and a semantic failure for M13. A type error or stale proof name does not count. On [1, 2] with [0], M13 gives [1, 1]. M14 on [0, 99] for the same input reports two words used while staying within the length bound.

```json
{"M12":[["rand_range/src/fisher_yates.rt","attempt_u64(word, active as u64)","attempt_u64(word, (active - 1) as u64)"]],"M13C":[["rand_range/src/fisher_yates.rt","fn advance<T>(","fn advance<T: Copy>("],["rand_range/src/fisher_yates.rt","pub fn shuffle<T>(","pub fn shuffle<T: Copy>("]],"M13":[["rand_range/src/fisher_yates.rt","exchange(items, last, j);","let duplicate = items[j];\n        items[last] = duplicate;"]],"M14":[["rand_range/src/fisher_yates.rt","return (used, active);","return (used + 1, active);"]],"G4":[["rand_range/src/fisher_yates.rt","exchange(items, last, j);","exchange(items, j, j);"],["rand_range/specs/Shuffle.antt","exchanged xs (active - 1) j","exchanged xs j j"]],"G4C":[["rand_range/specs/Lemmas.antt","pub mod Resume\npub mod ShuffleWitness","pub mod Resume"]]}
```

For G4 keep the witness fixed. With [10, 20, 30] and [1, 0] it demands [20, 30, 10] and (2, 1). G4 preserves progress and permutation but leaves the input unchanged. For G4C apply G4, move rand_range/lemmas/ShuffleWitness.antt outside the workspace in the disposable copy and apply the G4C edit. Require the proof-enabled library to pass before crediting G4. Run tests separately.

**G4 diagnostic clarification.** Five of the six partner witnesses
failed. `partners_21` already expects the identity order. The other
failures were `retry_and_stop`, `partial_progress` and
`retry_between_swaps`. This is one rejected mutation.

## Session 5

Baseline revision `f395956`. Record the build status and first relevant
diagnostic or mismatch for each experiment.

| ID | Change | Expected check | Actual |
| --- | --- | --- | --- |
| M15 | Change accepted attempt tag from A to V | Proof rejects attempt_line successful return | Rejected (rc 1): `attempt_line` has goals that its tactic doesn't prove, pick/src/main.rt:88:1, goal returns-in-Some line 96 |
| M16 | Shorten the error line to E | Build passes, invalid input differential fails | Test catch, not a proof rejection: build rc 0; invalid-input differential fails at batch 0 (reply `E`) |
| M17 | Read the second word slot for A | Build passes, table differential fails | Test catch, not a proof rejection: build rc 0; table differential fails at row 0, expected `A0000000000000000`, got `A00ffffffffffffff` |
| G5 | Reverse the two hex digits in both code and pair spec | Witness.nibble_order rejects | Rejected (rc 1) only at pick/specs/Witness.antt:7:16: expected `pair 175 ≡ 97 ∷ 102 ∷ []` (af), found `102 ∷ 97` (fa) |
| G5C | Apply G5 and exclude only Witness | Build passes, table differential fails | Control: build rc 0 with Witness removed; table differential fails at row 384, expected `A0000000000000001`, got `A0000000000000010` |

```json
{"M15":[["pick/src/main.rt","out.push(b'A');","out.push(b'V');"]],"M16":[["pick/src/main.rt","send(b\"ERR\\n\", 2)","send(b\"E\\n\", 2)"]],"M17":[["pick/src/main.rt","attempt_line(out, read64(raw, 3), bound)","attempt_line(out, read64(raw, 11), bound)"]],"G5":[["pick/src/main.rt","[digit(byte / 16), digit(byte % 16)]","[digit(byte % 16), digit(byte / 16)]"],["pick/specs/Lib.antt","[ hex_digit (byte / 16), hex_digit (byte % 16) ]","[ hex_digit (byte % 16), hex_digit (byte / 16) ]"]],"G5C":[["pick/specs/Lib.antt","pub mod Witness",""]]}
```

For G5C apply both G5 edits, move pick/specs/Witness.antt outside the disposable workspace and apply the G5C edit. Keep the upstream digit definition and Python expectations fixed. Byte 175 must encode as af. G5 encodes fa. Require a semantic witness failure and a successful control build.

Build //pick:pick with rechecking for each experiment. Run the differential only after that build succeeds and the verdict checks pass. Classify M16 or M17 as a test-only catch if its build and verdict checks pass and the differential detects the change. M17 still reads a complete in-bounds word, but the unused slot in the fixture contains the largest u64. Record no proof credit for a test failure or a stale binary.

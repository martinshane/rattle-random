#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

test "$(uname -m)" = x86_64
test "$(cat /opt/rattle-revision)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
test "${RATTLE_HOME:-}" = /opt/rattle/rattle
test ../rattle/rattle -ef "$RATTLE_HOME"
test -x "$RATTLE_HOME/build/rattle"
test "$(bazel --version)" = "bazel 9.3.1"

echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  $RATTLE_HOME/build/rattle" | sha256sum -c -

flags=(--config=recheck --jobs=4 --remote_download_outputs=all)
if [[ -d /opt/vendor ]]; then
    flags+=(--vendor_dir=/opt/vendor)
fi

python3 -IB tests/oracle.py self-test

bazel --batch build "${flags[@]}" \
    //rand_range:rand_range //rand_range:rand_range_test_harness //pick:pick
bazel --batch test "${flags[@]}" --nocache_test_results \
    //rand_range:rand_range_test

check_verdict() {
    local exe="$1"
    test -x "$exe"
    test -s "$exe.verdict"
    cmp "$exe" "$exe.verdict"
    test ! -e "$exe.verdict.axioms"
    test ! -L "$exe.verdict.axioms"
    sha256sum "$exe.verdict"
}

check_verdict bazel-bin/rand_range/rand_range_test_harness
check_verdict bazel-bin/pick/pick
python3 -IB tests/oracle.py differential bazel-bin/pick/pick
echo "rand_range session 5 checks passed"

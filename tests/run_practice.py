#!/usr/bin/env python3
"""Practice runner: grade main.py on the kit's 13 public examples.

For each case it stages the input the way grading does (a temp input
dir + temp output dir), runs main.py exactly as the harness does
(python3 main.py <in> <out>), then scores the answer with the kit's
own reference checker:

    node <kit>/examples/reference/checker/pack/main.ts <input> <reference> <answer>

Prints the per-case DCG score and pass/fail at the case's bar (0.4 for
the practice snapshots, 1.0 for ex1), plus the total.

Usage: python3 tests/run_practice.py [kit-dir]
The kit dir defaults to the unpacked competition kit used for this
entry (kit98).
"""

import json
import math
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.dirname(HERE)
MAIN_PY = os.path.join(ENTRY, "main.py")
KIT98 = os.path.join(
    os.path.dirname(os.path.dirname(ENTRY)),
    "makefun-roblox-radar-20261204", "kit98",
    "u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit",
)
CASE_IDS = ["ex1"] + ["p%02d" % n for n in range(1, 13)]


def dcg_score(picks, breakouts):
    """The kit checker's DCG formula, reimplemented for display."""
    if not breakouts:
        return 1.0 if not picks else 0.0
    earned = sum(1.0 / math.log2(i + 2) for i, gid in enumerate(picks)
                 if gid in breakouts)
    denom = sum(1.0 / math.log2(i + 2)
                for i in range(max(len(picks), min(len(breakouts), 10))))
    return earned / denom if denom else 0.0


def grade_one(kit, case_id):
    """Run main.py on one case and score it. Returns a result tuple."""
    src = os.path.join(kit, "examples", "input", case_id + ".in")
    ref_path = os.path.join(kit, "examples", "reference", case_id + ".out")
    with open(ref_path, "r", encoding="utf-8") as handle:
        reference = json.load(handle)
    breakouts = reference.get("breakouts") or reference.get("ranked", [])
    bar = 1.0 if case_id == "ex1" else reference.get("pass_at", 0.4)
    with tempfile.TemporaryDirectory() as tmp:
        answer_path = os.path.join(tmp, case_id + ".out")
        started = time.monotonic()
        run = subprocess.run(
            [sys.executable, MAIN_PY, src, answer_path],
            capture_output=True, text=True, timeout=30,
        )
        elapsed = time.monotonic() - started
        if run.returncode != 0:
            return (case_id, None, bar, len(breakouts),
                    "main.py exited %d: %s" % (
                        run.returncode, run.stderr.strip()[:200]), elapsed)
        with open(answer_path, "r", encoding="utf-8") as handle:
            answer = json.load(handle)
        picks = answer.get("ranked", answer) if isinstance(answer, dict) else answer
        checker = os.path.join(kit, "examples", "reference", "checker",
                               "pack", "main.ts")
        checked = subprocess.run(
            ["node", checker, src, ref_path, answer_path],
            capture_output=True, text=True, timeout=30,
        )
        note = checked.stdout.strip().splitlines()[-1] if checked.stdout.strip() else ""
    return (case_id, dcg_score(picks, set(breakouts)), bar,
            len(breakouts), note, elapsed)


def main():
    kit = sys.argv[1] if len(sys.argv) > 1 else KIT98
    print("kit: %s" % kit)
    total = 0.0
    passed = 0
    for case_id in CASE_IDS:
        cid, score, bar, n_break, note, elapsed = grade_one(kit, case_id)
        if score is None:
            print("%s: ERROR %s" % (cid, note))
            continue
        ok = score >= bar
        passed += ok
        total += score
        print("%s: score=%.3f bar=%.1f breakouts=%d %.2fs %s  [%s]" % (
            cid, score, bar, n_break, elapsed,
            "PASS" if ok else "FAIL", note))
    print("total DCG=%.3f  passes=%d/%d" % (total, passed, len(CASE_IDS)))
    return 0 if passed == len(CASE_IDS) else 1


if __name__ == "__main__":
    sys.exit(main())

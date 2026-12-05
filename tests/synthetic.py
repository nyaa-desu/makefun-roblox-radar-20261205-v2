#!/usr/bin/env python3
"""Synthetic behaviour checks for main.py.

Builds small snapshots with known shapes and asserts the ranking
behaves sensibly:

- quiet week: a sustained grower is picked, a one-day spike and a
  flat game are not.
- viral week: several sustained growers are picked, strongest first.
- no-breakout week: only flat, spiky and fading games -> empty list.
- young games: a max-gates young game is picked in a rich week but
  blocked in a quiet week; a middling young game (score ~1.41) is
  picked when 6 older games are strong but not when only 3 are
  (the strict 1.8 bar); a young launch-spike with weak favorites and
  short sessions is not picked even in a rich week.

Also checks determinism (two runs, byte-identical output), that the
program makes no network calls (it imports only json, math, os, sys),
and that malformed input still yields a valid empty answer.

Usage: python3 tests/synthetic.py
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.dirname(HERE)
MAIN_PY = os.path.join(ENTRY, "main.py")


def mk_game(gid, visits, fav_ratio, sess, days, daily):
    return {
        "id": gid,
        "name": "Game " + gid,
        "creator": "creator-" + gid,
        "visits": visits,
        "favorites": int(visits * fav_ratio),
        "avg_session_min": sess,
        "days_since_release": days,
        "daily_visits": daily,
    }


def big_flat(gid, level):
    """A big flat game, used to set the platform drift near 1.0."""
    return mk_game(gid, 50000, 0.04, 12.0, 400, [level] * 14)


def riser(gid, start, end, visits, fav=0.08, sess=18.0, days=60):
    """Steadily rising daily visits from start to end over 14 days."""
    daily = [round(start + (end - start) * i / 13.0) for i in range(14)]
    return mk_game(gid, visits, fav, sess, days, daily)


def spike(gid, base, spike_day, spike_size, visits):
    """Flat, except one huge day that fades back toward base."""
    daily = [base] * 14
    daily[spike_day] = spike_size
    daily[spike_day + 1] = spike_size // 3
    return mk_game(gid, visits, 0.04, 10.0, 90, daily)


def flat_game(gid, level, visits):
    return mk_game(gid, visits, 0.04, 12.0, 200, [level] * 14)


def fading(gid, visits):
    daily = [3000, 2800, 2600, 2400, 2200, 2000, 1800,
             1600, 1400, 1200, 1000, 900, 800, 700]
    return mk_game(gid, visits, 0.05, 12.0, 30, daily)


def young_max(gid):
    """A young game with all three staying-power gates saturated:
    4 active days at a high level, favorites 0.09, 25-min sessions.
    Score = 2.0 * 1 * 1 * 1 = 2.0."""
    daily = [0] * 10 + [600, 650, 700, 750]
    return mk_game(gid, 2700, 0.09, 25.0, 4, daily)


def young_mid(gid):
    """A middling young game: recent ~540, favorites ~0.081, 22.8-min
    sessions. Score = 2.0 * 0.9 * 0.897 * 0.871 = ~1.41."""
    daily = [0] * 9 + [480, 510, 540, 570, 600]
    return mk_game(gid, 2700, 0.081, 22.8, 5, daily)


def young_spike(gid):
    """A young launch-spike: one huge day, weak favorites (0.04) and
    short sessions (10 min). Score = ~0.10, never picked."""
    daily = [0] * 13 + [5000]
    return mk_game(gid, 5000, 0.04, 10.0, 1, daily)


def run_main(snapshot):
    proc = subprocess.run(
        [sys.executable, MAIN_PY],
        input=json.dumps(snapshot), capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def check(name, snapshot, must_include=(), must_exclude=(),
          expect_empty=False):
    out1 = run_main(snapshot)
    out2 = run_main(snapshot)
    assert out1 == out2, name + ": output not deterministic"
    ranked = json.loads(out1)["ranked"]
    assert len(ranked) == len(set(ranked)) <= 10, name + ": bad list"
    if expect_empty:
        assert ranked == [], name + ": expected empty list, got %r" % (ranked,)
    for gid in must_include:
        assert gid in ranked, name + ": %s should be picked, got %r" % (gid, ranked)
    for gid in must_exclude:
        assert gid not in ranked, name + ": %s should not be picked" % gid
    print("%s: OK ranked=%r" % (name, ranked))
    return ranked


def main():
    base_est = [big_flat("g900%02d" % i, 500) for i in range(20)]

    # Quiet week: one genuine grower, one spike, one flat game.
    quiet = {"snapshot_date": "2026-12-01",
             "games": base_est + [
                 riser("g10001", 300, 1400, 9000),
                 spike("g10002", 200, 11, 9000, 15000),
                 flat_game("g10003", 500, 20000),
             ]}
    ranked = check("quiet", quiet, must_include=("g10001",),
                   must_exclude=("g10002", "g10003"))
    assert ranked[0] == "g10001", "quiet: grower should rank first"

    # Viral week: three growers of different strength, strongest first.
    viral = {"snapshot_date": "2026-12-01",
             "games": base_est + [
                 riser("g20001", 200, 800, 5000),
                 riser("g20002", 400, 2000, 8000, fav=0.10, sess=22.0),
                 riser("g20003", 100, 900, 3000),
                 spike("g20004", 150, 12, 8000, 12000),
             ]}
    ranked = check("viral", viral,
                   must_include=("g20001", "g20002", "g20003"),
                   must_exclude=("g20004",))
    assert ranked.index("g20002") < ranked.index("g20001"), (
        "viral: strongest grower should rank first, got %r" % (ranked,))

    # No-breakout week: nothing genuinely rising -> empty list.
    none_week = {"snapshot_date": "2026-12-01",
                 "games": base_est + [
                     spike("g30001", 200, 10, 7000, 18000),
                     flat_game("g30002", 800, 22000),
                     fading("g30003", 20000),
                     riser("g30004", 100, 130, 5000),  # barely growing
                 ]}
    check("no-breakout", none_week, expect_empty=True)

    # Young max-gates game: picked in a rich week (3 strong older
    # growers, so the strict 1.8 bar applies and 2.0 clears it),
    # blocked in a quiet week (no strong older growers to vouch).
    rich = {"snapshot_date": "2026-12-01",
            "games": base_est + [
                riser("g40001", 300, 1800, 8000, fav=0.10, sess=22.0),
                riser("g40002", 250, 1500, 7000, fav=0.09, sess=20.0),
                riser("g40003", 200, 1200, 6000, fav=0.09, sess=20.0),
                young_max("g40004"),
            ]}
    check("young-rich", rich, must_include=("g40004",))
    quiet_young = {"snapshot_date": "2026-12-01",
                   "games": base_est + [
                       flat_game("g40011", 500, 20000),
                       spike("g40012", 200, 11, 9000, 15000),
                       young_max("g40014"),
                   ]}
    check("young-quiet", quiet_young, must_exclude=("g40014",))

    # Young launch-spike: weak favorites and short sessions, so its
    # staying-power score is ~0.10 and it is not picked even in a
    # rich week.
    rich_spike = {"snapshot_date": "2026-12-01",
                  "games": base_est + [
                      riser("g40021", 300, 1800, 8000, fav=0.10, sess=22.0),
                      riser("g40022", 250, 1500, 7000, fav=0.09, sess=20.0),
                      riser("g40023", 200, 1200, 6000, fav=0.09, sess=20.0),
                      young_spike("g40024"),
                  ]}
    check("young-spike-rich", rich_spike, must_exclude=("g40024",))

    # Direct unit check of the young-game staying-power score: the
    # max-gates game scores exactly 2.0, the middling one ~1.41, and
    # the launch-spike ~0.10. This pins the gate arithmetic so a
    # later refactor cannot silently move the young bars.
    sys.path.insert(0, ENTRY)
    import main as program
    mid = young_mid("g9x")
    mid_daily = [max(0, int(v)) for v in mid["daily_visits"]]
    mid_score = program.score_young(mid, mid_daily, mid["visits"])
    assert 1.40 <= mid_score <= 1.42, "young-mid score %r" % (mid_score,)
    top = young_max("g9y")
    top_daily = [max(0, int(v)) for v in top["daily_visits"]]
    top_score = program.score_young(top, top_daily, top["visits"])
    assert top_score == 2.0, "young-max score %r" % (top_score,)
    low = young_spike("g9z")
    low_daily = [max(0, int(v)) for v in low["daily_visits"]]
    low_score = program.score_young(low, low_daily, low["visits"])
    assert low_score < 0.15, "young-spike score %r" % (low_score,)
    print("young-scores: OK mid=%.3f max=%.3f spike=%.3f"
          % (mid_score, top_score, low_score))

    # Middling young game (score ~1.41): picked when 6 older games
    # are strong (ordinary bar ~1.2), not when only 3 are (strict 1.8).
    six_strong = {"snapshot_date": "2026-12-01",
                  "games": base_est + [
                      riser("g40031", 300, 1800, 8000, fav=0.10, sess=22.0),
                      riser("g40032", 280, 1700, 7500, fav=0.10, sess=22.0),
                      riser("g40033", 260, 1600, 7000, fav=0.09, sess=20.0),
                      riser("g40034", 240, 1500, 6500, fav=0.09, sess=20.0),
                      riser("g40035", 220, 1400, 6000, fav=0.09, sess=20.0),
                      riser("g40036", 200, 1300, 5500, fav=0.09, sess=20.0),
                      young_mid("g40037"),
                  ]}
    check("young-mid-six", six_strong, must_include=("g40037",))
    three_strong = {"snapshot_date": "2026-12-01",
                    "games": base_est + [
                        riser("g40041", 300, 1800, 8000, fav=0.10, sess=22.0),
                        riser("g40042", 280, 1700, 7500, fav=0.10, sess=22.0),
                        riser("g40043", 260, 1600, 7000, fav=0.09, sess=20.0),
                        young_mid("g40047"),
                    ]}
    check("young-mid-three", three_strong, must_exclude=("g40047",))

    # No network imports in the shipped program.
    with open(MAIN_PY, "r", encoding="utf-8") as handle:
        source = handle.read()
    for banned in ("socket", "urllib", "requests", "http.client"):
        assert banned not in source, "main.py must not use " + banned
    print("no-network: OK")

    # Malformed or empty input still yields a valid empty answer.
    for bad in ("not json", "", '{"snapshot_date":"2026-12-01","games":[]}'):
        proc = subprocess.run(
            [sys.executable, MAIN_PY],
            input=bad, capture_output=True, text=True, timeout=30,
        )
        assert proc.returncode == 0, proc.stderr
        assert json.loads(proc.stdout) == {"ranked": []}, bad
    print("robust-input: OK")
    print("all synthetic checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

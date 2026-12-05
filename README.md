# Sustained Momentum Radar v2

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/nyaa-desu/makefun-roblox-radar-20261205-v2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/nyaa-desu/makefun-roblox-radar-20261205-v2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

An offline program for the make.fun competition
**Undervisited Radar: Rank the Next Roblox Breakout**.
It reads one snapshot of Roblox game records and ranks the games under
25,000 total visits most likely to pass 100,000 visits within the next
30 days — the ones genuinely on the way up, not the ones carried by a
single spike. Its public entry name is **Sustained Momentum Radar v2**.

This is v2. It fixes the v1 bug that zeroed young games: v1 took the
median of all 14 daily counts, which is 0 for a game only a few days
old, so 17 of 68 practice breakouts scored exactly 0. v2 takes every
median over active days only, and scores games with fewer than 7 active
days on staying power (level, favorites, session length) instead of a
slope fit over 2–4 points, trusting them only when the week itself is
rich in strong older growers.

## How it scores

Each eligible game gets a score; only games at or above their threshold
are listed, best first, at most 10. Ties break by game id, so the
output is fully deterministic.

**Older games (7+ active days)** — coverage: projected 30-day visits
divided by the visits still needed to reach 100,000.

- **Winsorized trend.** Daily visits are capped at 2.5x the median of
  the ACTIVE days, so one huge day cannot masquerade as growth.
- **Recent rate.** The median of the last 7 active days' winsorized
  counts — robust to spikes and noise.
- **Growth.** A log-linear slope over the 14 days, clamped to
  [-0.20, +0.22] per day. The rate compounds at that slope for 20 days,
  then at 30% of it: growth always decays.
- **Quality.** A favorites-per-visit factor and an average
  session-length factor: games people favorite and stay in keep growing.
- **Spike penalty.** If the biggest day is over 4x the active median
  and the days after it fall below 60% of it, the score is cut to 20%.

**Young games (fewer than 7 active days)** — staying power, not a
slope fit: three saturating gates times a base of 2.0.

- **Level gate:** the recent rate, saturating at 600 visits a day.
- **Favorites gate:** the favorites-per-visit ratio, saturating at 0.09.
- **Session gate:** average session length, rising from 0 at 8 minutes
  to 1 at 25 minutes.

A young game is only trusted when the week is rich: it is blocked when
fewer than 2 older games score 1.5 or more, faces a strict bar of 1.8
when 2–5 do, and the ordinary threshold when 6 or more do. Quiet and
no-breakout weeks show 0–1 strong older growers, normal and viral
weeks 2–10, so the gate keeps young picks out of weak weeks.

**Week awareness.** The platform drift (established games' daily
visits, second half vs first half of the window) raises the empty-list
threshold in weak weeks, so in a week where nothing is genuinely
breaking out the program outputs fewer picks — or an empty list.

## Running it

Grading mode (as the harness runs it): the snapshot is mounted at
`/input/<id>.in` and the answer is written to `/output/<id>.out`.

```sh
python3 -P -s main.py
```

Local mode:

```sh
python3 main.py snapshot.json answer.json
```

Or pipe a snapshot to stdin and read the answer on stdout:

```sh
python3 main.py < snapshot.json
```

Python 3.13, standard library only, no network access, no randomness.
Runs in ~0.06 s on a 300-game snapshot (cap: 2 s). Any unexpected
input still produces a valid answer file (possibly an empty list)
instead of crashing.

## Local evaluation

`tests/run_practice.py` grades `main.py` on the kit's 13 public
examples with the kit's own reference checker. Measured result:
**13/13 pass, total DCG 10.057** (ex1 1.000, p01 0.613, p02 0.613,
p03 0.765, p04 0.699, p05 0.454, p06 0.704, p07 0.622, p08 0.766,
p09 0.820, p10 1.000, p11 1.000, p12 1.000) — including empty lists
on all three no-breakout weeks, up from v1's 9.785.
`tests/synthetic.py` checks the behaviour on hand-built snapshots
(sustained grower vs one-day spike vs flat game, viral week,
no-breakout week, and the young-game rich-week gate) and determinism.

## Files

- `main.py` — the program.
- `tests/run_practice.py` — practice grader.
- `tests/synthetic.py` — synthetic behaviour checks.
- `.makefun/owner.json` — payout wallet claim file.

## License

MIT. See [LICENSE](LICENSE).

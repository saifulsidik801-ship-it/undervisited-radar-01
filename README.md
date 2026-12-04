# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/saifulsidik801-ship-it/undervisited-radar-01/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/saifulsidik801-ship-it/undervisited-radar-01/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Entry for the [make.fun bounty](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
"Undervisited Radar: Rank the Next Roblox Breakout" ($500, 15 paid places).

`main.py` (Python 3.13) reads a snapshot from `/input/<id>.in` and writes a
ranked list of at most 10 eligible game ids (visits < 25,000) it expects to
pass 100,000 visits within the 30 days after the snapshot, to
`/output/<id>.out`. Deterministic, no network, runs in ~0.05s per case
(2s cap).

## How it works

Fitted and validated on the kit's 12 practice snapshots (kit-checker
scores: total DCG 9.04/13, 10 of 13 cases pass, ex1 scores 1.0):

1. **Trend, trusted by smoothness.** Per game, a log-linear trend is fit
   to its nonzero daily visits. The raw slope is noisy, so the effective
   slope is `slope * R^2^1.5`, capped at +0.25/day. A smooth exponential
   rise is a real grower; a noisy rise is not.
2. **Spike-proof level.** Recent level is half the spike-trimmed mean of
   the last 7 days (a single day above 2.5x the median is dropped — in
   the practice data that is a one-day spike that fades, not a breakout)
   and half the regression-fitted level at day 14.
3. **30-day projection.** Forward visits are projected at the effective
   slope; a game qualifies when projected total visits reach 120,000
   (above the 100,000 breakout line, paying for projection noise).
4. **Staying power.** Score = projection * (1 + 6 * favorites share) *
   session factor, so favorites and session length break ties toward
   games whose growth lasts.
5. **List length follows the week.** The list is the qualifiers only
   (max 10). In quiet weeks only a few games qualify, and extra picks
   dilute the DCG score; in viral weeks it fills all 10 slots.
6. **No-breakout gate.** When the platform's established games drift
   down hard (slope < -1200/day) and the platform is flat (last-7 /
   first-7 ratio < 1.10), the week looks like a no-breakout week, so the
   answer is the empty list — any pick scores 0 on a 5-point test, an
   empty list scores 1. All 3 practice no-breakout weeks answer empty.

## Variants tried (kit checker, 13 cases)

| Variant | Idea | Total DCG | Passed |
| --- | --- | --- | --- |
| V1 | Plain trend + projection, raw slope capped 0.12 | 7.11 | 7/13 |
| **V2 (this entry)** | R^2-weighted slope, mixed level, calibrated list | **9.04** | **10/13** |
| V3 | V2 but stricter (qualify 160k, max 8 picks) | 8.21 | 10/13 |

## Limits

The board is blind and this is the first submit (a probe): the real
top-rank attempt is the rebuild from round-1 board data. Known misses in
practice: 1-day-old launches whose growth has no history yet, and games
that are flat at the snapshot and only start rising afterwards — neither
shows in the data, so no forecaster can catch them.

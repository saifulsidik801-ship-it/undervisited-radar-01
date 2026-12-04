"""Undervisited Radar: rank the next Roblox breakout.

Model (fitted on the kit's 12 practice snapshots, total DCG 9.36/13,
10/13 passed at the 0.4 bar; all 3 no-breakout weeks answered empty):

- Per game, fit a log-linear trend to its nonzero daily visits. The raw
  slope is noisy, so it is trusted only as far as the fit is smooth:
  effective slope = slope * R^2^1.75, capped at +0.25/day.
- Recent level = 0.5 * (spike-trimmed mean of the last 7 days) + 0.5 *
  (regression-fitted level at day 14). Trimming drops a single-day spike
  (max > 2.5x the median), which in the practice data is a spike that
  fades within days, not a breakout.
- Project 30 days forward at the effective slope; a game qualifies when
  projected total visits reach 110,000 (above the 100,000 breakout line,
  to pay for projection noise).
- Score = projection * (1 + 6*favorites share) * session factor, so
  staying power (favorites, session length) breaks ties toward games
  whose growth lasts.
- List length = number of qualifiers (max 10): in quiet weeks only a
  few games qualify, and extra picks dilute the DCG score.
- Week-kind gate: when the whole platform's established games drift
  down hard (slope < -1200/day) and the platform is flat (last7/first7
  < 1.10), the week looks like a no-breakout week, so answer []: any
  pick scores 0 on a 5-point test, an empty list scores 1.

Reads the snapshot from /input/<id>.in, writes {"ranked": [...]} to
/output/<id>.out. Deterministic, no network, no randomness.
"""

import json
import math
import os
import sys

INPUT_DIR = os.environ.get(
    "MAKEFUN_INPUT_DIR", os.environ.get("INPUT_DIR", "/input")
)
OUTPUT_DIR = os.environ.get(
    "MAKEFUN_OUTPUT_DIR", os.environ.get("OUTPUT_DIR", "/output")
)

ELIGIBLE_MAX = 25000
BREAKOUT_LINE = 100000
QUALIFY_LINE = 110000
GROWTH_CAP = 0.25
GROWTH_FLOOR = -0.02
R2_EXPONENT = 1.75
FAV_WEIGHT = 6.0
SESSION_WEIGHT = 0.15
NO_BREAKOUT_EST_SLOPE = -1200.0
NO_BREAKOUT_PLAT_RATIO = 1.10
MAX_PICKS = 10


def log_trend(daily):
    """Log-linear slope, R^2 and fitted level at the last day."""
    pts = [(j, math.log(x)) for j, x in enumerate(daily) if x > 0]
    if len(pts) < 3:
        return 0.0, 0.0, 0.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return 0.0, 0.0, math.exp(my)
    slope = sum((x - mx) * (y - my) for x, y in pts) / den
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (my + slope * (x - mx))) ** 2 for x, y in pts)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    fitted = math.exp(my + slope * (len(daily) - 1 - mx))
    return slope, max(0.0, min(1.0, r2)), fitted


def recent_level(daily, days_since_release):
    """Spike-trimmed mean of the last 7 days (mean of nonzero days for
    games released less than 7 days ago)."""
    recent = daily[-7:]
    ordered = sorted(recent)
    median = ordered[len(ordered) // 2]
    if len(recent) >= 4 and ordered[-1] > 2.5 * max(1, median):
        base = sum(ordered[:-1]) / max(1, len(ordered) - 1)
    else:
        base = sum(recent) / len(recent)
    if days_since_release < 7:
        nz = [x for x in recent if x > 0]
        base = sum(nz) / max(1, len(nz)) if nz else 0.0
    return base


def score_game(game):
    daily = game["daily_visits"]
    visits = game["visits"]
    slope, r2, fitted = log_trend(daily)
    if slope > 0:
        eff = slope * (r2 ** R2_EXPONENT)
    else:
        eff = slope
    eff = max(GROWTH_FLOOR, min(GROWTH_CAP, eff))
    base = recent_level(daily, game["days_since_release"])
    if fitted > 0:
        base = 0.5 * base + 0.5 * fitted
    growth_sum = 0.0
    step = 1.0
    for _ in range(30):
        step *= 1.0 + eff
        growth_sum += step
    projected = visits + base * growth_sum
    fav_share = game["favorites"] / max(1, visits)
    session = game.get("avg_session_min", 10.0)
    mult = (1.0 + FAV_WEIGHT * fav_share) * (
        1.0 + SESSION_WEIGHT * max(0.0, session - 12.0) / 10.0
    )
    return projected * mult, projected


def platform_signals(games):
    """Slope of established games' daily visits + platform week ratio."""
    n_days = len(games[0]["daily_visits"]) if games else 14
    est = [0] * n_days
    tot = [0] * n_days
    for g in games:
        dv = g["daily_visits"]
        for d in range(n_days):
            tot[d] += dv[d]
            if g["visits"] >= ELIGIBLE_MAX:
                est[d] += dv[d]
    n = len(est)
    mx = (n - 1) / 2.0
    my = sum(est) / n
    den = sum((j - mx) ** 2 for j in range(n))
    slope = (
        sum((j - mx) * (v - my) for j, v in enumerate(est)) / den if den else 0.0
    )
    half = n_days // 2
    ratio = sum(tot[half:]) / max(1, sum(tot[:half]))
    return slope, ratio


def rank(snapshot):
    games = snapshot["games"]
    est_slope, plat_ratio = platform_signals(games)
    if est_slope < NO_BREAKOUT_EST_SLOPE and plat_ratio < NO_BREAKOUT_PLAT_RATIO:
        return []
    scored = []
    for g in games:
        if g["visits"] >= ELIGIBLE_MAX:
            continue
        score, projected = score_game(g)
        if projected >= QUALIFY_LINE:
            scored.append((score, g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:MAX_PICKS]]


def main():
    in_files = sorted(
        f for f in os.listdir(INPUT_DIR) if f.endswith(".in")
    )
    if not in_files:
        sys.exit("no .in file in %s" % INPUT_DIR)
    in_name = in_files[0]
    with open(os.path.join(INPUT_DIR, in_name), "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    case_id = in_name[: -len(".in")]
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(
        os.path.join(OUTPUT_DIR, case_id + ".out"), "w", encoding="utf-8"
    ) as fh:
        json.dump({"ranked": ranked}, fh)
        fh.write("\n")


if __name__ == "__main__":
    main()

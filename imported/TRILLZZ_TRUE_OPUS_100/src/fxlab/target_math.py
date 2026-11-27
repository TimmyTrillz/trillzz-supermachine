"""Illustrative target arithmetic (not forecasts). Brownian motion in dollars with annual drift mu and vol sd."""
import math
import random


def p_hit_unbounded(mu, sd, up=400.0, down=150.0):
    """P(+up before -down) with NO time limit. Misleading when sd is tiny: positive drift then 'always' wins eventually."""
    if sd <= 0:
        return None
    if abs(mu) < 1e-12:
        return down / (up + down)
    a = 2 * mu / sd ** 2
    if -a * (up + down) > 700:
        return math.exp(a * up)
    return (1 - math.exp(-a * down)) / (1 - math.exp(-a * (up + down)))


def p_hit_within(mu, sd, years, up=400.0, down=150.0, paths=4000, steps_per_year=260, seed=20261120):
    """P(+up reached before -down AND within `years`), Monte Carlo with a fixed seed (deterministic)."""
    if sd is None or sd <= 0:
        return None
    rng = random.Random(seed)
    dt = 1.0 / steps_per_year
    m, s = mu * dt, sd * math.sqrt(dt)
    n = int(round(years * steps_per_year))
    hit = 0
    for _ in range(paths):
        x = 0.0
        for _ in range(n):
            x += m + s * rng.gauss(0.0, 1.0)
            if x >= up:
                hit += 1; break
            if x <= -down:
                break
    return hit / paths

"""Conditional challenge-attainability calculator. HYPOTHETICAL INPUTS ONLY.

Replaces the unsupported v1 claim that the target is 'not reachable in a
reasonable time'. Attainability depends on per-trade edge (mu), per-trade
dispersion (sigma), trade frequency and horizon -- none of which is known for
any strategy in this project. This module only maps assumed inputs to outputs.

Model: P&L as Brownian motion with drift mu and variance sigma^2 per trade,
absorbing barriers at +target and -loss_room. Approximations: continuous path
(ignores stop/target overshoot), no daily-loss barrier, iid trades, constant
size. P(target first) = (1 - exp(2 mu b / s2)) / (exp(-2 mu a / s2) - exp(2 mu b / s2)).
Expected trades to absorption by Wald: (a P - b (1-P)) / mu ; mu=0: a b / s2.
"""
import math
import random


def p_target_first(mu, sigma, target, loss_room):
    if sigma <= 0 or target <= 0 or loss_room <= 0:
        raise ValueError("positive sigma, target and loss_room required")
    s2 = sigma * sigma
    if abs(mu) < 1e-12:
        return loss_room / (target + loss_room)
    num = 1 - math.exp(2 * mu * loss_room / s2)
    den = math.exp(-2 * mu * target / s2) - math.exp(2 * mu * loss_room / s2)
    return num / den


def expected_trades(mu, sigma, target, loss_room):
    p = p_target_first(mu, sigma, target, loss_room)
    if abs(mu) < 1e-12:
        return target * loss_room / (sigma * sigma)
    return (target * p - loss_room * (1 - p)) / mu


def simulate(mu, sigma, target, loss_room, paths=4000, seed=7, max_steps=200000):
    rng = random.Random(seed)
    hits = 0
    for _ in range(paths):
        x = 0.0
        for _ in range(max_steps):
            x += rng.gauss(mu, sigma)
            if x >= target:
                hits += 1
                break
            if x <= -loss_room:
                break
    return hits / paths


def table():
    rows = ["HYPOTHETICAL what-if table -- NOT a property of any project strategy.",
            "target=$400 (phase 1). loss_room: $150 = internal $4,850 floor; $400 = firm 8% floor.",
            f"{'mu $/trade':>10} {'sigma':>6} {'loss_room':>9} {'P(target first)':>16} {'E[trades]':>10}"]
    for room in (150, 400):
        for sigma in (5.0, 10.0):
            for mu in (0.0, 0.25, 0.5, 1.0, 1.72):
                rows.append(f"{mu:>10.2f} {sigma:>6.1f} {room:>9} "
                            f"{p_target_first(mu, sigma, 400, room):>16.3f} "
                            f"{expected_trades(mu, sigma, 400, room):>10.0f}")
    rows.append("Read: with zero edge the pass probability is just loss_room/(target+loss_room);")
    rows.append("any conclusion about 'reasonable time' needs a measured edge, sigma and trade rate.")
    return rows


if __name__ == "__main__":
    print("\n".join(table()))

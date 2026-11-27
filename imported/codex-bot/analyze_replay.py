"""Apply Stellar Lite phase and funded ledgers to MT5 tick-replay audit rows."""
import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path

ALLOCATION = 5000
FIRM_FLOOR = 4600
INTERNAL_FLOOR = 4750
HORIZON = 180
STAMP = "%Y.%m.%d %H:%M:%S"


@dataclass(frozen=True)
class Trade:
    pnl: float
    low: float
    high: float
    intraday_dd: float
    quick: bool
    volume: float
    unit_risk: float

    def resized(self, equity):
        room = min(ALLOCATION * 0.0025, equity - INTERNAL_FLOOR - 0.01)
        volume = min(self.volume, math.floor(room / self.unit_risk * 100 + 1e-9) / 100)
        if volume < 0.01:
            return None
        ratio = volume / self.volume
        return replace(self, volume=volume, pnl=self.pnl * ratio, low=self.low * ratio,
                       high=self.high * ratio, intraday_dd=self.intraday_dd * ratio)


def read_audit(path, stress, commission):
    trades, spreads = {}, {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.reader(stream):
            if len(row) < 4:
                continue
            if row[2] == "order":
                parts = row[3].split()
                if len(parts) == 4 and parts[2] in ("10009", "10010", "10008"):
                    spreads[row[0]] = float(parts[3])
            if row[2] != "closed":
                continue
            at, entry = (datetime.strptime(row[i], STAMP) for i in (0, 3))
            volume = float(row[8])
            per_pip = volume * 10
            spread = spreads.get(row[3], 0.0)
            # The stress input comes from a native run with a 50% stricter spread
            # check. Charge another half of observed entry spread plus 0.5 pips per side.
            costs = commission * volume
            if stress:
                costs += (0.5 * spread + 1.0) * per_pip
            pnl = float(row[12]) - costs
            low = min(0.0, float(row[9]) * per_pip - costs, pnl)
            high = max(0.0, float(row[10]) * per_pip - costs, pnl)
            stop = abs(float(row[5]) - float(row[7])) / 0.0001
            elapsed = (at - entry).total_seconds()
            if entry.date() != at.date() or at.date() in trades:
                raise ValueError(f"Unexpected overnight or duplicate trade in source trace at {at}")
            unit_risk = 10 * (stop + (1.5 if stress else 0.5)) + commission
            trades[at.date()] = Trade(pnl, low, high, max(float(row[11]) * per_pip + costs, -low),
                                      elapsed <= 30, volume, unit_risk)
    if not trades:
        raise ValueError(f"No closed MT5 trades in {path}")
    return trades


def weekdays(start, end):
    while start < end:
        if start.weekday() < 5:
            yield start
        start += timedelta(days=1)


def stress_fill_outages(days):
    rng = random.Random(20261126)
    result = []
    skipped = gaps = 0
    for day, trade in days:
        if trade is not None:
            if rng.random() < 0.05:
                trade = None
                skipped += 1
            elif rng.random() < 0.01:
                cost = 30 * trade.volume  # Three further adverse pips on the exit.
                trade = replace(trade, pnl=trade.pnl - cost,
                                low=min(trade.low, trade.pnl - cost),
                                intraday_dd=trade.intraday_dd + cost)
                gaps += 1
        result.append((day, trade))
    return result, {"missed_entries": skipped, "gap_or_delayed_exits": gaps}


@dataclass
class Ledger:
    balance: float = ALLOCATION
    peak: float = ALLOCATION
    drawdown: float = 0
    trades: int = 0
    gross_wins: float = 0
    quick_wins: float = 0
    last_entry: int = -1

    def post(self, trade, index):
        trade = trade.resized(self.balance)
        if trade is None:
            return None
        start = self.balance
        self.drawdown = max(self.drawdown, self.peak - (start + trade.low), trade.intraday_dd)
        self.peak = max(self.peak, start + trade.high)
        self.balance += trade.pnl
        self.trades += 1
        self.last_entry = index
        if trade.pnl > 0:
            self.gross_wins += trade.pnl
            if trade.quick:
                self.quick_wins += trade.pnl
        if start + trade.low <= FIRM_FLOOR or trade.low <= -200:
            return "breach"
        if start + trade.low <= INTERNAL_FLOOR:
            return "internal_stop"
        return None

    def phase_ready(self, target, min_days):
        return (self.trades >= min_days and self.balance >= ALLOCATION + target
                and self.quick_wins < 0.30 * self.gross_wins)


def phase_walk(window, min_days, target):
    ledger = Ledger()
    last_trade_date = window[0][0]
    for i, (day, trade) in enumerate(window):
        if (day - last_trade_date).days >= 30:
            return "inactivity", i, ledger.drawdown
        if trade is None:
            continue
        result = ledger.post(trade, i)
        if ledger.last_entry == i:
            last_trade_date = day
        if result:
            return result, i + 1, ledger.drawdown
        if ledger.phase_ready(target, min_days):
            return "pass", i + 1, ledger.drawdown
    return "unfinished", len(window), ledger.drawdown


def challenge(windows, min_days):
    p1, p2, p2_standalone, outcomes = Counter(), Counter(), Counter(), Counter()
    max_dd, durations = 0.0, []
    for window in windows:
        standalone, _, _ = phase_walk(window, min_days, 200)
        p2_standalone[standalone] += 1
        state, elapsed, dd = phase_walk(window, min_days, 400)
        max_dd = max(max_dd, dd)
        p1[state] += 1
        if state != "pass":
            outcomes[state] += 1
            continue
        rest = window[elapsed:]
        state, extra, dd = phase_walk(rest, min_days, 200) if rest else ("unfinished", 0, 0.0)
        max_dd = max(max_dd, dd)
        p2[state] += 1
        outcomes[state] += 1
        if state == "pass":
            durations.append(elapsed + extra)
    return {"starts": p1.total(), "phase1": dict(p1), "phase2_conditional": dict(p2),
            "phase2_standalone": dict(p2_standalone),
            "joint": dict(outcomes), "max_intraday_equity_drawdown_usd": round(max_dd, 2),
            "median_days_to_pass": statistics.median(durations) if durations else None}


def four_months_after(day):
    month_index = day.year * 12 + day.month - 1 + 4
    year, month = divmod(month_index, 12)
    first = date(year, month + 1, 1)
    end = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return first.replace(day=min(day.day, end.day))


def funded(window):
    ledger = Ledger()
    cycle_open = ALLOCATION
    withdrawal = 0.0
    payouts = 0
    cycle_day = 0
    last_trade_date = window[0][0]
    cycle_first_gross = cycle_first_quick = 0.0
    status = "survived"
    first_trade = None
    scale_growth_screen = False
    for i, (day, trade) in enumerate(window):
        if (day - last_trade_date).days >= 30:
            status = "inactivity"
            break
        if trade is not None:
            result = ledger.post(trade, i)
            if ledger.last_entry == i:
                last_trade_date = day
                if first_trade is None:
                    first_trade = day
            if result:
                status = result
                break
        if ledger.last_entry < 0:
            continue
        cycle_day += 1
        if cycle_day == 10:
            cycle_gross = ledger.gross_wins - cycle_first_gross
            if cycle_gross > 0 and ledger.quick_wins - cycle_first_quick >= 0.30 * cycle_gross:
                status = "quick_strike"
                break
            profit = min(ledger.balance - cycle_open, ledger.balance - ALLOCATION)
            if profit > 0:
                payouts += 1
                withdrawal += 0.80 * profit
                ledger.balance -= profit
                ledger.peak -= profit
            # A screen for a first review, evaluated within a single funded window.
            gross_growth = ledger.balance - ALLOCATION + withdrawal / 0.80
            if day >= four_months_after(first_trade) and gross_growth >= 500 and payouts >= 2 and profit > 0:
                scale_growth_screen = True
            cycle_open = ledger.balance
            cycle_first_gross = ledger.gross_wins
            cycle_first_quick = ledger.quick_wins
            cycle_day = 0
    return (status, withdrawal, payouts, ledger.balance - ALLOCATION + withdrawal / 0.8,
            ledger.drawdown, scale_growth_screen)


def summarize(days):
    trades = [item for _, item in days if item is not None]
    wins = sum(max(0.0, item.pnl) for item in trades)
    losses = -sum(min(0.0, item.pnl) for item in trades)
    balance = ALLOCATION
    peak = balance
    max_dd = 0.0
    for item in trades:
        max_dd = max(max_dd, peak - balance - item.low, item.intraday_dd)
        peak = max(peak, balance + item.high)
        balance += item.pnl
    windows = [days[i:i + HORIZON] for i in range(len(days) - HORIZON + 1)]
    if not windows:
        raise ValueError(f"At least {HORIZON} weekdays are needed")
    funded_paths = [funded(days[i:i + 130]) for i in range(len(days) - 130 + 1)]
    fees = [item[1] for item in funded_paths]
    rng = random.Random(20261126)
    block_size = 10
    blocks = [days[i:i + block_size] for i in range(len(days) - block_size + 1)]

    def bootstrap():
        for _ in range(2000):
            sampled = [trade for _ in range(HORIZON // block_size)
                       for _, trade in rng.choice(blocks)]
            yield [(day, trade) for (day, _), trade in zip(days, sampled)]

    return {
        "trades": len(trades), "win_rate": sum(t.pnl > 0 for t in trades) / len(trades),
        "profitable_quick_strikes": sum(t.pnl > 0 and t.quick for t in trades),
        "net_usd": round(wins - losses, 2), "expectancy_usd": round((wins - losses) / len(trades), 4),
        "profit_factor": round(wins / losses, 4) if losses else None,
        "uninterrupted_equity_drawdown_usd": round(max_dd, 2),
        "worst_intraday_loss_usd": round(-min(t.low for t in trades), 2),
        "challenge_weekday_starts_2_days": challenge(windows, 2),
        "challenge_weekday_starts_5_days": challenge(windows, 5),
        "challenge_block_bootstrap": challenge(bootstrap(), 2),
        "funded_130_weekday_starts": len(funded_paths),
        "funded_outcomes": dict(Counter(item[0] for item in funded_paths)),
        "funded_payout_median_usd": round(statistics.median(fees), 2),
        "funded_payout_p10_p90_usd": [round(statistics.quantiles(fees, n=10)[i], 2) for i in (0, 8)],
        "funded_no_payout_count": sum(not amount for amount in fees),
        "funded_median_profit_before_split_usd": round(statistics.median(item[3] for item in funded_paths), 2),
        "funded_max_drawdown_usd": round(max(item[4] for item in funded_paths), 2),
        "funded_scale_growth_screen_count": sum(item[5] for item in funded_paths),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--stress", action="store_true")
    parser.add_argument("--fill-outages", action="store_true", help="Add seeded missed fills and delayed exits")
    parser.add_argument("--commission", type=float, default=14, help="Total round-trip USD fee per lot")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    trades = read_audit(args.audit, args.stress, args.commission)
    days = [(day, trades.get(day)) for day in weekdays(args.start, args.end)]
    disruptions = None
    if args.fill_outages:
        days, disruptions = stress_fill_outages(days)
    result = summarize(days)
    result.update({"start": str(args.start), "end_exclusive": str(args.end),
                   "stress_proxy": args.stress, "round_trip_commission_usd_per_lot": args.commission,
                   "execution_disruptions": disruptions})
    data = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(data + "\n", encoding="utf-8")
    print(data)


if __name__ == "__main__":
    main()

"""Read broker ticks through MT5 IPC and replay the already frozen research signals."""
import argparse
import csv
import math
from collections import namedtuple
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import MetaTrader5 as mt5
import numpy as np

ROOT = Path(__file__).resolve().parent
LONDON, NEW_YORK = ZoneInfo("Europe/London"), ZoneInfo("America/New_York")
UTC = timezone.utc
STAMP = "%Y.%m.%d %H:%M:%S"
PIP = 10  # EUR/USD, with prices represented in integer 0.00001 points.
BAR = 15 * 60 * 1000
Bar = namedtuple("Bar", "open high low close")


def wall_clock(value):
    # This terminal's Python IPC returns the broker wall clock in epoch form.
    return datetime.fromtimestamp(int(value) // 1000, UTC).strftime(STAMP)


def price(value):
    return f"{value/100000:.5f}"


def london_stamp(day, london_minute):
    return datetime.combine(day, datetime.min.time(), LONDON) + timedelta(minutes=london_minute)


def epoch_ms(value):
    return int(value.timestamp()) * 1000


def server_clock(day, london_minute):
    value = london_stamp(day, london_minute)
    offset = 3 if value.astimezone(NEW_YORK).dst() else 2
    return epoch_ms(value) + offset * 3600 * 1000


def read_events(path):
    rows = list(csv.reader(path.open(encoding="utf-8-sig")))
    start, end = rows[0]
    parse = lambda value: epoch_ms(datetime.strptime(value, STAMP).replace(tzinfo=UTC))
    return parse(start), parse(end), np.array(sorted(parse(row[0]) for row in rows[1:] if row))


def signal_at(name, bars, minute):
    signal = bars.get(minute - 15)
    previous = bars.get(minute - 30)
    if signal is None or previous is None:
        return None
    if name == "pullback":
        recent = [bars.get(t) for t in range(minute-105, minute, 15)]
        if any(bar is None for bar in recent):
            return None
        origin, impulse = recent[0].close, recent[4].close
        if (impulse-origin >= 8*PIP and origin < previous.close < impulse
                and previous.close < previous.open and signal.close > signal.open
                and signal.close >= previous.high + 5):
            return 1, signal.close, min(previous.low, signal.low) - PIP
        if (origin-impulse >= 8*PIP and impulse < previous.close < origin
                and previous.close > previous.open and signal.close < signal.open
                and signal.close <= previous.low - 5):
            return -1, signal.close, max(previous.high, signal.high) + PIP
        return None
    first, second = bars.get(480), bars.get(495)
    if first is None or second is None:
        return None
    high, low = max(first.high, second.high), min(first.low, second.low)
    if not 8*PIP <= high-low <= 30*PIP:
        return None
    if low <= previous.close <= high and low+5 <= signal.close <= high-5:
        if signal.low <= low-PIP and signal.high <= high:
            return 1, signal.close, signal.low-PIP
        if signal.high >= high+PIP and signal.low >= low:
            return -1, signal.close, signal.high+PIP
    return None


def replay_day(name, stress, day, times, bid, ask, bars, embargo, writer, stop_level):
    for minute in range(525, 631, 15):
        boundary = server_clock(day, minute)
        left, right = np.searchsorted(times, [boundary, boundary+30000])
        indices = np.flatnonzero(~embargo[left:right])
        if not len(indices):
            continue
        found = signal_at(name, bars, minute)
        if found is not None:
            hour = minute // 60 * 60
            closes = [bars.get(('h1', t)) for t in (hour-180,hour-120,hour-60)]
            if any(bar is None for bar in closes):
                continue
            first, middle, latest = (bar.close for bar in closes)
            # Require actual ticks in each H1 candle. The last available bid
            # in the completed hour is its close, even if its final M15 is empty.
            direction = found[0]
            if direction*(middle-first)<=0 or direction*(latest-middle)<=0 or direction*(latest-first)<10*PIP:
                continue
        if not found:
            continue
        direction, reference, stop = found
        def log(index, *data):
            london = london_stamp(day, 0) + timedelta(milliseconds=int(times[index])-server_clock(day,0))
            writer.writerow([wall_clock(times[index]), london.strftime(STAMP), *data])
        log(left+int(indices[0]),"signal","buy" if direction==1 else "sell")
        entry_side = ask if direction == 1 else bid
        liquidation = bid if direction == 1 else ask
        spread = ask[left:right]-bid[left:right]
        valid = (~embargo[left:right] & (spread <= (8 if stress else 12))
                 & (abs(entry_side[left:right]-reference) <= 15))
        filled = np.flatnonzero(valid)
        if not len(filled):
            continue
        entry = left+int(filled[0])
        fill = int(entry_side[entry])
        distance = direction*(fill-stop)
        if not 6*PIP <= distance <= 25*PIP or direction*(int(liquidation[entry])-stop) <= stop_level:
            log(entry,"skip","stop_distance")
            continue
        unit_risk = distance + 14 + (15 if stress else 5)
        volume = math.floor(1250 / unit_risk) / 100
        if volume < 0.01:
            log(entry,"skip","minimum_volume")
            continue
        log(entry,"order",f"{'buy' if direction==1 else 'sell'} {volume:.8f} 10009 {(ask[entry]-bid[entry])/10:.2f}")
        marks = direction*(liquidation[entry+1:]-fill)
        time_exit = times[entry+1:] >= server_clock(day,720)
        exit_indices = np.flatnonzero((marks <= -distance) | (marks >= 2*distance) | time_exit | embargo[entry+1:])
        if not len(exit_indices):
            log(entry,"incomplete","missing_exit_quotes")
            return
        end = int(exit_indices[0])
        exit_index = entry + 1 + end
        path = np.r_[0, marks[:end+1]]
        result = int(path[-1])
        reason = 4 if result <= -distance else 5 if result >= 2*distance else 3
        if reason == 3:
            log(exit_index,"exit_request","calendar" if embargo[exit_index] else "time")
        log(exit_index,"closed",wall_clock(times[entry]),direction,price(fill),price(liquidation[exit_index]),
            price(stop),f"{volume:.8f}",f"{min(path)/10:.4f}",f"{max(path)/10:.4f}",
            f"{max(np.maximum.accumulate(path)-path)/10:.4f}",f"{result*volume:.2f}",reason)
        return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal", default="C:/Program Files/MetaTrader 5/terminal64.exe")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2023,1,2))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026,11,1))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.start >= args.end or args.end > date(2026,11,1):
        parser.error("Stay within the frozen development interval")
    coverage_start, coverage_end, events = read_events(ROOT.parent/"artifacts/stellar-news.csv")
    args.output.mkdir(parents=True, exist_ok=True)
    if not mt5.initialize(args.terminal, timeout=30000):
        raise RuntimeError(f"MT5 IPC: {mt5.last_error()}")
    inputs = (("pullback",False),("pullback",True))
    sinks, writers = [], []
    try:
        symbol = mt5.symbol_info("EURUSD")
        if symbol is None or symbol.digits != 5 or symbol.trade_contract_size != 100000 or symbol.volume_step != 0.01:
            raise RuntimeError("EUR/USD demo symbol contract does not match this replay")
        for name, stress in inputs:
            target = args.output/f"h1-{name}-{'stress' if stress else 'baseline'}.csv"
            stream = target.open("w",encoding="ascii",newline="")
            sinks.append(stream)
            writers.append(csv.writer(stream))
        seen = total_ticks = 0
        empty = []
        for i in range((args.end-args.start).days):
            day = args.start+timedelta(days=i)
            if day.weekday() >= 5:
                continue
            start, end = [datetime.fromtimestamp(server_clock(day,t)//1000,UTC) for t in (300,735)]
            ticks = mt5.copy_ticks_range("EURUSD",start,end,mt5.COPY_TICKS_ALL)
            if ticks is None:
                raise RuntimeError(f"Tick download failed on {day}: {mt5.last_error()}")
            if not len(ticks):
                empty.append(str(day))
                continue
            valid = (ticks["bid"] > 0) & (ticks["ask"] >= ticks["bid"])
            times = ticks["time_msc"][valid]
            bid, ask = (np.rint(ticks[name][valid]*100000).astype(np.int32) for name in ("bid","ask"))
            if np.any(times[1:] < times[:-1]):
                raise ValueError(f"Unsorted broker ticks on {day}")
            boundaries = server_clock(day,420) + np.arange(16)*BAR
            edges = np.searchsorted(times,boundaries)
            bars = {}
            for index,(left,right) in enumerate(zip(edges,edges[1:])):
                if right > left:
                    prices = bid[left:right]
                    bars[420+15*index] = Bar(int(prices[0]),int(max(prices)),int(min(prices)),int(prices[-1]))
            for hour in range(300,601,60):
                first, last = np.searchsorted(times, [server_clock(day,hour),server_clock(day,hour+60)])
                if last>first:
                    last_bid = int(bid[last-1])
                    bars[("h1",hour)] = Bar(last_bid,last_bid,last_bid,last_bid)
            utc = times - (server_clock(day,420)-epoch_ms(london_stamp(day,420)))
            embargo = (utc-900000 < coverage_start) | (utc+900000 > coverage_end)
            for event in events[(events >= utc[0]-900000) & (events <= utc[-1]+900000)]:
                embargo |= abs(utc-event) <= 900000
            for (name,stress),writer in zip(inputs,writers):
                replay_day(name,stress,day,times,bid,ask,bars,embargo,writer,symbol.trade_stops_level)
            total_ticks += len(times)
            seen += 1
            if seen%100==0:
                print(f"{seen} sessions, {total_ticks:,} ticks",flush=True)
        print(f"{seen} sessions, {total_ticks:,} ticks, {len(empty)} empty weekdays. {', '.join(empty)}")
    finally:
        for stream in sinks:
            stream.close()
        mt5.shutdown()


if __name__ == "__main__":
    main()

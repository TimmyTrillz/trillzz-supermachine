"""Data-quality and execution tests for the bid/ask tick pipeline (synthetic inputs)."""
import os
import sys
from datetime import datetime

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab import ticks as T
import histdata_download as HD


def test_histdata_est_to_utc_and_broker_dst():
    t, b, a = T.parse_line("20240201 000000246,1.080760,1.080780,0\n")
    assert t == datetime(2024, 2, 1, 5, 0, 0, 246000) and b == 1.08076 and a == 1.08078
    t, _, _ = T.parse_line("20240715 120000000,1.08,1.0801,0")
    assert t == datetime(2024, 7, 15, 16, 0)                       # summer: NY local EDT = UTC-4 (empirically verified)
    t, _, _ = T.parse_line("20240715 120000000,1.08,1.0801,0", "EST_FIXED")
    assert t == datetime(2024, 7, 15, 17, 0)                       # specification reading, rejected by reconciliation
    assert T.utc_to_broker(datetime(2024, 2, 1, 5, 0)) == datetime(2024, 2, 1, 7, 0)      # winter UTC+2
    assert T.utc_to_broker(datetime(2024, 7, 1, 5, 0)) == datetime(2024, 7, 1, 8, 0)      # EU summer UTC+3
    assert T.utc_to_broker(datetime(2024, 3, 31, 0, 59)) == datetime(2024, 3, 31, 2, 59)  # before EU switch (01:00 UTC)
    assert T.utc_to_broker(datetime(2024, 3, 31, 1, 0)) == datetime(2024, 3, 31, 4, 0)


def test_sessions():
    assert T.session(datetime(2024, 1, 2, 23, 0)) == "Asia (22-07 UTC)"
    assert T.session(datetime(2024, 1, 2, 13, 0)) == "London-NY overlap (12-16 UTC)"
    assert T.session(datetime(2024, 1, 2, 21, 30)) == "Rollover (21-22 UTC)"


def test_qc_counts_duplicates_crossed_embargo_and_aggregates_bars():
    q = T.TickQC("EURUSD")
    t0 = datetime(2024, 2, 1, 10, 0, 1)
    q.add(t0, 1.1000, 1.1001)
    q.add(t0, 1.1000, 1.1001)                                 # exact duplicate -> dropped
    q.add(datetime(2024, 2, 1, 10, 5), 1.1005, 1.1004)        # crossed
    q.add(datetime(2024, 2, 1, 10, 14, 59), 1.0990, 1.0992)
    q.add(datetime(2025, 1, 2, 10, 0), 1.0, 1.0001)           # embargo -> counted, not stored
    assert (q.dup, q.crossed, q.embargo) == (1, 1, 1)
    bar = q.bars[datetime(2024, 2, 1, 12, 0)]                 # broker = UTC+2, M15 bucket 12:00
    assert bar[:4] == [1.1000, 1.1005, 1.0990, 1.0990] and bar[8] == 3


def test_intraweek_gap_detected_but_weekend_close_ignored():
    q = T.TickQC("EURUSD")
    q.add(datetime(2024, 2, 7, 10, 0), 1.1, 1.1001)
    q.add(datetime(2024, 2, 7, 10, 30), 1.1, 1.1001)         # 30-min gap on a Wednesday
    q.add(datetime(2024, 2, 9, 21, 0), 1.1, 1.1001)
    q.add(datetime(2024, 2, 11, 22, 5), 1.1, 1.1001)          # weekend close -> not a gap
    assert len(q.gaps) == 1 and q.gaps[0][2] == 1800


@pytest.mark.parametrize("ym", [202412, 202501, 202612, 201712])
def test_downloader_refuses_embargo_and_out_of_range(ym):
    with pytest.raises(ValueError):
        HD.guard("EURUSD", ym)


def test_downloader_refuses_pairs_outside_universe():
    with pytest.raises(ValueError):
        HD.guard("USDJPY", 202402)

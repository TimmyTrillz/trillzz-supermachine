"""Named risk policies for OPUS_100. ACCOUNT_C is the owner's account-wide policy (2026-11-26), sealed in
outputs/account_policy/ACCOUNT_C_POLICY.md. Loading it re-hashes that file and refuses on mismatch. P0 is kept for reference."""
import hashlib, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOC = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_POLICY.md")
SEAL = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_SEAL_SHA256.txt")

P0 = dict(name="P0", per_trade=12.50, aggregate=25.0, daily=50.0, overall=150.0, notional_cap=1000.0,
          max_open_positions=None, default_reward_risk=None, min_hold_bars=None, lot=0.01)
ACCOUNT_C = dict(name="ACCOUNT_C", per_trade=50.0, aggregate=150.0, daily=100.0, overall=300.0, notional_cap=5000.0,
                 max_open_positions=3, default_reward_risk=4.0, recommended_min_reward_risk=3.0, min_hold_bars=None, lot=0.01)


def verify_seal():
    h = hashlib.sha256(open(DOC, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C policy file changed after sealing; refusing to load")
    return h


def get_policy(name="ACCOUNT_C_V5", initial_balance=5000.0, currency="USD"):
    if name == "ACCOUNT_C_V6": verify_seal_v6(); return make_v6(initial_balance, currency)
    if name == "ACCOUNT_C_V5": verify_seal_v5(); return make_v5(initial_balance, currency)
    if name == "ACCOUNT_C_V4": verify_seal_v4(); return make_v4(initial_balance, currency)
    if name == "ACCOUNT_C_V3": verify_seal_v3(); return make_v3(initial_balance, currency)
    if name == "P0": return dict(P0)
    if name == "ACCOUNT_C": verify_seal(); return dict(ACCOUNT_C)
    if name == "ACCOUNT_C_V2": verify_seal_v2(); return dict(ACCOUNT_C_V2)
    raise KeyError(name)


def check_order(policy, risk_usd, notional_usd, open_positions, open_risk_usd, open_notional_usd, day_pnl_usd, total_pnl_usd,
                has_stop=True, has_max_hold=True):
    """Return None if the order is allowed, else the name of the first rule it breaks."""
    if not has_stop: return "STOP_MISSING"
    if not has_max_hold: return "MAX_HOLD_MISSING"
    if total_pnl_usd <= -policy["overall"]: return "OVERALL_SHUTDOWN"
    if day_pnl_usd <= -policy["daily"]: return "DAILY_PAUSE"
    if policy["max_open_positions"] is not None and open_positions >= policy["max_open_positions"]: return "MAX_POSITIONS"
    if risk_usd > policy["per_trade"] + 1e-9: return "RISK_PER_TRADE"
    if open_risk_usd + risk_usd > policy["aggregate"] + 1e-9: return "AGGREGATE_RISK"
    if open_notional_usd + notional_usd > policy["notional_cap"] + 1e-9: return "NOTIONAL_CAP"
    return None


# ======================= ACCOUNT_C v2 (sealed 52c78fa0; the default from 2026-11-26) =======================
DOC2 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V2_POLICY.md")
SEAL2 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V2_SEAL_SHA256.txt")
ACCOUNT_C_V2 = dict(name="ACCOUNT_C_V2", per_trade_max=40.0, danger_total=120.0, daily=100.0, overall=300.0, notional_cap=5000.0,
                    max_open_positions=3, drawdown_brake_at=200.0, finish_brake_within=50.0, brake_factor=0.5, min_trading_days=2,
                    min_lot=0.01, lot_step=0.01, default_reward_risk=4.0, initial_balance=5000.0, no_entry_server_hours=(0, 1))


def verify_seal_v2():
    h = hashlib.sha256(open(DOC2, "rb").read()).hexdigest()
    if h not in open(SEAL2, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C v2 policy file changed after sealing; refusing to load")
    return h


def risk_cap_v2(p, equity, dist_to_target):
    """Per-trade risk cap after the drawdown and finish-line brakes."""
    cap = p["per_trade_max"]
    if p["initial_balance"] - equity >= p["drawdown_brake_at"]: cap *= p["brake_factor"]
    if dist_to_target is not None and dist_to_target <= p["finish_brake_within"]: cap *= p["brake_factor"]
    return cap


def size_lots_v2(p, cap_usd, stop_pips, cost_pips, pipval_usd_per_001, notional_usd_per_001):
    """Largest lot (multiple of 0.01) whose stop+cost risk <= cap and whose notional <= the cap. None if 0.01 is already too big."""
    per001 = (stop_pips + cost_pips) * pipval_usd_per_001
    if stop_pips <= 0 or per001 <= 0: return None
    k = int(cap_usd / per001 + 1e-9); k = min(k, int(p["notional_cap"] / notional_usd_per_001 + 1e-9))
    return round(k * p["lot_step"], 2) if k >= 1 else None


def check_order_v2(p, s, risk_usd, notional_usd, has_stop=True, has_max_hold=True, server_hour=12):
    """s: dict(equity, day_pnl (realised+floating today), open_positions, open_stop_risk, floating_loss (>=0), realised_loss_cycle (>=0),
    open_notional). Return None if allowed, else the first rule broken."""
    if not has_stop: return "STOP_MISSING"
    if not has_max_hold: return "MAX_HOLD_MISSING"
    if p["initial_balance"] - s["equity"] >= p["overall"]: return "OVERALL_SHUTDOWN"
    if s["day_pnl"] <= -p["daily"]: return "DAILY_PAUSE"
    if server_hour in p["no_entry_server_hours"]: return "SETTLEMENT_WINDOW"
    if s["open_positions"] >= p["max_open_positions"]: return "MAX_POSITIONS"
    if risk_usd > p["per_trade_max"] + 1e-9: return "RISK_PER_TRADE"
    if s["open_stop_risk"] + s["floating_loss"] + s["realised_loss_cycle"] + risk_usd > p["danger_total"] + 1e-9: return "DANGER_TOTAL"
    if s["open_notional"] + notional_usd > p["notional_cap"] + 1e-9: return "NOTIONAL_CAP"
    return None


def _tests_v2():
    p = get_policy("ACCOUNT_C_V2"); base = dict(equity=5000, day_pnl=0, open_positions=0, open_stop_risk=0, floating_loss=0, realised_loss_cycle=0, open_notional=0)
    st = lambda **k: dict(base, **k)
    T = [check_order_v2(p, st(), 40, 1100) is None,
         check_order_v2(p, st(), 41, 1100) == "RISK_PER_TRADE",
         check_order_v2(p, st(open_positions=2, open_stop_risk=80), 40, 1100) is None,                      # 3 x 40 = 120 fits
         check_order_v2(p, st(open_positions=2, open_stop_risk=80, floating_loss=5), 40, 1100) == "DANGER_TOTAL",
         check_order_v2(p, st(realised_loss_cycle=80), 40, 1100) is None,                                   # 80 + 40 = 120
         check_order_v2(p, st(realised_loss_cycle=100), 40, 1100) == "DANGER_TOTAL",                        # the audit example
         check_order_v2(p, st(open_positions=3, open_stop_risk=30), 5, 1000) == "MAX_POSITIONS",
         check_order_v2(p, st(day_pnl=-100), 5, 1000) == "DAILY_PAUSE",
         check_order_v2(p, st(equity=4700), 5, 1000) == "OVERALL_SHUTDOWN",
         check_order_v2(p, st(open_notional=4500), 5, 1100) == "NOTIONAL_CAP",
         check_order_v2(p, st(), 5, 1000, server_hour=1) == "SETTLEMENT_WINDOW",
         check_order_v2(p, st(), 5, 1000, has_stop=False) == "STOP_MISSING",
         risk_cap_v2(p, 5000, None) == 40, risk_cap_v2(p, 4800, None) == 20, risk_cap_v2(p, 4800, 30) == 10, risk_cap_v2(p, 5300, 40) == 20,
         size_lots_v2(p, 40, 20, 3.1, 0.10, 1100) == 0.04,      # EURUSD 20-pip stop: risk allows 0.17 but notional caps at 0.04
         size_lots_v2(p, 40, 470, 5, 0.10, 650) is None,       # monthly AUD stop 475 pips -> $47.5 > $40: refused
         size_lots_v2(p, 40, 350, 5, 0.10, 650) == 0.01,
         size_lots_v2(p, 20, 30, 3, 0.10, 650) == 0.06]
    return T


# ======================= ACCOUNT_C v3 (sealed 80b34726; the default from 2026-11-26) =======================
DOC3 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V3_POLICY.md")
SEAL3 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V3_SEAL_SHA256.txt")
V3_SHARES = dict(danger_total=0.024, per_trade_max=0.008, daily=0.02, overall=0.06, notional_cap=1.0, drawdown_brake_at=0.04, finish_brake_within=0.01)


def verify_seal_v3():
    h = hashlib.sha256(open(DOC3, "rb").read()).hexdigest()
    if h not in open(SEAL3, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C v3 policy file changed after sealing; refusing to load")
    return h


def make_v3(initial_balance=5000.0, currency="USD"):
    """All amounts in the ACCOUNT currency, as shares of the initial balance (USD $5,000 -> 120/40/100/300; GBP demo -> GBP 120/40/...)."""
    p = {k: round(v * initial_balance, 2) for k, v in V3_SHARES.items()}
    p.update(name="ACCOUNT_C_V3", currency=currency, initial_balance=initial_balance, max_open_plus_pending=3, brake_factor=0.5,
             min_trading_days=2, lot_step=0.01, default_reward_risk=4.0, no_entry_server_hours=(0, 1))
    return p


def target_lock_v3(p, s):
    """True once realised phase profit reaches the target and the trading-day minimum is met: no new entries, cancel pending."""
    return s["realised_phase_profit"] >= s["phase_target"] - 1e-9 and s["trading_days_done"] >= p["min_trading_days"]


def allowed_risk_v3(p, s):
    cap = p["per_trade_max"]
    if p["initial_balance"] - s["equity"] >= p["drawdown_brake_at"]: cap *= p["brake_factor"]
    if s["phase_target"] - s["realised_phase_profit"] <= p["finish_brake_within"]: cap *= p["brake_factor"]
    daily_left = p["daily"] + s["day_pnl"]
    total_left = p["overall"] - (p["initial_balance"] - s["equity"])
    danger = s["open_stop_risk"] + s["pending_stop_risk"] + s["floating_loss"] + s["realised_loss_cycle"]
    return min(cap, daily_left, total_left, p["danger_total"] - danger)


def check_entry_v3(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, has_stop=True, has_max_hold=True, server_hour=12):
    """Return (lots, None) if allowed, else (None, first rule broken). All money in the account currency.
    s: equity, day_pnl, n_open_plus_pending, open_stop_risk, pending_stop_risk, floating_loss (>=0), realised_loss_cycle (>=0),
       open_pending_notional, realised_phase_profit, phase_target, trading_days_done."""
    if not has_stop or stop_pips <= 0: return None, "STOP_MISSING"
    if not has_max_hold: return None, "MAX_HOLD_MISSING"
    if server_hour in p["no_entry_server_hours"]: return None, "SETTLEMENT_WINDOW"
    if target_lock_v3(p, s): return None, "TARGET_LOCK"
    if p["initial_balance"] - s["equity"] >= p["overall"]: return None, "OVERALL_SHUTDOWN"
    if s["day_pnl"] <= -p["daily"]: return None, "DAILY_PAUSE"
    if s["n_open_plus_pending"] >= p["max_open_plus_pending"]: return None, "MAX_POSITIONS"
    budget = allowed_risk_v3(p, s)
    per001 = (stop_pips + cost_pips) * pipval_acct_per_001
    k = int(budget / per001 + 1e-9) if budget > 0 else 0
    if k < 1: return None, "RISK_BUDGET"                                   # even 0.01 lot exceeds the remaining budget: skip
    k = min(k, int((p["notional_cap"] - s["open_pending_notional"]) / notional_acct_per_001 + 1e-9))
    if k < 1: return None, "NOTIONAL_CAP"
    return round(k * p["lot_step"], 2), None


def _tests_v3():
    p = make_v3(5000, "USD"); g = make_v3(5000, "GBP")
    base = dict(equity=5000, day_pnl=0, n_open_plus_pending=0, open_stop_risk=0, pending_stop_risk=0, floating_loss=0, realised_loss_cycle=0,
                open_pending_notional=0, realised_phase_profit=0, phase_target=400, trading_days_done=0)
    st = lambda **k: dict(base, **k)
    E_ = lambda s, **k: check_entry_v3(p, s, k.get("stop", 20), k.get("cost", 3.1), k.get("pv", 0.10), k.get("nt", 1100), server_hour=k.get("h", 12))
    return [p["danger_total"] == 120 and p["per_trade_max"] == 40 and p["daily"] == 100 and p["overall"] == 300 and p["notional_cap"] == 5000,
            g["currency"] == "GBP" and g["danger_total"] == 120,                                      # same numbers, account currency
            E_(st()) == (0.04, None),                                                                # risk allows 0.17, notional caps 0.04
            E_(st(), stop=470, cost=5) == (None, "RISK_BUDGET"),                                     # $47.5 > $40: skipped
            E_(st(), stop=350, cost=5) == (0.01, None),
            E_(st(pending_stop_risk=90, n_open_plus_pending=2), stop=350, cost=5) == (None, "RISK_BUDGET"),  # pending orders count
            E_(st(open_pending_notional=4500)) == (None, "NOTIONAL_CAP"),
            E_(st(n_open_plus_pending=3)) == (None, "MAX_POSITIONS"),
            E_(st(realised_loss_cycle=100), stop=350, cost=5) == (None, "RISK_BUDGET"),              # the audit example
            E_(st(equity=4720), stop=350, cost=5) == (None, "RISK_BUDGET"),                         # only 20 left before -300 (and brake 20 < 35.5)
            E_(st(equity=4720), stop=150, cost=5) == (0.01, None),                                   # 15.5 fits in 20
            E_(st(day_pnl=-80), stop=250, cost=5) == (None, "RISK_BUDGET"),                         # only 20 left today
            E_(st(day_pnl=-100)) == (None, "DAILY_PAUSE"),
            E_(st(equity=4700)) == (None, "OVERALL_SHUTDOWN"),
            E_(st(), h=0) == (None, "SETTLEMENT_WINDOW"),
            E_(st(realised_phase_profit=400, trading_days_done=2)) == (None, "TARGET_LOCK"),
            E_(st(realised_phase_profit=400, trading_days_done=1)) == (0.04, None),                # days not met: still trades
            allowed_risk_v3(p, st(realised_phase_profit=360)) == 20,                                 # finish-line brake on REALISED profit
            allowed_risk_v3(p, st(equity=4800, realised_phase_profit=360)) == 10,                    # both brakes
            allowed_risk_v3(p, st(equity=5300, realised_phase_profit=0)) == 40]                      # floating gains don't trigger the finish brake


# ======================= ACCOUNT_C v4 (sealed 152698d5; the default from 2026-11-26) =======================
# v3 + for SLOW strategies (planned hold >= 5 trading days) a brake cuts the position count (3 -> 2 -> 1) instead of the stop width.
DOC4 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V4_POLICY.md")
SEAL4 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V4_SEAL_SHA256.txt")


def verify_seal_v4():
    h = hashlib.sha256(open(DOC4, "rb").read()).hexdigest()
    if h not in open(SEAL4, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C v4 policy file changed after sealing; refusing to load")
    return h


def make_v4(initial_balance=5000.0, currency="USD"):
    p = make_v3(initial_balance, currency); p.update(name="ACCOUNT_C_V4", slow_hold_trading_days=5); return p


def brakes_on_v4(p, s):
    return int(p["initial_balance"] - s["equity"] >= p["drawdown_brake_at"]) + int(s["phase_target"] - s["realised_phase_profit"] <= p["finish_brake_within"])


def check_entry_v4(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, slow, has_stop=True, has_max_hold=True, server_hour=12):
    """slow=True for strategies whose pre-registered hold is >= 5 trading days. Returns (lots, None) or (None, rule)."""
    if not slow:
        return check_entry_v3(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, has_stop, has_max_hold, server_hour)
    nb = brakes_on_v4(p, s)
    # brakes do not shrink the cap for slow strategies (they cut the position count); every remaining-budget limit still applies
    cap_budget = min(p["per_trade_max"], p["daily"] + s["day_pnl"], p["overall"] - (p["initial_balance"] - s["equity"]),
                     p["danger_total"] - (s["open_stop_risk"] + s["pending_stop_risk"] + s["floating_loss"] + s["realised_loss_cycle"]))
    if not has_stop or stop_pips <= 0: return None, "STOP_MISSING"
    if not has_max_hold: return None, "MAX_HOLD_MISSING"
    if server_hour in p["no_entry_server_hours"]: return None, "SETTLEMENT_WINDOW"
    if target_lock_v3(p, s): return None, "TARGET_LOCK"
    if p["initial_balance"] - s["equity"] >= p["overall"]: return None, "OVERALL_SHUTDOWN"
    if s["day_pnl"] <= -p["daily"]: return None, "DAILY_PAUSE"
    if s["n_open_plus_pending"] >= p["max_open_plus_pending"] - nb: return None, "MAX_POSITIONS" if nb == 0 else "BRAKE_POSITION_LIMIT"
    per001 = (stop_pips + cost_pips) * pipval_acct_per_001
    k = int(cap_budget / per001 + 1e-9) if cap_budget > 0 else 0
    if k < 1: return None, "RISK_BUDGET"
    k = min(k, int((p["notional_cap"] - s["open_pending_notional"]) / notional_acct_per_001 + 1e-9))
    if k < 1: return None, "NOTIONAL_CAP"
    return round(k * p["lot_step"], 2), None


def _tests_v4():
    p = make_v4(5000, "USD")
    base = dict(equity=5000, day_pnl=0, n_open_plus_pending=0, open_stop_risk=0, pending_stop_risk=0, floating_loss=0, realised_loss_cycle=0,
                open_pending_notional=0, realised_phase_profit=0, phase_target=400, trading_days_done=0)
    st = lambda **k: dict(base, **k)
    S = lambda s, stop=350, cost=5: check_entry_v4(p, s, stop, cost, 0.10, 650, slow=True)
    F = lambda s, stop=350, cost=5: check_entry_v4(p, s, stop, cost, 0.10, 650, slow=False)
    return [S(st()) == (0.01, None),
            S(st(equity=4790)) == (0.01, None),                                        # one brake: full $40 cap kept for slow ...
            F(st(equity=4790)) == (None, "RISK_BUDGET"),                               # ... but fast is halved to $20 (35.5 > 20)
            S(st(equity=4790, n_open_plus_pending=2, open_stop_risk=71)) == (None, "BRAKE_POSITION_LIMIT"),   # one brake -> max 2
            S(st(equity=4790, n_open_plus_pending=1, open_stop_risk=35.5)) == (0.01, None),
            S(st(equity=4790, realised_phase_profit=360, n_open_plus_pending=1, open_stop_risk=35.5)) == (None, "BRAKE_POSITION_LIMIT"),  # both -> max 1
            S(st(equity=4790, realised_phase_profit=360)) == (0.01, None),
            S(st(equity=4720)) == (None, "RISK_BUDGET"),                               # only 20 left before -300: full stop doesn't fit -> skip
            S(st(n_open_plus_pending=3, open_stop_risk=106.5)) == (None, "MAX_POSITIONS"),
            S(st(realised_loss_cycle=100)) == (None, "RISK_BUDGET"),                   # danger total still binds
            S(st(day_pnl=-100)) == (None, "DAILY_PAUSE"),
            S(st(realised_phase_profit=400, trading_days_done=2)) == (None, "TARGET_LOCK"),
            check_entry_v4(p, st(), 350, 5, 0.10, 650, slow=True, server_hour=1) == (None, "SETTLEMENT_WINDOW"),
            S(st(), stop=470) == (None, "RISK_BUDGET"),                                # 475 x 0.10 = 47.5 > 40 even without brakes
            F(st()) == check_entry_v3(p, st(), 350, 5, 0.10, 650)]                    # fast path identical to v3


# ======================= ACCOUNT_C v5 (sealed; the default from 2026-11-26) =======================
# v4 + realised losses count toward the danger total ONLY on a funded account (FundedNext's 3% rule is funded-only).
DOC5 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V5_POLICY.md")
SEAL5 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V5_SEAL_SHA256.txt")


def verify_seal_v5():
    h = hashlib.sha256(open(DOC5, "rb").read()).hexdigest()
    if h not in open(SEAL5, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C v5 policy file changed after sealing; refusing to load")
    return h


def make_v5(initial_balance=5000.0, currency="USD"):
    p = make_v4(initial_balance, currency); p.update(name="ACCOUNT_C_V5"); return p


def check_entry_v5(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, slow, funded,
                   has_stop=True, has_max_hold=True, server_hour=12):
    s2 = s if funded else dict(s, realised_loss_cycle=0.0)
    return check_entry_v4(p, s2, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, slow, has_stop, has_max_hold, server_hour)


def _tests_v5():
    p = make_v5(5000, "USD")
    base = dict(equity=5000, day_pnl=0, n_open_plus_pending=0, open_stop_risk=0, pending_stop_risk=0, floating_loss=0, realised_loss_cycle=0,
                open_pending_notional=0, realised_phase_profit=0, phase_target=400, trading_days_done=0)
    st = lambda **k: dict(base, **k)
    C = lambda s, funded, slow=True: check_entry_v5(p, s, 350, 5, 0.10, 650, slow, funded)
    return [C(st(realised_loss_cycle=100), funded=False) == (0.01, None),            # challenge: past losses don't freeze the bot
            C(st(realised_loss_cycle=100), funded=True) == (None, "RISK_BUDGET"),     # funded: they still count (FundedNext 3% rule)
            C(st(realised_loss_cycle=81, n_open_plus_pending=0), funded=False) == (0.01, None),
            C(st(realised_loss_cycle=90), funded=True) == (None, "RISK_BUDGET"),       # 120-90=30 < 35.5
            C(st(equity=4720, realised_loss_cycle=280), funded=False) == (None, "RISK_BUDGET"),   # total-stop budget still binds
            C(st(open_stop_risk=80, n_open_plus_pending=2, floating_loss=5), funded=False) == (None, "RISK_BUDGET"),
            C(st(day_pnl=-100), funded=False) == (None, "DAILY_PAUSE"),
            C(st(), funded=False) == C(st(), funded=True) == check_entry_v4(p, st(), 350, 5, 0.10, 650, True),
            C(st(realised_loss_cycle=50), funded=False, slow=False) == check_entry_v3(p, st(), 350, 5, 0.10, 650)]


# ======================= ACCOUNT_C v6 (sealed; FUTURE bots only - the live CVM test stays on v5) =======================
DOC6 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V6_POLICY.md")
SEAL6 = os.path.join(ROOT, "outputs", "account_policy", "ACCOUNT_C_V6_SEAL_SHA256.txt")


def verify_seal_v6():
    h = hashlib.sha256(open(DOC6, "rb").read()).hexdigest()
    if h not in open(SEAL6, encoding="utf-8").read():
        raise RuntimeError("ACCOUNT_C v6 policy file changed after sealing; refusing to load")
    return h


def make_v6(initial_balance=5000.0, currency="USD"):
    p = make_v5(initial_balance, currency)
    p.update(name="ACCOUNT_C_V6", max_open_plus_pending=6, danger_total=round(0.028 * initial_balance, 2))
    return p


def check_entry_v6(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, slow, funded, has_stop=True, has_max_hold=True, server_hour=12):
    return check_entry_v5(p, s, stop_pips, cost_pips, pipval_acct_per_001, notional_acct_per_001, slow, funded, has_stop, has_max_hold, server_hour)


def _tests_v6():
    p = make_v6(5000, "USD")
    base = dict(equity=5000, day_pnl=0, n_open_plus_pending=0, open_stop_risk=0, pending_stop_risk=0, floating_loss=0, realised_loss_cycle=0,
                open_pending_notional=0, realised_phase_profit=0, phase_target=400, trading_days_done=0)
    st = lambda **k: dict(base, **k)
    C = lambda s, slow=True, stop=350, cost=5: check_entry_v6(p, s, stop, cost, 0.10, 650, slow, False)
    return [p["danger_total"] == 140 and p["max_open_plus_pending"] == 6 and p["per_trade_max"] == 40,
            C(st(n_open_plus_pending=2, open_stop_risk=71, floating_loss=5)) == (0.01, None),       # v5 would refuse (120); v6 allows (140)
            C(st(n_open_plus_pending=3, open_stop_risk=106.5)) == (None, "RISK_BUDGET"),            # 140-106.5=33.5 < 35.5
            C(st(n_open_plus_pending=5, open_stop_risk=50), stop=100, cost=5) == (0.03, None),      # 6th position fits (3 x 10.5 <= 40 per trade)
            C(st(n_open_plus_pending=6, open_stop_risk=60), stop=100, cost=5) == (None, "MAX_POSITIONS"),
            C(st(equity=4790, n_open_plus_pending=5, open_stop_risk=50), stop=100, cost=5) == (None, "BRAKE_POSITION_LIMIT"),  # one brake -> max 5
            C(st(day_pnl=-100)) == (None, "DAILY_PAUSE"),
            make_v5(5000)["danger_total"] == 120 and make_v5(5000)["max_open_plus_pending"] == 3]      # v5 unchanged


if __name__ == "__main__":
    verify_seal_v6(); T6 = _tests_v6(); assert all(T6), [i for i, ok in enumerate(T6) if not ok]
    print("ACCOUNT_C_V6 seal", verify_seal_v6()[:8], "-", len(T6), "v6 checks pass")
    verify_seal_v5(); T5 = _tests_v5(); assert all(T5), [i for i, ok in enumerate(T5) if not ok]
    print("ACCOUNT_C_V5 seal", verify_seal_v5()[:8], "-", len(T5), "v5 checks pass")
    verify_seal_v4(); T4 = _tests_v4(); assert all(T4), [i for i, ok in enumerate(T4) if not ok]
    print("ACCOUNT_C_V4 seal", verify_seal_v4()[:8], "-", len(T4), "v4 checks pass")
    verify_seal_v3(); T3 = _tests_v3(); assert all(T3), [i for i, ok in enumerate(T3) if not ok]
    print("ACCOUNT_C_V3 seal", verify_seal_v3()[:8], "-", len(T3), "v3 checks pass")
    T2 = _tests_v2(); assert all(T2), [i for i, ok in enumerate(T2) if not ok]
    print("ACCOUNT_C_V2 seal", verify_seal_v2()[:8], "-", len(T2), "v2 checks pass")
    p = get_policy("ACCOUNT_C")
    assert check_order(p, 40, 1100, 0, 0, 0, 0, 0) is None                 # one EURUSD 0.01 now fits
    assert check_order(p, 60, 1100, 0, 0, 0, 0, 0) == "RISK_PER_TRADE"
    assert check_order(p, 40, 1100, 3, 120, 3300, 0, 0) == "MAX_POSITIONS"
    assert check_order(p, 40, 1100, 2, 120, 2200, 0, 0) == "AGGREGATE_RISK"
    assert check_order(p, 10, 3000, 2, 20, 2500, 0, 0) == "NOTIONAL_CAP"
    assert check_order(p, 10, 1000, 0, 0, 0, -100, -100) == "DAILY_PAUSE"
    assert check_order(p, 10, 1000, 0, 0, 0, 0, -300) == "OVERALL_SHUTDOWN"
    assert check_order(get_policy("P0"), 10, 1100, 0, 0, 0, 0, 0) == "NOTIONAL_CAP"
    print("ACCOUNT_C seal", verify_seal()[:8], "- 8 policy checks pass")

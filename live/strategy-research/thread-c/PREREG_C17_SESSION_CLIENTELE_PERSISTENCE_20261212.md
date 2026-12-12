# C17: FX session clientele persistence, Asia vs Europe/US (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-003 Search C priority "Asian-session decomposition"; analogue of Lou, Polk and Skouras (2019, "A tug of
war: overnight versus intraday expected returns") for FX. Logic: each session has a different clientele (Asian
exporters/importers and reserve managers vs European/US real money and funds). If a clientele's flow in a currency is
persistent over weeks, that currency's return in THAT session persists across days, while the other session may
partly offset it (tug of war).
Registry check: C10 family S used only the same day's Asia move; F7 time-of-day rules were unconditional per hour;
no test ranked currencies on their trailing session-specific returns.

Data: 17 pairs M15 BID from 2012. Sessions (UTC): ASIA 01:00-07:00 (01:00 bar open to 07:00 bar open), EUUS 07:00-19:45.
Per day and session, currency strength = mean signed log return over the 17 pairs containing it (as C16; computed
from bar opens only, no look-ahead). Signal on day d: sum of the currency's session strengths over the prior N
weekdays (N 10, 20), ranked across 8 currencies.
Trade on day d in session T (ASIA or EUUS): the available pair with the largest signal gap between base and quote,
direction persist (with the trailing session sign) or offset (against it). Signal session = traded session ("same")
or the other session ("cross": e.g. trailing ASIA strength traded in EUUS). Enter at session start, exit at session
end, stop 0.5 x daily ATR20; one trade per session per day.
Variants: N (10, 20) x traded session (ASIA, EUUS) x signal (same, cross) x direction (persist, offset) = 16. Holm over 16.
Note: ASIA entries at 01:00 sit at the edge of the no-trade window; costs use max(bar spread, table) x1 (stress x1.5)
and a survivor must be re-tested with 02:00 entry.
D 2012-2017, V 2018-2024, 2025+ sealed. Costs, sizing, gates as C10.

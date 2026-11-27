See ../DOCS/RESEARCH_EVIDENCE_SEEDS.md in the setup package. Because your session is isolated from parent folders, the same research seeds are reproduced below:

# TRILLZZ CLAUDE DUEL — EVIDENCE SEEDS (HYPOTHESES ONLY)

These are starting points for independent research, NOT verified profitable spot-forex strategies. Read the original source and document the precise mechanism before writing a strategy. Cite every borrowed claim, including date, market, timeframe, and limitations. Do not extrapolate from futures to a spot-funded account without testing. Research broadly beyond these sources.

1. Moskowitz, Ooi & Pedersen (2012), *Time Series Momentum*, Journal of Financial Economics. Reports time-series momentum in futures including currencies across decades. https://doi.org/10.1016/j.jfineco.2011.11.003. Candidate family: trend persistence vs transaction costs.
2. Ito & Hashimoto (2006), *Intraday Seasonality in Activities of the Foreign Exchange Markets*, NBER working paper 12413. Shows FX quote activity, spreads and volatility vary within trading days, including different trading centres. https://www.nber.org/papers/w12413. Candidate family: session transitions, but DST and broker timezone must be controlled.
3. Krohn et al., *Foreign Exchange Fixings and Returns around the Clock*, Journal of Finance (2024). Examines systematic price patterns around major FX fixing times. https://onlinelibrary.wiley.com/doi/10.1111/jofi.13306. Candidate family: fixing windows; requires timestamp calibration, fill realism and knowledge of source period.
4. Bank for International Settlements, *Triennial Survey April 2025*, https://www.bis.org/media-releases/20250930-global-fx-trading-hits-96-trillion-day-april-2025-and-otc-interest-rate-derivatives-surge-79 . Describes FX market structure and turnover, not a trade signal.
5. Bailey, Borwein, López de Prado & Zhu, *The Probability of Backtest Overfitting*, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2326253 . Explains why trying many configurations creates selection risk. Apply effective trials accounting and independent confirmation.

Additional research avenues to examine skeptically: volatility clustering; range/trend classification; session-conditioned returns; relative strength across currencies; economic release reactions with point-in-time consensus; carry only with actual historical funding/interest-rate data; microstructure only with available Bid+Ask tick history. Reject strategies requiring unavailable data rather than inventing proxies.

Research documentation for EACH distinct strategy: economic hypothesis; source link if research-driven; pair/timeframe; earliest-information timestamp; mathematical definition; entry/exit/stop; parameters with justification; expected failure regime; transaction cost sensitivity; unique implementation path; what would falsify the idea.

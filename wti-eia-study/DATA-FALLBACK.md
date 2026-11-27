# Quote coverage fallback

HistData returned no executable WTI bid/ask archives for January 2024 and January 2025, before any price-response scoring. Preserve the frozen signal, cost and eligibility rules and use January–December 2022 and 2023 if those months are available on the same feed. These are the latest candidate years on the provider's legacy WTI archive. Supersede only the dated cohorts in the original protocol. The two validation windows, if earned, are 2 January 2020 and 4 January 2021. Leave them unopened during development.

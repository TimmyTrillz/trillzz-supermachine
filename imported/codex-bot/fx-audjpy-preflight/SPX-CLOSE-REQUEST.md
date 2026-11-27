# Draft to Cboe Index Data or DataShop Support

**Subject** — Historical CGIF Main SPX cash-close messages for two 2024 sessions

Hello,

I’m doing private historical research and need to verify when the official S&P 500 cash close became available to a feed subscriber. Could you provide a two-session evaluation extract from CGIF Main, or tell me who can supply it?

- Tuesday, September 3, 2024, regular NYSE session with a 16:00 New York cash close
- Friday, November 29, 2024, early NYSE session with a 13:00 New York cash close

For each session, I need the original first non-indicative SPX cash-close message, any corrected or reissued closes through 18:00 New York, and the original UTC send time for each message. A decoded extract is fine if it preserves the original timestamp and message fields. In CGIF terms, I’m looking for symbol SPX, template 25 with status N and entry type 5, plus the close value, packet Sending Time in UTC and message sequence number or another record identifier. Please flag any fields with a different meaning in the 2024 archive, and indicate if the first non-indicative close came after 18:00 New York.

If the original packet timestamp is unavailable, an archived official-close publication or receipt record with a documented UTC timestamp would also help. Please identify what the timestamp measures and how the record distinguishes the official S&P 500 price-index close from indicative values or options settlement.

Can you confirm whether a two-date evaluation sample is available, whether it requires a license or fee, and which product preserves those fields for 2018–2024 if the check succeeds? The intended use is private backtesting and research, with no redistribution of the records. Please provide any applicable internal-use terms and the price before provisioning anything.

Thank you,

[Your name]

## Routing

Send to [Cboe DataShop Support](https://datashop.cboe.com/contactus-2) or Cboe Index Data at `IndexData@cboe.com`. For S&P DJI, send to `index_services@spglobal.com` and ask for the equivalent S&P DJI original publication log or a licensed archival feed with the fields above. [Cboe market data policies](https://cdn.cboe.com/resources/membership/Market_Data_Policies_july2026.pdf) · [S&P DJI contact](https://www.spglobal.com/spdji/en/contact-us/) · [CGIF feed specification](https://cdn.cboe.com/resources/membership/CBOEStreamingIndex-pdf.pdf)

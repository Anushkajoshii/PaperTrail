# Live speed, 3 Dec 2026

Ten real claims checked one after another through the public site
(https://papertrail-aj.vercel.app), with live web search (Tavily, trusted finance sites first)
and AI from Groq's free tier (gpt-oss-20b to extract, gpt-oss-120b to judge). Deployed commit
`53d281d`. End to end is the time from submitting the check to the browser seeing the result
(including polling every 1.5 s); server time is what the worker spent on the check.

| | p50 | p95 | max |
|---|---|---|---|
| End to end | 11.6 s | 27.9 s | 39.4 s |
| Server | 7.5 s | 24.6 s | 37.1 s |

- 10 of 10 checks completed. All 29 evidence sources came from live search; none was demo data.
- About 4,496 tokens and 3 AI calls per check (one claim each). Cost: $0 (Groq and Tavily free tiers).
- Evidence search is most of the time (59% of server time on average). The slowest check waited on a slow exchange page.

| Claim | Verdict | End to end (s) | Server (s) | Search rounds | Sources |
|---|---|---|---|---|---|
| Tata Motors ne pichle saal 300% return diya. | not verifiable | 13.8 | 7.5 | 2 | livemint.com, moneycontrol.com |
| Infosys shares gave 40% returns in 2024. | contradicted | 8.5 | 5.1 | 2 | business-standard.com, livemint.com, moneycontrol.com |
| Nifty 50 gave more than 8% returns in calendar year 2024. | supported | 39.4 | 37.1 | 1 | nsearchives.nseindia.com, business-standard.com, livemint.com |
| Reliance Industries crossed 20 lakh crore market cap in 2024. | supported | 11.2 | 4.3 | 1 | livemint.com, moneycontrol.com |
| HDFC Bank merged with HDFC Ltd in July 2023. | supported | 6.1 | 4.0 | 1 | archives.nseindia.com, nsearchives.nseindia.com, bseindia.com, moneycontrol.com |
| Sensex ne 2023 mein 80,000 cross kiya tha. | misleading | 8.1 | 4.5 | 1 | nsearchives.nseindia.com, bseindia.com, livemint.com, moneycontrol.com |
| Adani Enterprises share price fell more than 50% in February 2023. | not verifiable | 12.5 | 8.6 | 2 | bseindia.com, business-standard.com, livemint.com |
| TCS reported a net profit of over 12,000 crore in Q2 FY25. | supported | 10.2 | 7.4 | 1 | economictimes.indiatimes.com, bseindia.com, moneycontrol.com |
| Zomato stock doubled in 2024. | supported | 12.0 | 9.3 | 1 | livemint.com, moneycontrol.com |
| RBI cut the repo rate to 6.25% in February 2025. | supported | 12.2 | 9.1 | 1 | economictimes.indiatimes.com, business-standard.com, livemint.com |

## Four-claim post, 7 Dec 2026

The same setup, with one Hinglish post holding four claims (three facts and a return promise),
checked 5 times one after another:

> Tata Motors ne pichle saal 300% return diya. Sensex ne 2023 mein 80,000 cross kiya tha. RBI ne February 2025 mein repo rate 6.25% kar diya. Mere Telegram group mein guaranteed 5% har mahine milega.

| | p50 | p95 | max |
|---|---|---|---|
| End to end | 59.7 s | 69.9 s | 70.4 s |
| Server | 56.1 s | 62.5 s | 63.8 s |

- 5 of 5 completed with live sources; about 11,776 tokens and 6 AI calls per check.
- Most of the time is the judge step. Four claims need more tokens than Groq's free tier allows
  per minute (8,000), so the judge waits for the limit to reset. A paid tier or a smaller judge
  model would cut this; the free tier is a deliberate choice (zero cost).

| Run | End to end (s) | Server (s) | Research (s) | Judge (s) | Rulebook (s) | Verdicts |
|---|---|---|---|---|---|---|
| 1 | 70.4 | 57.4 | 29.2 | 16.6 | 10.7 | contradicted, contradicted, supported, misleading |
| 2 | 67.8 | 63.8 | 7.4 | 51.9 | 3.5 | contradicted, contradicted, supported, misleading |
| 3 | 55.5 | 52.8 | 10.3 | 32.8 | 8.7 | contradicted, contradicted, supported, contradicted |
| 4 | 57.3 | 55.3 | 7.1 | 39.9 | 7.7 | contradicted, contradicted, supported, misleading |
| 5 | 59.7 | 56.1 | 9.8 | 34.3 | 10.7 | contradicted, contradicted, supported, misleading |

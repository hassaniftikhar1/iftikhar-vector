# NVIDIA • a short event study

**12 October through 21 December 2026.** The 50 reported trading sessions are a small sample selected after observing market turbulence. This is separate from the seeded demo. No proprietary price file is distributed.

Using [Stock Analysis adjusted closes](https://stockanalysis.com/stocks/nvda/history/) and [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html), the adjusted EUR series fell 34.63%. The worst peak-to-trough loss was 45.53% from 13 October to 15 December. The high had not recovered by the end. On 21 December the regular USD close was $141.44.

Under fractional fills and 15 bp each side, €1,000 invested on the first close and sold on the last ended at €651.70. Three equal purchases on sessions 1, 22 and 43 with the same final liquidation ended at €888.71. Idle funds earned zero. The difference reflects this path and lower time invested, not evidence that periodic investment dominates.

## Median subsequent EUR return

Each cell gives return and usable count. The threshold is relative to the running high **inside this window**. Drop overlapping observations separately within each cell. The same shock can appear in several rows. The longest horizons of 60, 90, 180 and 365 trading sessions have zero observations. No interval estimate is warranted.

| Decline | 1 session | 5 | 10 | 30 |
|---|---:|---:|---:|---:|
| 5% | −0.77% (3) | −0.46% (2) | −0.95% (1) | −29.14% (1) |
| 10% | −5.28% (2) | −8.74% (1) | −19.56% (1) | −37.14% (1) |
| 15% | 3.32% (1) | −7.31% (1) | −17.92% (1) | −18.33% (1) |
| 20% | −1.17% (2) | −7.31% (1) | −17.92% (1) | −18.33% (1) |
| 25% | 0.96% (2) | −6.07% (1) | −5.89% (1) | — |
| 30% | −0.49% (3) | −1.23% (3) | −8.13% (2) | — |
| 40% | 15.75% (2) | 9.02% (2) | 7.65% (2) | — |
| 50% | — | — | — | — |

To reproduce with permitted data, sort the daily adjusted close and USD per EUR pairs by trading date, divide each adjusted close by its same-day FX rate, then pass the resulting sequence to quanth.research.events and draw. Terminal wealth is the average of final price divided by entry price across purchase dates, times €1,000 × 0.9985 / 1.0015. Historical adjustments may later change.

[NVIDIA's 17 November release](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/) reported $115.8bn quarterly sales, 103% year-over-year growth, 74.8% GAAP gross margin and $107.6bn Data Center revenue. That segment contributed roughly 93% of revenue. Strong sales and a severe equity drawdown coexisted. The sample cannot identify causal effects of export rules, competing chips, infrastructure spending or interest rates. A longer point-in-time comparison with sector and Nasdaq proxies and a valuation history remains outstanding. No robust rebound edge is established.

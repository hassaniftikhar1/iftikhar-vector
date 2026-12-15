# Research methodology

All calculations use the supplied records. Missing inputs remain missing. No result guarantees a return.

## Factors

Quality uses annual net income divided by year-end equity. Value uses operating cash flow less capital expenditure divided by price times reported shares. This is a cash-flow proxy and share counts can be stale. Growth uses the change between the latest two annual revenues. Momentum uses 252-session price change. Risk uses negative annualized daily volatility. Each factor is a percentile within the sector when at least three securities are present, otherwise the available universe. At least three valid factor observations are required. Ties use average rank. The weighted score is 30% quality, 25% value, 20% growth, 15% momentum and 10% risk. A composite requires all five factors. Comparisons depend on the imported universe and may be biased.

## Technical and portfolio measures

SMA uses trailing closes. EMA uses alpha 2/(period+1). RSI and ATR use Wilder smoothing. MACD uses 12 and 26 session EMAs with a 9 session signal. Bollinger bands use 20 closes and two population standard deviations. Volatility uses the sample standard deviation of daily returns times the square root of 252. Sharpe and Sortino use a zero risk-free rate and zero target respectively. Drawdown is the decline from a prior peak.

Portfolio accounting uses chronological FIFO lots, including trade fees. Cash flows are explicit. Portfolio risk aligns dates and applies current weights to historical daily returns with daily rebalancing and zero cash return. This proxy does not represent actual realised performance. Adjustment policies and incomplete history can affect results.

## Valuation and simulations

DCF discounts five years of user-supplied free cash flow to the firm and a perpetual terminal value. Equity value subtracts net debt. Value per share divides by shares outstanding. Discount must exceed terminal growth. Sensitivity varies growth and discount by two percentage points where valid. The inputs are assumptions and require independent verification.

Backtests use prior-close signals and execute at the next close with the specified basis-point cost. The first 200 closes provide warm-up. Buy-and-hold uses the same start and cost. No taxes, slippage beyond the cost input or separate dividends are modeled. Adjusted prices may incorporate corporate actions. A present-day universe introduces survivorship bias, and historical data may contain revisions.

Forecasts resample observed monthly log returns with replacement using 500 seeded paths. The 5th, 50th and 95th percentiles describe that model's outcomes. They do not capture regime changes or guarantee a range. Wealth projections compound monthly, apply annual fees and inflation, and increase contributions annually. Bear and bull use the base return minus and plus three percentage points, bounded by supported inputs.

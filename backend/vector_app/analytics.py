"""Transparent calculations. Inputs are ordered, positive daily closing prices."""
import math
import random
import statistics as stats


def returns(prices):
    return [b / a - 1 for a, b in zip(prices, prices[1:]) if a > 0]


def ema(values, period):
    if not values:
        return []
    alpha = 2 / (period + 1)
    result = [values[0]]
    for value in values[1:]:
        result.append(alpha * value + (1 - alpha) * result[-1])
    return result


def sma(values, period):
    if len(values) < period:
        return None
    return stats.mean(values[-period:])


def rsi(values, period=14):
    if len(values) <= period:
        return None
    changes = [b-a for a,b in zip(values, values[1:])]
    gain = sum(max(c, 0) for c in changes[:period]) / period
    loss = sum(max(-c, 0) for c in changes[:period]) / period
    for change in changes[period:]:
        gain = (gain * (period-1) + max(change, 0)) / period
        loss = (loss * (period-1) + max(-change, 0)) / period
    if loss == 0:
        return 50.0 if gain == 0 else 100.0
    return 100 - 100 / (1 + gain/loss)


def metrics(prices):
    if len(prices) < 2:
        return {}
    rs = returns(prices)
    vol = stats.stdev(rs) * math.sqrt(252) if len(rs) > 1 else None
    peak = prices[0]
    drawdown = 0.0
    for p in prices:
        peak = max(peak, p)
        drawdown = min(drawdown, p/peak-1)
    downside = math.sqrt(stats.mean(min(r, 0)**2 for r in rs)) * math.sqrt(252)
    macd = ema(prices, 12)[-1] - ema(prices, 26)[-1] if len(prices) >= 26 else None
    return {
        "return": prices[-1]/prices[0]-1,
        "volatility": vol,
        "max_drawdown": drawdown,
        "sharpe": stats.mean(rs)*252/vol if vol else None,
        "sortino": stats.mean(rs)*252/downside if downside else None,
        "sma20": sma(prices, 20), "sma50": sma(prices, 50),
        "sma200": sma(prices, 200), "rsi14": rsi(prices),
        "macd": macd,
        "momentum": prices[-1]/prices[-253]-1 if len(prices) >= 253 else None,
    }


def backtest(prices, strategy="sma200", cost_bps=10):
    """Signals use the previous close. Orders execute at the next close."""
    if len(prices) < 202:
        raise ValueError("At least 202 daily closes are required")
    if strategy not in ("hold", "sma200", "momentum"):
        raise ValueError("Unknown strategy")
    cost = cost_bps / 10000
    cash, shares, trades = 1.0, 0.0, 0
    equity = [1.0]
    for i in range(200, len(prices)):
        prior = prices[:i]
        invest = strategy == "hold" or (strategy == "sma200" and prior[-1] > sma(prior, 200)) or (strategy == "momentum" and prior[-1] > prior[-126])
        if invest and shares == 0:
            shares = cash / (prices[i] * (1+cost))
            cash = 0
            trades += 1
        elif not invest and shares > 0:
            cash = shares * prices[i] * (1-cost)
            shares = 0
            trades += 1
        equity.append(cash + shares*prices[i])
    result_metrics=metrics(equity)
    result_metrics["cagr"]=(equity[-1]/equity[0])**(252/(len(equity)-1))-1 if equity[-1]>0 else -1
    return {"equity": equity, "metrics": result_metrics, "trades": trades,
            "assumptions": "Long or cash, signal at prior close, execution at next close, costs per trade, no dividends or taxes unless already reflected in input prices. Final holdings marked to market."}


def dcf(fcf, growth, discount, terminal_growth, shares, net_debt=0):
    if fcf <= 0 or shares <= 0 or discount <= terminal_growth or discount <= 0 or growth <= -1:
        raise ValueError("Positive FCF and shares are required, with discount above terminal growth")
    projected = [fcf*(1+growth)**year for year in range(1, 6)]
    pv = sum(v/(1+discount)**i for i,v in enumerate(projected, 1))
    terminal = projected[-1]*(1+terminal_growth)/(discount-terminal_growth)
    enterprise = pv + terminal/(1+discount)**5
    return {"enterprise_value": enterprise, "equity_value": enterprise-net_debt,
            "value_per_share": (enterprise-net_debt)/shares, "projected_fcf": projected}


def percentile(values, p):
    s = sorted(values)
    pos = (len(s)-1)*p
    lo = int(pos)
    return s[lo] + (s[min(lo+1, len(s)-1)]-s[lo])*(pos-lo)


def forecast(dates, prices, years=5, simulations=500):
    monthly = {}
    for date, price in zip(dates, prices):
        monthly[date[:7]] = price
    closes = list(monthly.values())
    if len(closes) < 13:
        raise ValueError("At least 13 monthly closes are required")
    logs = [math.log(b/a) for a,b in zip(closes, closes[1:])]
    rng = random.Random(42)
    paths = [[prices[-1]] for _ in range(simulations)]
    for path in paths:
        for _ in range(years*12):
            path.append(path[-1]*math.exp(rng.choice(logs)))
    bands = [{"month": i, "p05": percentile([p[i] for p in paths], .05),
              "p50": percentile([p[i] for p in paths], .5),
              "p95": percentile([p[i] for p in paths], .95)}
             for i in range(0, years*12+1, 12)]
    return {"bands": bands, "observations": len(logs),
            "method": "Monthly historical log-return bootstrap with replacement. No regime changes, taxes or future guarantees."}


def wealth(initial, monthly, years, annual_return, inflation, fee, contribution_growth):
    if min(initial, monthly) < 0 or min(annual_return, inflation, contribution_growth) <= -1 or not 0 <= fee < 1:
        raise ValueError("Invalid projection assumptions")
    rate = ((1+annual_return)*(1-fee))**(1/12)-1
    balance, contributed = initial, initial
    points = [{"year": 0, "value": balance, "real": balance, "contributed": contributed}]
    for year in range(1, years+1):
        contribution = monthly*(1+contribution_growth)**(year-1)
        for _ in range(12):
            balance = balance*(1+rate) + contribution
            contributed += contribution
        points.append({"year": year, "value": balance, "real": balance/(1+inflation)**year,
                       "contributed": contributed})
    return points


def finite_positive(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def ohlc_indicators(bars, period=14):
    if len(bars)<period*2 or any(any(b.get(k) is None for k in ("high","low","close")) for b in bars):
        return {"atr14":None,"adx14":None}
    tr=[]; plus=[]; minus=[]
    for a,b in zip(bars,bars[1:]):
        up=b["high"]-a["high"]; down=a["low"]-b["low"]
        tr.append(max(b["high"]-b["low"],abs(b["high"]-a["close"]),abs(b["low"]-a["close"])))
        plus.append(up if up>down and up>0 else 0)
        minus.append(down if down>up and down>0 else 0)
    def smooth(values):
        result=[sum(values[:period])]
        for value in values[period:]:
            result.append(result[-1]-result[-1]/period+value)
        return result
    trs,ps,ms=smooth(tr),smooth(plus),smooth(minus)
    dx=[100*abs(p-m)/(p+m) if p+m else 0 for p,m in zip(ps,ms)]
    adx=None
    if len(dx)>=period:
        adx=sum(dx[:period])/period
        for d in dx[period:]:
            adx=(adx*(period-1)+d)/period
    return {"atr14":trs[-1]/period,"adx14":adx}


def extended_metrics(bars):
    prices=[b["close"] for b in bars]
    result=metrics(prices)
    if not result:
        return result
    result.update(ohlc_indicators(bars))
    result.update({"sma100":sma(prices,100),"ema12":ema(prices,12)[-1],
                   "ema26":ema(prices,26)[-1],"ema50":ema(prices,50)[-1] if len(prices)>=50 else None})
    if len(prices)>=20:
        mid=sma(prices,20); sd=stats.pstdev(prices[-20:])
        result.update({"bollinger_upper":mid+2*sd,"bollinger_lower":mid-2*sd})
    else:
        result.update({"bollinger_upper":None,"bollinger_lower":None})
    if len(prices)>=35:
        fast,slow=ema(prices,12),ema(prices,26)
        line=[a-b for a,b in zip(fast,slow)][25:]
        signal=ema(line,9)[-1]
        result.update({"macd_signal":signal,"macd_histogram":line[-1]-signal})
    else:
        result.update({"macd_signal":None,"macd_histogram":None})
    return result


def portfolio_risk(positions, histories, total):
    """Fixed-current-weight, daily rebalanced historical risk proxy."""
    if not positions or not total or total<=0 or any(not h for h in histories):
        return None
    if any(p.get("market_value") is None for p in positions):
        return None
    series=[{b["day"]:b["close"] for b in h} for h in histories]
    dates=sorted(set.intersection(*(set(s) for s in series)))
    if len(dates)<21:
        return None
    daily=[returns([s[d] for d in dates]) for s in series]
    weights=[p["market_value"]/total for p in positions]
    combined=[sum(w*r[i] for w,r in zip(weights,daily)) for i in range(len(dates)-1)]
    equity=[1.0]
    for r in combined:
        equity.append(equity[-1]*(1+r))
    correlations=[]
    for i,a in enumerate(daily):
        row=[]
        for b in daily:
            row.append(stats.correlation(a,b) if stats.stdev(a)>0 and stats.stdev(b)>0 else None)
        correlations.append(row)
    return {"metrics":metrics(equity),"symbols":[p["symbol"] for p in positions],
            "correlation":correlations,"observations":len(combined),
            "method":"Current weights applied to aligned daily closes with daily rebalancing and cash earning zero. This is a risk proxy, not realised portfolio performance."}

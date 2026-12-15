"""Research inputs and cross-sectional scoring with explicit data coverage."""
import hashlib
import math
import random
from datetime import date, timedelta
from functools import lru_cache

from . import analytics

WEIGHTS = {"quality": .30, "value": .25, "growth": .20, "momentum": .15, "risk": .10}
ANCHORS = {"AAPL":185, "MSFT":410, "NVDA":120, "AMZN":180, "GOOGL":165, "META":490,
           "JPM":210, "V":280, "JNJ":150, "XOM":110, "WMT":65, "CAT":340}


@lru_cache(maxsize=256)
def demo_bars(ticker, day):
    if ticker not in ANCHORS:
        return []
    seed = int(hashlib.sha256(ticker.encode()).hexdigest()[:12],16)
    rng = random.Random(seed)
    dates = []
    current = date.fromisoformat(day)
    while len(dates) < 800:
        if current.weekday() < 5:
            dates.append(current.isoformat())
        current -= timedelta(days=1)
    dates.reverse()
    prices = [100.0]
    for i in range(1,len(dates)):
        prices.append(prices[-1]*math.exp(.00035 + .0005*math.sin(i/35+seed%9) + rng.gauss(0,.012)))
    scale=ANCHORS[ticker]/prices[-1]
    return [{"day":d,"close":round(p*scale,4),"volume":None,"source":"Synthetic demo",
             "adjustment":"synthetic","open":round(prices[max(0,i-1)]*scale,4),
             "high":round(max(p,prices[max(0,i-1)])*1.003*scale,4),
             "low":round(min(p,prices[max(0,i-1)])*.997*scale,4)} for i,(d,p) in enumerate(zip(dates,prices))]


def demo_facts(ticker):
    if ticker not in ANCHORS:
        return None
    n=list(ANCHORS).index(ticker)
    revenue=100e9*(1+n*.19)
    income=revenue*(.13+n*.008)
    fcf=revenue*(.16+n*.004)
    shares=(revenue/8)/ANCHORS[ticker]
    return {"source":"Synthetic demo","retrieved_at":None,"metrics":{
        "revenue":[{"value":revenue,"end":"2025-12-31"},{"value":revenue/(1.04+n*.007),"end":"2024-12-31"}],
        "net_income":[{"value":income,"end":"2025-12-31"}],
        "operating_cash_flow":[{"value":fcf*1.25,"end":"2025-12-31"}],
        "capital_expenditure":[{"value":fcf*.25,"end":"2025-12-31"}],
        "equity":[{"value":income/(.14+n*.01),"end":"2025-12-31"}],
        "shares":[{"value":shares,"end":"2025-12-31"}], "assets":[]},
    }


def financial_inputs(facts, price):
    if not facts:
        return {}
    m=facts.get("metrics",{})
    def first(key):
        return m.get(key,[None])[0] if m.get(key) else None
    def val(key):
        item=first(key)
        return item.get("value") if item else None
    revenue, income, equity = val("revenue"), val("net_income"), val("equity")
    cfo, capex, shares = val("operating_cash_flow"), val("capital_expenditure"), val("shares")
    revs=m.get("revenue",[])
    fcf=cfo-capex if cfo is not None and capex is not None else None
    cap=price*shares if price and shares and shares > 0 else None
    same=lambda *keys: all(first(k) for k in keys) and len({first(k)["end"] for k in keys})==1
    return {"revenue":revenue,"net_income":income,"fcf":fcf if same("operating_cash_flow","capital_expenditure") else None,
            "roe":income/equity if same("net_income","equity") and equity and equity>0 else None,
            "growth":revs[0]["value"]/revs[1]["value"]-1 if len(revs)>1 and revs[1]["value"]>0 else None,
            "fcf_yield":fcf/cap if fcf is not None and same("operating_cash_flow","capital_expenditure") and cap else None,
            "earnings_yield":income/cap if income is not None and cap else None,"shares":shares}


def score_universe(records):
    """Percentiles within sectors of at least three, otherwise across covered securities."""
    raw={}
    for r in records:
        f=r.get("financial",{}); m=r.get("metrics",{})
        raw[r["symbol"]]={"quality":f.get("roe"),"value":f.get("fcf_yield"),"growth":f.get("growth"),
                          "momentum":m.get("momentum"),"risk":-m["volatility"] if m.get("volatility") is not None else None}
    for r in records:
        values=raw[r["symbol"]]
        group=[x for x in records if x["sector"]==r["sector"]]
        if len(group)<3:
            group=records
        parts={}
        for factor,value in values.items():
            peers=[raw[x["symbol"]][factor] for x in group if raw[x["symbol"]][factor] is not None]
            if value is None or len(peers)<3:
                parts[factor]=None
            else:
                below=sum(v<value for v in peers)
                ties=sum(v==value for v in peers)
                parts[factor]=100*(below+(ties-1)/2)/(len(peers)-1)
        coverage=sum(WEIGHTS[k] for k,v in parts.items() if v is not None)
        r["score_parts"]=parts
        r["coverage"]=coverage
        r["score"]=sum(WEIGHTS[k]*v for k,v in parts.items()) if coverage>0.999 else None
        r["comparison"]="sector" if len([x for x in records if x["sector"]==r["sector"]])>=3 else "universe"
    return sorted(records,key=lambda r: (r["score"] is None, -(r["score"] or 0),r["symbol"]))

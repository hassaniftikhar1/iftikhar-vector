"""Independent limits for long-only paper units. Trade values in EUR."""
from math import isfinite
from statistics import stdev
from .feeds import SECTORS,STOCKS
from .research import returns,corr

LIMITS=dict(position=.15,sector=.35,risk=.005,daily=.02,weekly=.05,drawdown=.10)

def breaker(nav,curve,limits=LIMITS):
    if not isfinite(nav) or nav<=0:
        raise ValueError('Invalid NAV')
    for name,base in [('daily',curve[-1]),('weekly',curve[max(0,len(curve)-5)]),('drawdown',max(curve))]:
        if nav<=base*(1-limits[name]):
            return name+' loss limit'
    return ''

def approve(s,nav,cash,book,hist,volume,fee,limits=LIMITS):
    if s not in STOCKS or not all(isfinite(a) and a>=0 for a in [cash,nav,volume,fee,*book.values()]):
        raise ValueError('Risk input rejected')
    if volume<1e6 or s in book:
        return 0
    r=returns(hist[s][-61:])
    sd=stdev(r)
    if not isfinite(sd) or sd<1e-6 or sd>.10 or abs(r[-1])>.20:
        return 0
    overlap=sum(book[k]/nav*max(0,corr(r,returns(hist[k][-61:])) or 0) for k in book)
    used=sum(v for k,v in book.items() if SECTORS[k]==SECTORS[s])
    budget=nav*limits['risk']/(max(2*sd,.03)+2*fee)/(1+overlap)
    cap=min(cash/(1+fee),nav*limits['position'],nav*limits['sector']-used,budget,volume*.0001)
    return max(0,cap*(1-2*fee)) if cap>=5 else 0

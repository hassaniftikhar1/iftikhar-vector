"""One-time allocation at forward boundary. No optimization on forward data."""
from statistics import fmean, stdev, covariance
from math import sqrt
from .research import returns,stats
from .feeds import STOCKS

def allocations(x,start):
    r=[returns(x[s][start-127:start]) for s in STOCKS]
    n=len(r)
    cov=[[covariance(a,b) for b in r] for a in r]
    inv=[1/max(1e-8,stdev(a)) for a in r]
    equal=[1/n]*n
    w=equal.copy()
    # Frank-Wolfe on the long-only simplex with diminishing step.
    for j in range(300):
        marginal=[sum(a*b for a,b in zip(row,w)) for row in cov]
        k=marginal.index(min(marginal))
        step=2/(j+2)
        w=[a*(1-step)+step*(i==k) for i,a in enumerate(w)]
    return {'Equal 20':equal,'Inverse vol':[a/sum(inv) for a in inv],'Min variance':w}

def compare(x,start,fee):
    rows=[]
    for name,w in allocations(x,start).items():
        gross=[sum(a*x[k][i]/x[k][start] for a,k in zip(w,STOCKS)) for i in range(start,len(x['SPY']))]
        curve=[1]+[v/(1+fee) for v in gross]
        curve[-1]*=1-fee
        rows.append(dict(name=name,trades=2*sum(v>0 for v in w),gross=gross[-1]-1,
                        validation=None,curve=curve,weights=dict(zip(STOCKS,w)),**stats(curve)))
    return rows

def relative(rows):
    b=returns(next(row['curve'] for row in rows if row['name']=='SPY'))
    for row in rows:
        a=returns(row['curve'])
        diff=[u-v for u,v in zip(a,b)]
        beta=covariance(a,b)/stdev(b)**2 if stdev(b) else None
        row.update(beta=beta,alpha=252*(fmean(a)-beta*fmean(b)) if beta is not None else None,
                   tracking=stdev(diff)*sqrt(252),information=fmean(diff)*sqrt(252)/stdev(diff) if stdev(diff) else None)

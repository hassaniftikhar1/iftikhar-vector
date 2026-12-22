"""Pure functions. All model inputs are chronological EUR total-return proxies."""
from math import exp, log, sqrt, isfinite
from statistics import fmean as avg, stdev, correlation, median
from random import Random

HORIZONS = [1,5,10,20,60,120,250]
LEVELS = [5,10,15,20,25,30,40,50]
WINDOWS = [1,5,10,30,60,90,180,365]

def returns(x):
    return [b/a-1 for a,b in zip(x,x[1:])]

def quant(x,p):
    x=sorted(x)
    i=(len(x)-1)*p
    j=int(i)
    return x[j]+(i-j)*(x[min(j+1,len(x)-1)]-x[j])

def draw(x):
    high=x[0]
    out=[]
    for v in x:
        high=max(high,v)
        out.append(v/high-1)
    return out

def corr(x,y):
    return correlation(x,y) if stdev(x) and stdev(y) else None

def stats(x):
    r=returns(x)
    sd=stdev(r)
    d=draw(x)
    duration=age=0
    for v in d:
        age=age+1 if v<0 else 0
        duration=max(age,duration)
    downside=sqrt(avg(min(v,0)**2 for v in r))
    annual=(x[-1]/x[0])**(252/len(r))-1
    data=dict(net=x[-1]/x[0]-1,cagr=annual,vol=sd*sqrt(252),dd=min(d),
              duration=duration,sharpe=avg(r)*sqrt(252)/sd if sd else None,
              sortino=avg(r)*sqrt(252)/downside if downside else None,
              calmar=annual/-min(d) if min(d)<0 else None)
    for p in (95,99):
        cutoff=quant(r,1-p/100)
        data['var'+str(p)]=-cutoff
        data['es'+str(p)]=-avg(v for v in r if v<=cutoff)
    return data

def events(x):
    d=draw(x)
    result=[]
    rng=Random(311)
    for pct in LEVELS:
        crossings=[i for i in range(1,len(x)) if d[i]<=-pct/100+1e-12<d[i-1]]
        for h in WINDOWS:
            sample=[]
            next_free=0
            for i in crossings:
                if i>=next_free and i+h<len(x):
                    sample.append(x[i+h]/x[i]-1)
                    next_free=i+h
            ci=None
            if len(sample)>=8:
                boot=[median(rng.choices(sample,k=len(sample))) for _ in range(400)]
                ci=[quant(boot,p) for p in (.025,.975)]
            result.append(dict(drop=pct,h=h,n=len(sample),crossings=len(crossings),
                         med=median(sample) if sample else None,low=quant(sample,.1) if sample else None,ci=ci))
    return result

def forecast(x,paths=1200):
    rng=Random(741)
    r=returns(x[-757:])
    sims={h:[] for h in HORIZONS}
    worst=[]
    for _ in range(paths):
        v=peak=1
        dd=0
        for day in range(1,251):
            if day%5==1:
                start=rng.randrange(len(r)-4)
            v*=1+r[start+(day-1)%5]
            peak=max(v,peak)
            dd=min(dd,v/peak-1)
            if day in sims:
                sims[day].append(v-1)
        worst.append(dd)
    return [dict(h=h,up=avg(z>0 for z in a),down=avg(z<0 for z in a),
                 crash=avg(z<=-.1 for z in a),rise=avg(z>=.1 for z in a),
                 mean=avg(a),sd=stdev(a),lo=quant(a,.05),mid=median(a),hi=quant(a,.95))
            for h,a in sims.items()],avg(z<=-.1 for z in worst),sorted(sims[20])

def technical(x):
    def ema(n):
        y=[x[0]]
        for v in x[1:]:
            y.append(y[-1]+(v-y[-1])*2/(n+1))
        return y[-1]
    r=returns(x)
    gains=sum(max(v,0) for v in r[-14:])
    scale=sum(abs(v) for v in r[-14:])
    m=avg(x[-20:])
    s=stdev(x[-20:])
    t={f'SMA {n}':avg(x[-n:]) for n in (20,50,100,200)}
    t.update({f'EMA {n}':ema(n) for n in (9,21,50,200)})
    t.update({'RSI 14 (simple %)':100*gains/scale if scale else 50,
              'MACD':ema(12)-ema(26),'Band low':m-2*s,'Band high':m+2*s,
              'Z score':(x[-1]-m)/s if s else 0,'20d floor':min(x[-20:]),
              '20d ceiling':max(x[-20:]),'Log return':log(x[-1]/x[-2]),
              'Lag 1 correlation':corr(r[1:],r[:-1])})
    return t

def walk(x):
    # Prequential logistic regression with bounded, volatility-scaled inputs.
    w=[0.0]*4
    r=returns(x)
    pred=[.5]*len(x)
    scores=[]
    def prob(f):
        return 1/(1+exp(-sum(a*b for a,b in zip(w,f))))
    for i in range(20,len(x)):
        s=max(.001,stdev(r[i-20:i]))
        f=[1]+[max(-3,min(3,(x[i]/x[i-n]-1)/(s*sqrt(n)))) for n in (1,5,20)]
        pred[i]=prob(f)
        if i<len(r):
            y=int(r[i]>0)
            if i>=200:
                scores.append((pred[i],y))
            for j in range(len(w)):
                w[j]+=.015*((y-pred[i])*f[j]-.01*w[j])
    def metrics(pairs):
        tp=sum(p>=.5 and y for p,y in pairs)
        precision=tp/max(1,sum(p>=.5 for p,y in pairs))
        recall=tp/max(1,sum(y for p,y in pairs))
        return dict(n=len(pairs),accuracy=avg((p>=.5)==y for p,y in pairs),
                    brier=avg((p-y)**2 for p,y in pairs),
                    loss=-avg(log(max(1e-14,p if y else 1-p)) for p,y in pairs),
                    precision=precision,recall=recall,f1=2*tp/max(1,sum((p>=.5)+y for p,y in pairs)))
    return pred,dict(validation=metrics(scores[:len(scores)//2]),forward=metrics(scores[len(scores)//2:]),
                     weights=w,prob=pred[-1])

def signals(x):
    pred,model=walk(x)
    rules={k:[False]*len(x) for k in ('Trend','Momentum','Reversion','Breakout','Logistic','Low vol')}
    for i in range(200,len(x)):
        last=x[i-19:i+1]
        flags=[x[i]>avg(x[i-199:i+1]),x[i]>x[i-60],x[i]<avg(last)-stdev(last),
               x[i]>max(x[i-20:i]),pred[i]>.55,stdev(returns(last))<.015]
        for k,b in zip(rules,flags):
            rules[k][i]=b
    return rules,model

def replay(x,flags,start,end,cost):
    # Signal at t-1, trade at close t, first exposure t to t+1.
    cash=1.
    units=0.
    turns=0
    curve=[1.]
    for i in range(start,end+1):
        want=flags[i-1] and i<end
        if want and not units:
            units=cash/(x[i]*(1+cost))
            cash=0.
            turns+=1
        elif not want and units:
            cash=units*x[i]*(1-cost)
            units=0.
            turns+=1
        curve.append(cash+units*x[i])
    return curve,turns

def study(x,cost):
    rules,model=signals(x)
    split=201+(len(x)-201)//2
    table=[]
    for name,f in {**rules,'Hold':[True]*len(x),'Cash':[False]*len(x),
                   'Periodic':[True]*len(x)}.items():
        def run(a,b,c):
            if name!='Periodic':
                return replay(x,f,a,b,c)
            n=(b-a-1)//21+1
            q=spent=0
            curve=[1.]
            for i in range(a,b+1):
                if (i-a)%21==0 and i<b:
                    q+=1/(n*x[i]*(1+c))
                    spent+=1/n
                curve.append(1-spent+q*x[i]*(1-c if i==b else 1))
            return curve,n+1
        v,_=run(201,split-1,cost)
        test,count=run(split,len(x)-1,cost)
        gross,_=run(split,len(x)-1,0)
        table.append(dict(name=name,validation=stats(v)['sharpe'],gross=gross[-1]-1,
                          trades=count,curve=test,**stats(test)))
    return table,model,split

def dcf(fcf,growth,rate,terminal,shares,debt):
    if not all(map(isfinite,[fcf,growth,rate,terminal,shares,debt])) or not (
            fcf>0 and shares>0 and -1<growth<=2 and 0<rate<=1 and -1<terminal<rate):
        raise ValueError('Check cash flow, shares and discount spread')
    flows=[fcf*((1+growth)/(1+rate))**i for i in range(1,6)]
    return (sum(flows)+flows[-1]*(1+terminal)/(rate-terminal)-debt)/shares

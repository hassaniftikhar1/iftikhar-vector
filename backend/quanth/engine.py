from contextlib import contextmanager, closing
import json, os, sqlite3, threading, time, logging, hashlib
from datetime import datetime
from pathlib import Path
from statistics import fmean as avg,stdev
from math import sqrt,isfinite
from . import portfolio, alerts
from . import feeds as F, research as R, risk
from .feeds import STOCKS,ALL,SECTORS,NY

def encode(v):
    return json.dumps(v,allow_nan=False,separators=(',',':'))

def series(d):
    return {s:[v[3]/fx for v,fx in zip(rows,d['fx'])] for s,rows in d['bars'].items()}

def screen(x,spy,cost):
    # Predeclared rule only. HAC-style variability bound on paired active returns.
    flags=[False]*len(x)
    for i in range(199,len(x)):
        flags[i]=x[i]>avg(x[i-199:i+1])
    v,_=R.replay(x,flags,201,len(x)-1,cost)
    b,_=R.replay(spy,[True]*len(x),201,len(x)-1,cost)
    active=[a-b for a,b in zip(R.returns(v),R.returns(b))]
    mu=avg(active)
    n=len(active)
    z=[a-mu for a in active]
    var=avg(a*a for a in z)+2*sum((1-j/6)*sum(a*b for a,b in zip(z,z[j:]))/n for j in range(1,6))
    hurdle=mu-3*sqrt(max(0,var)/n)
    return hurdle if n>=252 and flags[-1] and v[-1]>1 and v[-1]>b[-1] and (
        (R.stats(v)['sharpe'] or 0)>(R.stats(b)['sharpe'] or 0)) else None

def decide(d,x,fee,demo):
    result={}
    for s in STOCKS:
        edge=screen(x[s],x['SPY'],fee)
        if demo:
            edge=x[s][-1]/avg(x[s][-200:])-1
        if edge is not None and isfinite(edge) and edge>0:
            result[s]=edge
    return sorted(result,key=result.get,reverse=True)

def initial(capital):
    return dict(cash=capital,book={},curve=[capital],dates=[],orders=[],pending=[],halt='',fees=0)

def step(p,d,x,i,targets,fee,limits=risk.LIMITS):
    day=d['days'][i]
    if p['dates'] and day<=p['dates'][-1]:
        raise ValueError('Duplicate session')
    if p['dates'] and p['dates'][-1]!=d['days'][i-1]:
        raise ValueError('Missed session • manual reconciliation required')
    if len(set(targets))!=len(targets) or not set(targets)<=set(STOCKS):
        raise ValueError('Invalid signal')
    book=p['book']
    for k in book:
        book[k]*=x[k][i]/x[k][i-1]
    def nav():
        return p['cash']+sum(book.values())
    def fill(k,amount):
        charge=abs(amount)*fee
        p['cash']-=amount+charge
        p['fees']+=charge
        p['orders'].append(dict(day=day,ticker=k,side='Buy' if amount>0 else 'Sell',
                           value=abs(amount),fee=charge,price=x[k][i],units=abs(amount)/x[k][i]))
    p['halt']=p['halt'] or risk.breaker(nav(),p['curve'],limits)
    if not p['halt'] and p['dates']:
        if any(abs(x[k][i]/x[k][i-1]-1)>.2 for k in set(book)|set(p['pending'])):
            raise ValueError('Review price gap before execution')
        for k in list(book):
            if k not in p['pending']:
                fill(k,-book.pop(k))
        hist={k:r[:i+1] for k,r in x.items()}
        for k in p['pending']:
            amount=risk.approve(k,nav(),p['cash'],book,hist,d['bars'][k][i][4]*x[k][i],fee,limits)
            if amount and not risk.breaker(nav()-fee*amount,p['curve'],limits):
                fill(k,amount)
                book[k]=amount
    p['halt']=p['halt'] or risk.breaker(nav(),p['curve'],limits)
    p['pending']=targets if not p['halt'] else []
    p['dates'].append(day)
    p['curve'].append(nav())

def simulate(d,capital,fee,limits=risk.LIMITS):
    x=series(d)
    p=initial(capital)
    for i in range(len(d['days'])-126,len(d['days'])):
        ranked=sorted(((x[k][i]/avg(x[k][i-199:i+1])-1,k) for k in STOCKS),reverse=True)
        step(p,d,x,i,[k for a,k in ranked if a>0],fee,limits)
    return p

def analysis(d,s,fee):
    x=series(d)
    a=x[s]
    table,model,start=R.study(a,fee)
    forecast,breach,dist=R.forecast(a)
    for k in ['SPY','QQQ','SOXX','NVDA']:
        curve,count=R.replay(x[k],[True]*len(a),start,len(a)-1,fee)
        table.append(dict(name=k,trades=count,gross=x[k][-1]/x[k][start]-1,validation=None,curve=curve,**R.stats(curve)))
    table.extend(portfolio.compare(x,start,fee))
    portfolio.relative(table)
    rets={k:R.returns(v[-61:]) for k,v in x.items()}
    trend=x['SPY'][-1]/avg(x['SPY'][-200:])-1
    return dict(symbol=s,dates=d['days'],fx=d['fx'][-1],ohlc=d['bars'][s],prices=a,dd=R.draw(a),
        stats=R.stats(a),technical=R.technical(a),forecast=forecast,breach=breach,dist=dist,
        model=model,study=table,start=start,events=R.events(a),regime='Uptrend' if trend>.03 else 'Downtrend' if trend<-.03 else 'Range',
        market=[dict(ticker=k,usd=d['bars'][k][-1][3],eur=x[k][-1],change=rets[k][-1],
                     month=x[k][-1]/x[k][-21]-1,vol=stdev(rets[k])*sqrt(252),corr=R.corr(rets[k],rets[s])) for k in ALL])

class Lab:
    def __init__(self,path=None,mode=None):
        self.mode=mode or os.getenv('QUANTH_MODE','demo')
        if self.mode not in ('demo','market'):
            raise ValueError('Choose demo or market')
        self.cap=int(os.getenv('QUANTH_EUR','1000'))
        self.fee=float(os.getenv('QUANTH_BPS','15'))/10000
        if self.cap not in (500,1000,2500,5000,10000,25000,100000) or not 0<=self.fee<=.02:
            raise ValueError('Invalid scenario')
        self.limits={k:float(os.getenv('QUANTH_'+k.upper(),str(v))) for k,v in risk.LIMITS.items()}
        if any(not 0<v<=risk.LIMITS[k] for k,v in self.limits.items()):
            raise ValueError('Limits can only be tightened')
        self.path=Path(path or os.getenv('QUANTH_DB','data/local/quanth.db'))
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.key=f'{self.mode}-{self.cap}-{self.fee}-{encode(self.limits)}'
        self.busy=threading.Lock()
        self.stopped=threading.Event()
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS state(id TEXT PRIMARY KEY, payload TEXT);
            CREATE TABLE IF NOT EXISTS runs(id TEXT, day TEXT, report TEXT, PRIMARY KEY(id,day));
            CREATE TABLE IF NOT EXISTS audit(id TEXT, at TEXT, message TEXT);
            CREATE TABLE IF NOT EXISTS controls(mode TEXT PRIMARY KEY, paused INTEGER);
            """)
        if self.mode=='demo' and not self.read():
            self.run()
    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path,timeout=10)) as db, db:
            yield db
    def read(self):
        with self.db() as db:
            row=db.execute('SELECT payload FROM state WHERE id=?',(self.key,)).fetchone()
            return json.loads(row[0]) if row else None
    def pause(self,value):
        with self.db() as db:
            db.execute('INSERT OR REPLACE INTO controls VALUES(?,?)',(self.mode,int(value)))
            self.log(db,'Paused' if value else 'Resumed')
    def paused(self,db):
        return bool(db.execute('SELECT 1 FROM controls WHERE mode=? AND paused=1',(self.mode,)).fetchone())
    def log(self,db,msg):
        db.execute('INSERT INTO audit VALUES(?,?,?)',(self.key,datetime.now(NY).isoformat(),msg))
    def notify(self,msg):
        if self.mode=='market':
            for provider in alerts.deliver('QUANTH paper • '+msg):
                with self.db() as db:
                    self.log(db,provider+' notification failed')
    def run(self):
        if not self.busy.acquire(False):
            return
        try:
            with self.db() as db:
                if self.paused(db):
                    return
            demo=self.mode=='demo'
            d=F.demo() if demo else F.market(datetime.now(NY))
            day=d['days'][-1]
            old=self.read()
            if old and day==old[0]['days'][-1]:
                with self.db() as db:
                    self.log(db,'Checked • no new completed session')
                return
            x=series(d)
            p=simulate(d,self.cap,self.fee,self.limits) if demo else old[1] if old else initial(self.cap)
            if not demo:
                if old and old[0]['days'][-1]!=d['days'][-2]:
                    raise ValueError('Missed session • manual reconciliation required')
                step(p,d,x,len(x['SPY'])-1,decide(d,x,self.fee,False),self.fee,self.limits)
            report=dict(source=d['source'],day=day,nav=p['curve'][-1],cash=p['cash'],halt=p['halt'],
                        daily=p['curve'][-1]/p['curve'][-2]-1,weekly=p['curve'][-1]/p['curve'][max(0,len(p['curve'])-6)]-1 if len(p['curve'])>=6 else None,
                        monthly=p['curve'][-1]/p['curve'][-22]-1 if len(p['curve'])>=22 else None,
                        fills=[o['ticker'] for o in p['orders'] if o['day']==day],pending=p['pending'],
                        dataHash=hashlib.sha256(encode(d).encode()).hexdigest(),
                        version='trend-1',nvda20=R.forecast(x['NVDA'])[0][3])
            with self.db() as db:
                db.execute('BEGIN IMMEDIATE')
                if self.paused(db) or db.execute('SELECT 1 FROM runs WHERE id=? AND day=?',(self.key,day)).fetchone():
                    return
                db.execute('INSERT OR REPLACE INTO state VALUES(?,?)',(self.key,encode([d,p])))
                db.execute('INSERT INTO runs VALUES(?,?,?)',(self.key,day,encode(report)))
                self.log(db,p['halt'] or 'Saved paper close '+day)
            moves=[k for k in STOCKS if abs(x[k][-1]/x[k][-2]-1)>=.05]
            unusual=[k for k in STOCKS if d['bars'][k][-1][4]>2*avg(v[4] for v in d['bars'][k][-21:-1])]
            self.notify(f"{day} • {p['halt'] or 'Close recorded'} • Fills {report['fills']} • EUR moves ≥5% {moves} • Volume >2× {unusual}")
            if not demo and os.getenv('QUANTH_ASTRA')=='1':
                try:
                    report['commentary']=F.explain({k:report[k] for k in ('day','source','nvda20')})
                    with self.db() as db:
                        db.execute('UPDATE runs SET report=? WHERE id=? AND day=?',(encode(report),self.key,day))
                except Exception:
                    with self.db() as db:
                        self.log(db,'Astra unavailable • report saved without commentary')
        except Exception as e:
            with self.db() as db:
                db.execute('INSERT OR REPLACE INTO controls VALUES(?,1)',(self.mode,))
                self.log(db,'Suspended • '+(str(e)[:110] if type(e) is ValueError and str(e).startswith(('Missing IEX','Missed session','Stale trading','Review price')) else type(e).__name__))
            self.notify('Checks suspended. Inspect the local audit log.')
        finally:
            self.busy.release()
    def view(self,s='NVDA'):
        with self.db() as db:
            view=dict(mode=self.mode,capital=self.cap,fee=self.fee,limits=self.limits,paused=self.paused(db),
                astra=self.mode=='market' and os.getenv('QUANTH_ASTRA')=='1' and bool(os.getenv('OPENAI_API_KEY')),
                reports=[json.loads(r[0]) for r in db.execute('SELECT report FROM runs WHERE id=? ORDER BY day DESC LIMIT 30',(self.key,))],
                log=db.execute('SELECT at,message FROM audit WHERE id=? ORDER BY rowid DESC LIMIT 15',(self.key,)).fetchall())
        data=self.read()
        if data:
            d,p=data
            view.update(source=d['source'],sparks={k:a[-30:] for k,a in series(d).items()},paper=p,retrieved=d.get('retrieved'),research=analysis(d,s,self.fee))
        return view
    def start(self):
        def loop():
            while not self.stopped.is_set():
                if self.mode=='market':
                    self.run()
                self.stopped.wait(3600)
        threading.Thread(target=loop,daemon=True).start()

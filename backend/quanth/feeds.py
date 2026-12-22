"""Only read-only provider requests. No broker order API."""
import os, json, time, math, random, urllib.request, urllib.parse
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from xml.etree import ElementTree

NY=ZoneInfo('America/New_York')
CHIPS='NVDA AMD TSM ASML AVGO INTC MU ARM QCOM AMAT LRCX KLAC'.split()
STOCKS=CHIPS+' MSFT GOOGL AMZN META AAPL TSLA PLTR ORCL'.split()
ALL=STOCKS+['SPY','QQQ','SOXX']
SECTORS={s:('Semiconductors' if s in CHIPS else 'Communication' if s in ('META','GOOGL')
            else 'Consumer' if s in ('AMZN','TSLA') else 'Other tech') for s in STOCKS}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def request(url,headers=None,body=None):
    req=urllib.request.Request(url,headers=headers or {},data=body)
    for attempt in range(1 if body else 3):
        try:
            with urllib.request.build_opener(NoRedirect).open(req,timeout=25) as res:
                return res.read(25000000)
        except OSError:
            if attempt==2 or body:
                raise RuntimeError('Provider request failed') from None
            time.sleep(2**attempt)

def validate(d):
    days=d['days']
    if len(days)<320 or days!=sorted(set(days)) or set(d['bars'])!=set(ALL):
        raise ValueError('Insufficient, duplicate or unsorted history')
    if any(date.fromisoformat(k).weekday()>4 for k in days):
        raise ValueError('Weekend bar')
    if len(d['fx'])!=len(days) or any(not .1<v<10 for v in d['fx']):
        raise ValueError('Invalid FX series')
    if any(abs(b/a-1)>.08 for a,b in zip(d['fx'],d['fx'][1:])):
        raise ValueError('FX outlier')
    for s,rows in d['bars'].items():
        if len(rows)!=len(days):
            raise ValueError('Missing sessions for '+s)
        for i,row in enumerate(rows):
            o,h,l,c,v=row
            if not (all(math.isfinite(z) and z>0 for z in row) and l<=min(o,c)<=max(o,c)<=h):
                raise ValueError('Inconsistent OHLCV for '+s)
            if i and abs(c/rows[i-1][3]-1)>.45:
                raise ValueError('Review price discontinuity for '+s)
    return d

def demo(n=780):
    rng=random.Random(741)
    day=date(2021,1,1)
    d=dict(days=[],fx=[],bars={s:[] for s in ALL},source='Synthetic • weekday fixture')
    while len(d['days'])<n:
        day+=timedelta(days=1)
        if day.weekday()>4:
            continue
        d['days'].append(day.isoformat())
        d['fx'].append((d['fx'] or [1.1])[-1]*math.exp(rng.gauss(0,.003)))
        move=rng.gauss(.00025,.011)
        for j,(s,rows) in enumerate(d['bars'].items()):
            o=(rows[-1][3] if rows else 40+6*j)*math.exp(rng.gauss(0,.004))
            c=o*math.exp(move+rng.gauss(0,.018 if s in STOCKS else .004))
            rows.append([o,max(o,c)*1.005,min(o,c)*.995,c,rng.randint(100000,5000000)])
    return validate(d)

def rates(days,xml):
    fx={e.attrib['time']:float(child.attrib['rate']) for e in ElementTree.fromstring(xml).iter()
        if 'time' in e.attrib for child in e if child.get('currency')=='USD'}
    out=[]
    for day in days:
        for i in range(5):
            k=(date.fromisoformat(day)-timedelta(days=i)).isoformat()
            if k in fx:
                out.append(fx[k])
                break
        else:
            raise ValueError('Missing ECB FX for '+day)
    return out

def market(now):
    headers={'APCA-API-KEY-ID':os.environ['ALPACA_API_KEY_ID'],
             'APCA-API-SECRET-KEY':os.environ['ALPACA_API_SECRET_KEY']}
    def get(url,**params):
        return json.loads(request(url+'?'+urllib.parse.urlencode(params),headers))
    start=max('2023-09-15',(now.date()-timedelta(days=1460)).isoformat())
    cal=get('https://paper-api.alpaca.markets/v2/calendar',start=start,end=now.date().isoformat())
    if not cal or (now.date()-date.fromisoformat(cal[-1]['date'])).days>4:
        raise ValueError('Stale trading calendar')
    days=[v['date'] for v in cal if datetime.fromisoformat(v['date']+'T'+v['close']).replace(tzinfo=NY)
          +timedelta(minutes=45)<=now]
    if len(days)<320 or (now.date()-date.fromisoformat(days[-1])).days>4:
        raise ValueError('Insufficient or stale sessions')
    raw={s:{} for s in ALL}
    params=dict(symbols=','.join(ALL),timeframe='1Day',start=start,end=days[-1]+'T23:59:59Z',
                adjustment='all',feed='iex',limit=10000,sort='asc')
    for _ in range(20):
        data=get('https://data.alpaca.markets/v2/stocks/bars',**params)
        for s,series in data['bars'].items():
            for bar in series:
                k=datetime.fromisoformat(bar['t']).astimezone(NY).date().isoformat()
                row=[bar[v] for v in 'ohlcv']
                if raw[s].setdefault(k,row)!=row:
                    raise ValueError('Conflicting bars')
        if not data.get('next_page_token'):
            break
        params['page_token']=data['next_page_token']
    else:
        raise ValueError('Pagination limit')
    for s in ALL:
        if set(days)-raw[s].keys():
            raise ValueError('Missing IEX session for '+s)
    fx=rates(days,request('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml'))
    return validate(dict(days=days,fx=fx,bars={s:[raw[s][k] for k in days] for s in ALL},
                         source='Alpaca IEX adjusted daily • ECB reference FX',retrieved=now.isoformat()))

def explain(report):
    payload=dict(model='gpt-6.3-astra',store=False,max_output_tokens=1400,
        instructions='Explain this numerical paper study in 100 words. Distinguish synthetic and historical data. Describe limitations. No advice, orders or invented facts.',
        input=json.dumps(report,allow_nan=False))
    result=json.loads(request('https://api.openai.com/v1/responses',
        {'Authorization':'Bearer '+os.environ['OPENAI_API_KEY'],'Content-Type':'application/json'},
        json.dumps(payload).encode()))
    words=' '.join(part['text'] for item in result['output'] for part in item.get('content',[])
                   if part['type']=='output_text')
    if not words or result.get('status')!='completed':
        raise ValueError('No complete commentary')
    return words

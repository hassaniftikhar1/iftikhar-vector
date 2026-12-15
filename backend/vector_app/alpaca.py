"""Read-only Alpaca Basic IEX market data adapter. No trading endpoints."""
import asyncio
import csv
import io
import json
import math
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote as urlquote
from zoneinfo import ZoneInfo

import httpx
import websockets

from .providers import ProviderError, QuoteStream, RateGate
from .store import symbol


def price(value):
    return value if isinstance(value, (float, int)) and math.isfinite(value) and value > 0 else None


def stamp(value):
    try:
        dt=datetime.fromisoformat(value.replace("Z","+00:00"))
        return dt.astimezone(timezone.utc).isoformat() if dt.tzinfo else None
    except (AttributeError, TypeError, ValueError):
        return None


class Alpaca:
    limit=30
    source="Alpaca IEX"

    def __init__(self, key, secret):
        self.key=key
        self.secret=secret
        self.token=bool(key and secret)
        self.gate=RateGate(.35)
        self.retry_after=0

    async def get(self, path, params):
        if not self.token:
            raise ProviderError("Configure ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY locally")
        if time.monotonic()<self.retry_after:
            raise ProviderError("Alpaca rate limit reached. Try again later")
        await self.gate.wait()
        if time.monotonic()<self.retry_after:
            raise ProviderError("Alpaca rate limit reached. Try again later")
        try:
            async with httpx.AsyncClient(timeout=20, headers={
                "APCA-API-KEY-ID":self.key,"APCA-API-SECRET-KEY":self.secret
            }) as client:
                response=await client.get("https://data.alpaca.markets"+path,params=params)
                if response.status_code in (401,403,422):
                    raise ProviderError("Alpaca rejected the credentials, symbol or IEX entitlement")
                if response.status_code==429:
                    self.retry_after=time.monotonic()+60
                    raise ProviderError("Alpaca rate limit reached. Try again later")
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError):
            raise ProviderError("Alpaca market-data request failed") from None

    async def quote(self, ticker):
        ticker=symbol(ticker)
        data=await self.get("/v2/stocks/"+urlquote(ticker,safe="")+"/snapshot",{"feed":"iex"})
        trade=data.get("latestTrade") or {}
        day=data.get("dailyBar") or {}
        prev=data.get("prevDailyBar") or {}
        return {"symbol":ticker,"price":price(trade.get("p")),"previous_close":price(prev.get("c")),
            "open":price(day.get("o")),"high":price(day.get("h")),"low":price(day.get("l")),
            "event_time":stamp(trade.get("t")),"received_at":datetime.now(timezone.utc).isoformat(),
            "currency":"USD","source":self.source,"mode":"snapshot"}

    async def history(self, ticker):
        ticker=symbol(ticker)
        end=datetime.now(timezone.utc)-timedelta(minutes=15)
        params={"feed":"iex","timeframe":"1Day","adjustment":"split","limit":1000,
                "start":(end-timedelta(days=365*5)).isoformat(),"end":end.isoformat(),"sort":"asc"}
        rows=[]
        for _ in range(10):
            data=await self.get("/v2/stocks/"+urlquote(ticker,safe="")+"/bars",params)
            for bar in data.get("bars") or []:
                ts=stamp(bar.get("t"))
                if not ts or not all(price(bar.get(k)) for k in ("o","h","l","c")):
                    continue
                day=datetime.fromisoformat(ts).astimezone(ZoneInfo("America/New_York")).date()
                # Exclude an incomplete current session.
                if day>=end.astimezone(ZoneInfo("America/New_York")).date():
                    continue
                rows.append([str(day),bar["o"],bar["h"],bar["l"],bar["c"],bar.get("v")])
            token=data.get("next_page_token")
            if not token:
                break
            if token==params.get("page_token"):
                raise ProviderError("Alpaca returned a repeated page token")
            params["page_token"]=token
        else:
            raise ProviderError("Alpaca history exceeded the page limit")
        if not rows:
            raise ProviderError("No complete IEX daily bars were returned")
        out=io.StringIO()
        writer=csv.writer(out)
        writer.writerow(["date","open","high","low","close","volume"])
        writer.writerows(rows)
        return out.getvalue()


class AlpacaStream(QuoteStream):
    """Authenticate before reporting connected. Replay subscriptions after reconnect."""
    async def run(self):
        delay=1
        while True:
            try:
                self.state="connecting"
                async with websockets.connect("wss://stream.data.alpaca.markets/v2/iex",
                        open_timeout=15,ping_interval=20,max_size=2**20) as ws:
                    await ws.send(json.dumps({"action":"auth","key":self.provider.key,"secret":self.provider.secret}))
                    authenticated=False
                    deadline=asyncio.get_running_loop().time()+10
                    while not authenticated:
                        remaining=deadline-asyncio.get_running_loop().time()
                        if remaining<=0:
                            raise TimeoutError()
                        messages=json.loads(await asyncio.wait_for(ws.recv(),remaining))
                        for m in messages:
                            if m.get("T")=="error":
                                raise ProviderError("Alpaca authentication failed")
                            if m.get("T")=="success" and m.get("msg")=="authenticated":
                                authenticated=True
                    self.state="connected"
                    sent=set()
                    while True:
                        self.changed.clear()
                        current=self.symbols.copy()
                        if sent-current:
                            await ws.send(json.dumps({"action":"unsubscribe","trades":sorted(sent-current)}))
                        if current-sent:
                            await ws.send(json.dumps({"action":"subscribe","trades":sorted(current-sent)}))
                        sent=current
                        recv=asyncio.create_task(ws.recv())
                        change=asyncio.create_task(self.changed.wait())
                        try:
                            done,_=await asyncio.wait([recv,change],return_when=asyncio.FIRST_COMPLETED)
                            if recv in done:
                                for m in json.loads(recv.result()):
                                    if m.get("T")=="error":
                                        raise ProviderError("Alpaca stream rejected the subscription")
                                    if m.get("T")!="t" or m.get("S") not in self.symbols:
                                        continue
                                    p=price(m.get("p"))
                                    t=stamp(m.get("t"))
                                    if p is not None and t:
                                        self.on_trade({"symbol":m["S"],"price":p,"event_time":t,
                                            "received_at":datetime.now(timezone.utc).isoformat(),
                                            "currency":"USD","source":self.provider.source,"mode":"live"})
                                        delay=1
                        finally:
                            for task in (recv,change):
                                if not task.done():
                                    task.cancel()
                            await asyncio.gather(recv,change,return_exceptions=True)
            except asyncio.CancelledError:
                raise
            except Exception:
                # Exceptions may contain credentials. Never expose them to the UI.
                self.state="disconnected"
                await asyncio.sleep(delay)
                delay=min(delay*2,60)

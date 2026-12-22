"""Local API for Iftikhar Vector. Run on loopback only."""
import asyncio
import math
import os
import re
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field

from . import analytics, research
from .portfolio import ledger
from .providers import Finnhub, ProviderError, QuoteStream, Sec, ollama_chat, local_models, yahoo_history
from .alpaca import Alpaca, AlpacaStream
from .store import Store, symbol
from .local_config import load_local_env, save_alpaca, validate_alpaca

ROOT=Path(__file__).resolve().parents[2]
ORIGINS={"http://127.0.0.1:5173","http://localhost:5173","http://127.0.0.1:8000","http://localhost:8000"}


class Input(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False, extra="forbid")


class Watchlist(Input):
    symbols: list[str] = Field(max_length=50)


class ImportBars(Input):
    symbol: str
    csv: str = Field(max_length=2_000_000)
    source: str = Field(min_length=1,max_length=200)
    adjustment: Literal["raw","split-adjusted","total-return"]


class ImportUniverse(Input):
    csv: str = Field(max_length=500_000)
    source: str = Field(min_length=1,max_length=200)
    as_of: str


class Transaction(Input):
    day: date
    kind: Literal["deposit","withdrawal","buy","sell","dividend"]
    symbol: str = ""
    quantity: float = Field(default=0,ge=0,le=1e12)
    price: float = Field(default=0,ge=0,le=1e12)
    amount: float = Field(default=0,ge=0,le=1e15)
    fee: float = Field(default=0,ge=0,le=1e12)


class Alert(Input):
    symbol: str
    direction: Literal["above","below"]
    threshold: float = Field(gt=0,le=1e12)


class Dcf(Input):
    fcf: float = Field(gt=0,le=1e18)
    growth: float = Field(gt=-1,le=2)
    discount: float = Field(gt=0,le=1)
    terminal_growth: float = Field(gt=-1,le=1)
    shares: float = Field(gt=0,le=1e18)
    net_debt: float = Field(default=0,ge=-1e18,le=1e18)


class Wealth(Input):
    initial: float = Field(ge=0,le=1e12)
    monthly: float = Field(ge=0,le=1e9)
    years: int = Field(ge=1,le=60)
    annual_return: float = Field(gt=-1,le=2)
    inflation: float = Field(gt=-1,le=1)
    fee: float = Field(ge=0,lt=1)
    contribution_growth: float = Field(gt=-1,le=1)


class Strategy(Input):
    symbol: str
    strategy: Literal["hold","sma200","momentum"] = "sma200"
    cost_bps: float = Field(default=10,ge=0,le=1000)


class Forecast(Input):
    symbol: str
    years: int = Field(default=5,ge=1,le=10)


class Chat(Input):
    model: str = Field(min_length=1,max_length=100)
    question: str = Field(min_length=1,max_length=3000)
    symbol: str = "AAPL"
    include_portfolio: bool = False


class AlpacaSetup(Input):
    key_id: str = Field(min_length=8,max_length=256,repr=False)
    secret_key: str = Field(min_length=8,max_length=256,repr=False)


class MarketCheck(Input):
    symbol: str = "AAPL"


def create_app(db_path=None, mode=None, token=None, sec_agent=None, env_path=None):
    store=Store(db_path or (os.environ.get("VECTOR_DB") or str(ROOT/"data/local/vector.sqlite")))
    token=os.environ.get("FINNHUB_TOKEN","") if token is None else token
    provider_name=os.environ.get("VECTOR_PROVIDER","finnhub").lower()
    if provider_name not in ("finnhub","alpaca"):
        raise ValueError("VECTOR_PROVIDER must be finnhub or alpaca")
    alpaca=Alpaca(os.environ.get("ALPACA_API_KEY_ID",""),os.environ.get("ALPACA_API_SECRET_KEY",""))
    mode=mode or os.environ.get("VECTOR_MODE","live" if (alpaca.token if provider_name=="alpaca" else token) else "demo")
    if mode not in ("demo","live"):
        raise ValueError("VECTOR_MODE must be demo or live")
    fin=Finnhub(token if mode=="live" else "")
    market=alpaca if provider_name=="alpaca" else fin
    limit=market.limit
    sec=Sec(os.environ.get("SEC_USER_AGENT","") if sec_agent is None else sec_agent)
    quotes={}
    rules={}
    refresh_task=None
    setup_lock=asyncio.Lock()
    config_path=env_path or ROOT/"backend/.env"

    def load_rules():
        rules.clear()
        for row in store.rows("SELECT * FROM alerts WHERE active=1 AND triggered=0"):
            rules.setdefault(row["symbol"],[]).append(row)

    def evaluate(ticker, price):
        for row in list(rules.get(ticker,[])):
            if (row["direction"]=="above" and price >= row["threshold"]) or (row["direction"]=="below" and price <= row["threshold"]):
                with store.connect() as db:
                    db.execute("UPDATE alerts SET triggered=1,triggered_at=? WHERE id=?",
                        (datetime.now(timezone.utc).isoformat(),row["id"]))
                rules[ticker].remove(row)
        if ticker in rules and not rules[ticker]:
            del rules[ticker]
            sync_stream()

    def on_trade(q):
        ticker=q["symbol"]
        old=quotes.get(ticker,{})
        if old.get("event_time") and q["event_time"] < old["event_time"]:
            return
        quotes[ticker]={**old,**q}
        if quote(ticker).get("mode")=="live":
            evaluate(ticker,q["price"])

    stream=AlpacaStream(market,on_trade) if provider_name=="alpaca" else QuoteStream(market,on_trade)

    def watchlist():
        return store.setting("watchlist",["AAPL","MSFT","NVDA","AMZN"])

    def sync_stream():
        selected=set(watchlist()) | set(rules)
        if len(selected)>limit:
            raise ValueError(f"Watchlist and active alerts together may use at most {limit} symbols")
        stream.set_symbols(selected)
        return selected

    async def snapshots(selected):
        if mode!="live" or not market.token:
            return
        holdings={p["symbol"] for p in ledger(store.transactions())["positions"]}
        for ticker in sorted(set(selected)|holdings):
            try:
                q=await market.quote(ticker)
                if q.get("price"):
                    old=quotes.get(ticker,{})
                    if old.get("event_time") and (not q.get("event_time") or old["event_time"]>q["event_time"]):
                        quotes[ticker]={**q,**old,"previous_close":q.get("previous_close")}
                    else:
                        quotes[ticker]={**old,**q}
                    current=quote(ticker)
                    if current.get("event_time") and current.get("mode") in ("live","snapshot"):
                        evaluate(ticker,current["price"])
            except ProviderError:
                continue

    def schedule_snapshots(selected):
        nonlocal refresh_task
        if refresh_task and not refresh_task.done():
            refresh_task.cancel()
        refresh_task=asyncio.create_task(snapshots(selected))

    @asynccontextmanager
    async def lifespan(app):
        load_rules()
        try:
            selected=sync_stream()
        except ValueError:
            # Keep the UI available so an oversized saved selection can be edited.
            stream.set_symbols(set())
            selected=set()
        if mode=="live":
            stream.start()
        schedule_snapshots(selected)
        async def refresh_periodically():
            while True:
                await asyncio.sleep(300)
                await snapshots(stream.symbols)
        periodic=asyncio.create_task(refresh_periodically())
        yield
        periodic.cancel()
        await asyncio.gather(periodic,return_exceptions=True)
        if refresh_task:
            refresh_task.cancel()
            await asyncio.gather(refresh_task,return_exceptions=True)
        await stream.stop()

    app=FastAPI(title="Iftikhar Vector",version="0.1.0",lifespan=lifespan)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.url.hostname not in ("127.0.0.1","localhost","::1"):
            return JSONResponse({"detail":"Loopback host required"},status_code=403)
        origin=request.headers.get("origin")
        if origin and origin not in ORIGINS:
            return JSONResponse({"detail":"Origin rejected"},status_code=403)
        length=request.headers.get("content-length")
        if length and (not length.isdigit() or int(length)>2_100_000):
            return JSONResponse({"detail":"Request too large"},status_code=413)
        return await call_next(request)

    @app.exception_handler(ValueError)
    async def bad_value(request, exc):
        return JSONResponse({"detail":str(exc)},status_code=400)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        # Validation errors can otherwise echo credential fields.
        return JSONResponse({"detail":"Check the submitted input values"},status_code=422)

    @app.exception_handler(ProviderError)
    async def provider_error(request, exc):
        return JSONResponse({"detail":str(exc)},status_code=503)

    def bars(ticker):
        rows=store.bars(ticker)
        if rows:
            return rows
        return research.demo_bars(ticker,str(date.today())) if mode=="demo" else []

    def facts(ticker):
        saved=store.facts(ticker)
        return saved or (research.demo_facts(ticker) if mode=="demo" else None)

    def quote(ticker):
        q=quotes.get(ticker) if mode=="live" else None
        if q:
            q=q.copy()
            if ticker not in stream.symbols or not q.get("event_time"):
                q["mode"]="snapshot"
            max_age=120 if q.get("mode")=="live" else 1200
            if q.get("event_time") and (q.get("mode")=="live" and stream.state!="connected" or (datetime.now(timezone.utc)-datetime.fromisoformat(q["event_time"])).total_seconds()>max_age):
                q["mode"]="stale"
            return q
        history=bars(ticker)
        if not history:
            return {"symbol":ticker,"price":None,"mode":"unavailable","source":None}
        last=history[-1]
        prev=history[-2]["close"] if len(history)>1 else None
        return {"symbol":ticker,"price":last["close"],"previous_close":prev,
            "event_time":last["day"],"received_at":None,"currency":"USD",
            "source":last["source"],"mode":"demo" if last["adjustment"]=="synthetic" else "historical"}

    def company(ticker):
        ticker=symbol(ticker)
        row=next((x for x in store.universe() if x["symbol"]==ticker),None)
        history=bars(ticker)
        q=quote(ticker)
        f=facts(ticker)
        m=analytics.extended_metrics(history)
        return {"symbol":ticker,"name":row["name"] if row else ticker,"sector":row["sector"] if row else "Unknown",
            "quote":q,"history":history[-1500:],"metrics":m,"facts":f,
            "financial":research.financial_inputs(f,q.get("price"))}

    def portfolio():
        result=ledger(store.transactions())
        complete=True
        market=0
        for p in result["positions"]:
            q=quote(p["symbol"])
            p["quote"]=q
            p["market_value"]=p["quantity"]*q["price"] if q.get("price") else None
            p["unrealised"]=p["market_value"]-p["cost"] if p["market_value"] is not None else None
            if p["market_value"] is None:
                complete=False
            else:
                market+=p["market_value"]
        result["market_value"]=market if complete else None
        result["total"]=market+result["cash"] if complete else None
        result["profit"]=result["total"]-result["contributions"] if complete else None
        result["transactions"]=store.transactions()
        result["risk"]=analytics.portfolio_risk(result["positions"],[bars(p["symbol"]) for p in result["positions"]],result["total"]) if complete else None
        return result

    @app.get("/api/v1/status")
    async def status():
        return {"mode":mode,"connection":stream.state if mode=="live" else "demo",
            "finnhub_configured":bool(token),"sec_configured":bool(sec.agent),
            "yfinance_enabled":os.environ.get("YFINANCE_ENABLED","")=="1",
            "market_provider":market.source,"market_configured":bool(market.token),
            "selection_error":len(set(watchlist())|set(rules))>limit,
            "watchlist_limit":limit,"universe_count":len(store.universe())}

    @app.post("/api/v1/settings/alpaca")
    async def configure_alpaca(body:AlpacaSetup):
        nonlocal market,stream,mode,limit,provider_name,refresh_task,fin
        async with setup_lock:
            validate_alpaca(body.key_id,body.secret_key)
            if len(set(watchlist())|set(rules))>Alpaca.limit:
                raise ValueError("Reduce the watchlist and active alerts to 30 symbols first")
            candidate=Alpaca(body.key_id,body.secret_key)
            sample=await candidate.quote("AAPL")
            if not sample.get("price") or not sample.get("event_time"):
                raise ProviderError("Alpaca returned no timestamped IEX trade. Configuration was not saved")
            try:
                save_alpaca(config_path,body.key_id,body.secret_key)
            except OSError:
                raise ProviderError("Could not save the private local configuration") from None
            if refresh_task and not refresh_task.done():
                refresh_task.cancel()
                await asyncio.gather(refresh_task,return_exceptions=True)
            await stream.stop()
            quotes.clear()
            market=candidate
            fin=Finnhub(token)
            limit=candidate.limit
            mode="live"
            provider_name="alpaca"
            stream=AlpacaStream(candidate,on_trade)
            quotes["AAPL"]=sample
            sync_stream()
            stream.start()
            schedule_snapshots(stream.symbols)
            return await status()

    @app.post("/api/v1/market/check")
    async def market_check(body:MarketCheck):
        if mode!="live" or not market.token:
            raise ProviderError("Configure a live market provider first")
        ticker=symbol(body.symbol)
        snapshot=await market.quote(ticker)
        current=quote(ticker)
        return {"snapshot":snapshot,"connection":stream.state,
                "stream_trade":current if current.get("mode")=="live" else None,
                "checked_at":datetime.now(timezone.utc).isoformat()}

    @app.get("/api/v1/symbols")
    async def symbols(q: str=""):
        return store.universe(q)[:2000]

    @app.get("/api/v1/watchlist")
    async def get_watchlist():
        return [quote(s) for s in watchlist()]

    @app.put("/api/v1/watchlist")
    async def put_watchlist(body:Watchlist):
        items=list(dict.fromkeys(symbol(s) for s in body.symbols))
        if len(set(items)|set(rules))>limit:
            raise ValueError(f"Watchlist and active alerts together may use at most {limit} symbols")
        store.set_setting("watchlist",items)
        selected=sync_stream()
        schedule_snapshots(selected)
        return [quote(s) for s in items]

    @app.websocket("/api/v1/quotes")
    async def ws_quotes(ws:WebSocket):
        if ws.url.hostname not in ("127.0.0.1","localhost","::1") or (ws.headers.get("origin") and ws.headers["origin"] not in ORIGINS):
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            while True:
                await ws.send_json({"connection":stream.state if mode=="live" else "demo",
                                    "quotes":[quote(s) for s in watchlist()]})
                await asyncio.sleep(2)
        except (WebSocketDisconnect,RuntimeError,asyncio.CancelledError):
            return

    @app.post("/api/v1/universe/import")
    async def universe_import(body:ImportUniverse):
        return {"count":store.import_universe(body.csv,body.source,body.as_of)}

    @app.post("/api/v1/history/import")
    async def history_import(body:ImportBars):
        return {"count":store.import_bars(body.symbol,body.csv,body.adjustment,body.source)}

    @app.get("/api/v1/company/{ticker}")
    async def get_company(ticker:str):
        return company(ticker)

    @app.post("/api/v1/company/{ticker}/refresh")
    async def refresh_company(ticker:str):
        ticker=symbol(ticker)
        data=await sec.facts(ticker)
        store.save_facts(ticker,data,data["retrieved_at"])
        return company(ticker)

    @app.get("/api/v1/screener")
    async def screener():
        records=[]
        for row in store.universe():
            c=company(row["symbol"])
            records.append({k:c[k] for k in ("symbol","name","sector","quote","metrics","financial")})
        return research.score_universe(records)

    @app.get("/api/v1/news/{ticker}")
    async def news(ticker:str, source:Literal["finnhub","sec"]="finnhub"):
        ticker=symbol(ticker)
        return await (fin.news(ticker) if source=="finnhub" else sec.filings(ticker))

    @app.get("/api/v1/portfolio")
    async def get_portfolio():
        return portfolio()

    @app.post("/api/v1/portfolio/transactions")
    async def add_transaction(body:Transaction):
        item=body.model_dump()
        if body.day > date.today():
            raise ValueError("Transaction date cannot be in the future")
        item["day"]=body.day.isoformat()
        if body.kind in ("buy","sell"):
            item["symbol"]=symbol(body.symbol)
            if body.quantity<=0 or body.price<=0:
                raise ValueError("Trades require positive quantity and price")
        else:
            item["symbol"]=symbol(body.symbol) if body.kind=="dividend" and body.symbol else ""
            if body.amount<=0 or body.fee:
                raise ValueError("Cash flows require a positive amount and no fee")
            item["quantity"]=item["price"]=0
        store.add_transaction(item,ledger)
        schedule_snapshots(set(watchlist())|set(rules))
        return portfolio()

    @app.delete("/api/v1/portfolio/transactions/{tid}")
    async def delete_transaction(tid:int):
        store.delete_transaction(tid,ledger)
        return portfolio()

    @app.get("/api/v1/alerts")
    async def alerts():
        return store.rows("SELECT * FROM alerts ORDER BY id DESC")

    @app.post("/api/v1/alerts")
    async def add_alert(body:Alert):
        ticker=symbol(body.symbol)
        if len(set(watchlist())|set(rules)|{ticker})>limit:
            raise ValueError("Subscription limit reached")
        with store.connect() as db:
            db.execute("INSERT INTO alerts(symbol,direction,threshold) VALUES(?,?,?)",(ticker,body.direction,body.threshold))
        load_rules()
        selected=sync_stream()
        schedule_snapshots(selected)
        q=quote(ticker)
        if q.get("price") and (mode=="demo" or q.get("event_time") and q.get("mode") in ("live","snapshot")):
            evaluate(ticker,q["price"])
            schedule_snapshots(sync_stream())
        return store.rows("SELECT * FROM alerts ORDER BY id DESC")

    @app.post("/api/v1/alerts/{aid}/reset")
    async def reset_alert(aid:int):
        row=store.rows("SELECT * FROM alerts WHERE id=?",(aid,))
        if not row:
            raise HTTPException(404,"Alert not found")
        ticker=row[0]["symbol"]
        if len(set(watchlist())|set(rules)|{ticker})>limit:
            raise ValueError("Subscription limit reached")
        with store.connect() as db:
            db.execute("UPDATE alerts SET triggered=0,triggered_at=NULL,active=1 WHERE id=?",(aid,))
        load_rules()
        schedule_snapshots(sync_stream())
        return store.rows("SELECT * FROM alerts ORDER BY id DESC")

    @app.delete("/api/v1/alerts/{aid}")
    async def delete_alert(aid:int):
        with store.connect() as db:
            db.execute("DELETE FROM alerts WHERE id=?",(aid,))
        load_rules()
        schedule_snapshots(sync_stream())
        return store.rows("SELECT * FROM alerts ORDER BY id DESC")

    @app.post("/api/v1/valuation")
    async def valuation(body:Dcf):
        args=body.model_dump()
        result=analytics.dcf(**args)
        sensitivity=[]
        for growth in (body.growth-.02,body.growth,body.growth+.02):
            for discount in (body.discount-.02,body.discount,body.discount+.02):
                if growth<=-1 or discount<=max(0,body.terminal_growth):
                    continue
                value=analytics.dcf(**{**args,"growth":growth,"discount":discount})["value_per_share"]
                sensitivity.append({"growth":growth,"discount":discount,"value":value})
        result["sensitivity"]=sensitivity
        return result

    @app.post("/api/v1/wealth")
    async def wealth(body:Wealth):
        return analytics.wealth(**body.model_dump())

    @app.post("/api/v1/backtest")
    async def backtest(body:Strategy):
        rows=bars(symbol(body.symbol))
        prices=[r["close"] for r in rows]
        result=analytics.backtest(prices,body.strategy,body.cost_bps)
        if body.strategy!="hold":
            result["benchmark"]=analytics.backtest(prices,"hold",body.cost_bps)
        return result

    @app.post("/api/v1/forecast")
    async def forecast(body:Forecast):
        rows=bars(symbol(body.symbol))
        return analytics.forecast([r["day"] for r in rows],[r["close"] for r in rows],body.years)

    @app.post("/api/v1/assistant")
    async def assistant(body:Chat):
        if not re.fullmatch(r"[a-zA-Z0-9._:/-]+",body.model) or "cloud" in body.model.lower():
            raise ValueError("Select an installed local model")
        context=company(body.symbol)
        context.pop("history",None)
        if body.include_portfolio:
            context["portfolio"]=portfolio()
        answer=await ollama_chat(body.model,body.question,context)
        return {"answer":answer,"sources":[context.get("quote",{}).get("source"),(context.get("facts") or {}).get("source")],
                "notice":"Model interpretation. Verify against the source records."}

    @app.get("/api/v1/models")
    async def models():
        return await local_models()

    @app.post("/api/v1/history/{ticker}/fetch")
    async def fetch_history(ticker:str):
        if os.environ.get("YFINANCE_ENABLED","")!="1":
            raise ProviderError("Enable the optional personal-use Yahoo adapter in backend/.env after reviewing its terms")
        ticker=symbol(ticker)
        content=await yahoo_history(ticker)
        count=store.import_bars(ticker,content,"split-adjusted","Yahoo Finance via yfinance (personal research)")
        return {"count":count}

    @app.post("/api/v1/history/{ticker}/alpaca")
    async def fetch_alpaca_history(ticker:str):
        ticker=symbol(ticker)
        content=await alpaca.history(ticker)
        count=store.import_bars(ticker,content,"split-adjusted","Alpaca IEX (split-adjusted)")
        return {"count":count}

    return app


load_local_env()
app=create_app()
from quanth.bridge import mount
mount(app)

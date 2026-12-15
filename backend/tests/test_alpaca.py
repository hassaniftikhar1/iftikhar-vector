import asyncio
import json
import os
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from vector_app.alpaca import Alpaca, AlpacaStream, price, stamp
from vector_app.main import create_app
from vector_app.providers import ProviderError


class AlpacaTests(unittest.IsolatedAsyncioTestCase):
    async def test_snapshot_uses_iex_and_preserves_provenance(self):
        provider=Alpaca("test-key","test-secret")
        provider.get=AsyncMock(return_value={
            "latestTrade":{"p":123.5,"t":"2026-01-02T15:00:00.123456789Z"},
            "dailyBar":{"o":120,"h":125,"l":119},"prevDailyBar":{"c":118}})
        q=await provider.quote("aapl")
        provider.get.assert_awaited_once_with("/v2/stocks/AAPL/snapshot",{"feed":"iex"})
        self.assertEqual(q["price"],123.5)
        self.assertEqual(q["previous_close"],118)
        self.assertEqual(q["source"],"Alpaca IEX")
        self.assertEqual(q["mode"],"snapshot")
        self.assertTrue(q["event_time"].endswith("+00:00"))
        self.assertIsNone(price(float("nan")))
        self.assertIsNone(stamp("2026-01-02T15:00:00"))

    async def test_history_paginates_and_labels_adjustment(self):
        provider=Alpaca("key","secret")
        provider.get=AsyncMock(side_effect=[
            {"bars":[{"t":"2025-01-02T05:00:00Z","o":10,"h":12,"l":9,"c":11,"v":50}],"next_page_token":"next"},
            {"bars":[{"t":"2025-01-03T05:00:00Z","o":11,"h":13,"l":10,"c":12,"v":60}]}])
        result=await provider.history("AAPL")
        self.assertIn("2025-01-02,10,12,9,11,50",result)
        self.assertIn("2025-01-03,11,13,10,12,60",result)
        for call in provider.get.await_args_list:
            self.assertEqual(call.args[1]["feed"],"iex")
            self.assertEqual(call.args[1]["adjustment"],"split")
        self.assertEqual(provider.get.await_args_list[1].args[1]["page_token"],"next")

    async def test_rate_limit_redacts_credentials(self):
        provider=Alpaca("private-key","private-secret")
        provider.gate.wait=AsyncMock()
        transport=httpx.MockTransport(lambda request:httpx.Response(429))
        client=httpx.AsyncClient(transport=transport)
        with patch("vector_app.alpaca.httpx.AsyncClient",return_value=client):
            with self.assertRaisesRegex(ProviderError,"rate limit") as exc:
                await provider.get("/v2/stocks/AAPL/snapshot",{"feed":"iex"})
        self.assertNotIn("private",str(exc.exception))
        with self.assertRaisesRegex(ProviderError,"rate limit"):
            await provider.get("/v2/stocks/AAPL/snapshot",{"feed":"iex"})

    async def test_stream_auth_subscribe_and_normalize(self):
        provider=Alpaca("key","secret")
        events=[]
        class Socket:
            def __init__(self):
                self.sent=[]
                self.messages=asyncio.Queue()
                self.messages.put_nowait(json.dumps([{"T":"success","msg":"authenticated"}]))
                self.messages.put_nowait(json.dumps([{"T":"t","S":"AAPL","p":123,"t":"2026-01-02T15:00:00Z"}]))
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def send(self,data): self.sent.append(json.loads(data))
            async def recv(self): return await self.messages.get()
        socket=Socket()
        stream=AlpacaStream(provider,events.append)
        stream.set_symbols({"AAPL"})
        with patch("vector_app.alpaca.websockets.connect",return_value=socket):
            stream.start()
            for _ in range(100):
                if events: break
                await asyncio.sleep(.01)
            await stream.stop()
        self.assertEqual(socket.sent[0],{"action":"auth","key":"key","secret":"secret"})
        self.assertEqual(socket.sent[1],{"action":"subscribe","trades":["AAPL"]})
        self.assertEqual(events[0]["source"],"Alpaca IEX")
        self.assertEqual(events[0]["mode"],"live")

    async def test_reconnect_replays_subscriptions(self):
        provider=Alpaca("key","secret")
        events=[]
        class Socket:
            def __init__(self,fail):
                self.fail=fail
                self.sent=[]
                self.auth=False
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def send(self,data): self.sent.append(json.loads(data))
            async def recv(self):
                if not self.auth:
                    self.auth=True
                    return json.dumps([{"T":"success","msg":"authenticated"}])
                if self.fail:
                    raise OSError("disconnected")
                if len(self.sent)==2:
                    return json.dumps([{"T":"t","S":"AAPL","p":123,"t":"2026-01-02T15:00:00Z"}])
                await asyncio.Event().wait()
        first,second=Socket(True),Socket(False)
        stream=AlpacaStream(provider,events.append)
        stream.set_symbols({"AAPL"})
        with patch("vector_app.alpaca.websockets.connect",side_effect=[first,second]):
            stream.start()
            try:
                for _ in range(250):
                    if events: break
                    await asyncio.sleep(.01)
            finally:
                await stream.stop()
        self.assertTrue(events)
        self.assertEqual(first.sent[1],second.sent[1])
        self.assertEqual(second.sent[1],{"action":"subscribe","trades":["AAPL"]})


class AlpacaIntegrationTests(unittest.TestCase):
    def test_local_setup_verifies_saves_and_switches(self):
        async def fake_quote(provider,ticker):
            return {"symbol":ticker,"price":123,"event_time":datetime.now(timezone.utc).isoformat(),
                    "currency":"USD","source":"Alpaca IEX","mode":"snapshot"}
        async def fake_run(stream):
            stream.state="connected"
            await asyncio.Event().wait()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VECTOR_PROVIDER":"finnhub"}), \
                patch.object(Alpaca,"quote",fake_quote), patch.object(AlpacaStream,"run",fake_run):
            env=Path(tmp)/".env"
            env.write_text("SEC_USER_AGENT=App contact@example.com\n")
            app=create_app(Path(tmp)/"test.sqlite",mode="demo",token="",sec_agent="",env_path=env)
            with TestClient(app,base_url="http://127.0.0.1:8000") as client:
                body={"key_id":"testkey123","secret_key":"testsecret123"}
                denied=client.post("/api/v1/settings/alpaca",json=body,headers={"Origin":"https://evil.example"})
                self.assertEqual(denied.status_code,403)
                response=client.post("/api/v1/settings/alpaca",json=body)
                self.assertEqual(response.status_code,200,response.text)
                self.assertEqual(response.json()["market_provider"],"Alpaca IEX")
                self.assertNotIn("testsecret123",response.text)
                self.assertIn("SEC_USER_AGENT=",env.read_text())
                self.assertIn("VECTOR_MODE=live",env.read_text())
                if os.name!="nt":
                    self.assertEqual(env.stat().st_mode & 0o777,0o600)
                check=client.post("/api/v1/market/check",json={"symbol":"AAPL"})
                self.assertEqual(check.status_code,200,check.text)
                self.assertEqual(check.json()["snapshot"]["price"],123)
                invalid=client.post("/api/v1/settings/alpaca",json={"key_id":"x","secret_key":"sensitive"})
                self.assertEqual(invalid.status_code,422)
                self.assertNotIn("sensitive",invalid.text)

    def test_failed_setup_does_not_save_credentials(self):
        async def reject(provider,ticker):
            raise ProviderError("Invalid credentials")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{"VECTOR_PROVIDER":"finnhub"}), patch.object(Alpaca,"quote",reject):
            env=Path(tmp)/".env"
            app=create_app(Path(tmp)/"test.sqlite",mode="demo",token="",sec_agent="",env_path=env)
            with TestClient(app,base_url="http://127.0.0.1:8000") as client:
                response=client.post("/api/v1/settings/alpaca",json={"key_id":"testkey123","secret_key":"testsecret123"})
                self.assertEqual(response.status_code,503)
                self.assertFalse(env.exists())
                self.assertEqual(client.get("/api/v1/status").json()["mode"],"demo")

    def test_live_event_reaches_local_websocket_and_limit(self):
        delivered=threading.Event()
        async def fake_run(stream):
            stream.state="connected"
            await asyncio.sleep(.01)
            stream.on_trade({"symbol":"AAPL","price":123.5,"event_time":datetime.now(timezone.utc).isoformat(),
                "received_at":datetime.now(timezone.utc).isoformat(),"currency":"USD",
                "source":"Alpaca IEX","mode":"live"})
            delivered.set()
            await asyncio.Event().wait()
        async def fake_quote(provider,ticker):
            return {"symbol":ticker,"price":120,"previous_close":119,"event_time":None,
                "received_at":datetime.now(timezone.utc).isoformat(),"currency":"USD",
                "source":"Alpaca IEX","mode":"snapshot"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{
            "VECTOR_PROVIDER":"alpaca","ALPACA_API_KEY_ID":"test","ALPACA_API_SECRET_KEY":"test"
        }), patch.object(AlpacaStream,"run",fake_run), patch.object(Alpaca,"quote",fake_quote):
            app=create_app(Path(tmp)/"test.sqlite",mode="live",token="",sec_agent="")
            with TestClient(app,base_url="http://127.0.0.1:8000") as client:
                status=client.get("/api/v1/status").json()
                self.assertEqual(status["watchlist_limit"],30)
                self.assertEqual(status["market_provider"],"Alpaca IEX")
                self.assertNotIn("test",json.dumps(status))
                self.assertTrue(delivered.wait(3))
                with client.websocket_connect("ws://127.0.0.1:8000/api/v1/quotes") as ws:
                    message=ws.receive_json()
                    self.assertEqual(message["quotes"][0]["symbol"],"AAPL")
                    self.assertEqual(message["quotes"][0]["mode"],"live")
                    self.assertEqual(message["quotes"][0]["price"],123.5)
                symbols=["X"+str(i) for i in range(31)]
                self.assertEqual(client.put("/api/v1/watchlist",json={"symbols":symbols}).status_code,400)


if __name__=="__main__":
    unittest.main()

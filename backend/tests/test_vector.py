import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from vector_app import analytics, research
from vector_app.main import create_app
from vector_app.portfolio import ledger
from vector_app.providers import extract_facts


class CalculationTests(unittest.TestCase):
    def test_indicators(self):
        bars=research.demo_bars("AAPL","2026-12-15")
        m=analytics.extended_metrics(bars)
        self.assertTrue(0<=m["rsi14"]<=100)
        self.assertGreater(m["atr14"],0)
        self.assertTrue(0<=m["adx14"]<=100)
        self.assertLessEqual(m["max_drawdown"],0)
        self.assertIsNone(analytics.extended_metrics([{"close":1},{"close":2}])["atr14"])

    def test_dcf_and_wealth(self):
        self.assertAlmostEqual(analytics.dcf(100,0,.1,0,10)["value_per_share"],100)
        with self.assertRaises(ValueError):
            analytics.dcf(100,.05,.02,.02,10)
        w=analytics.wealth(100,10,1,0,0,0,0)
        self.assertAlmostEqual(w[-1]["value"],220)
        self.assertEqual(w[-1]["contributed"],220)

    def test_backtest_no_lookahead_and_forecast(self):
        prices=[100+i*.1 for i in range(300)]
        result=analytics.backtest(prices,"hold",10)
        self.assertEqual(result["trades"],1)
        self.assertEqual(result["equity"][0],1)
        self.assertLess(result["equity"][1],1)
        bars=research.demo_bars("MSFT","2026-12-15")
        f=analytics.forecast([b["day"] for b in bars],[b["close"] for b in bars],3,50)
        self.assertEqual(len(f["bands"]),4)
        self.assertLessEqual(f["bands"][-1]["p05"],f["bands"][-1]["p95"])

    def test_sec_annual_facts(self):
        raw={"facts":{"us-gaap":{"Revenues":{"units":{"USD":[
            {"form":"10-K","fp":"FY","start":"2024-01-01","end":"2024-12-31","filed":"2025-02-01","val":100,"accn":"a"},
            {"form":"10-Q","fp":"Q1","start":"2025-01-01","end":"2025-03-31","filed":"2025-05-01","val":30}
        ]}}}}}
        f=extract_facts(raw)
        self.assertEqual(f["metrics"]["revenue"][0]["value"],100)
        self.assertEqual(f["metrics"]["net_income"],[])

    def test_fifo(self):
        rows=[
            dict(kind="deposit",amount=1000,quantity=0,price=0,fee=0,symbol=""),
            dict(kind="buy",amount=0,quantity=5,price=100,fee=5,symbol="ABC"),
            dict(kind="sell",amount=0,quantity=2,price=120,fee=2,symbol="ABC")]
        p=ledger(rows)
        self.assertAlmostEqual(p["cash"],733)
        self.assertAlmostEqual(p["realised"],36)
        self.assertAlmostEqual(p["positions"][0]["cost"],303)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=create_app(Path(self.tmp.name)/"test.sqlite",mode="demo",token="",sec_agent="")
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8000")
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()

    def test_status_and_demo(self):
        status=self.client.get("/api/v1/status").json()
        self.assertEqual(status["mode"],"demo")
        c=self.client.get("/api/v1/company/AAPL").json()
        self.assertEqual(c["quote"]["mode"],"demo")
        self.assertEqual(c["facts"]["source"],"Synthetic demo")
        self.assertGreater(len(c["history"]),200)
        self.assertTrue(all(math.isfinite(x["score"]) for x in self.client.get("/api/v1/screener").json() if x["score"] is not None))
        with self.client.websocket_connect("ws://127.0.0.1:8000/api/v1/quotes") as ws:
            data=ws.receive_json()
            self.assertEqual(data["connection"],"demo")
            self.assertEqual(len(data["quotes"]),4)

    def test_watchlist_and_origin(self):
        r=self.client.put("/api/v1/watchlist",json={"symbols":["MSFT","msft","AAPL"]})
        self.assertEqual(r.status_code,200)
        self.assertEqual(len(r.json()),2)
        self.assertEqual(self.client.put("/api/v1/watchlist",json={"symbols":["../bad"]}).status_code,400)
        self.assertEqual(self.client.post("/api/v1/wealth",headers={"Origin":"https://evil.example"},json={}).status_code,403)
        self.assertEqual(self.client.get("/api/v1/status",headers={"Host":"evil.example"}).status_code,403)

    def test_import_history(self):
        r=self.client.post("/api/v1/history/import",json={"symbol":"XYZ","source":"User CSV","adjustment":"split-adjusted",
            "csv":"date,open,high,low,close,volume\n2025-01-02,10,12,9,11,100\n2025-01-03,11,13,10,12,150\n"})
        self.assertEqual(r.status_code,200,r.text)
        c=self.client.get("/api/v1/company/XYZ").json()
        self.assertEqual(c["quote"]["mode"],"historical")
        self.assertEqual(c["history"][-1]["close"],12)
        bad=self.client.post("/api/v1/history/import",json={"symbol":"XYZ","source":"test","adjustment":"raw",
            "csv":"date,open,high,low,close\n2025-01-02,10,8,7,11\n"})
        self.assertEqual(bad.status_code,400)

    def test_ledger_validation(self):
        endpoint="/api/v1/portfolio/transactions"
        def post(data):
            return self.client.post(endpoint,json={"day":"2025-01-02",**data})
        self.assertEqual(post({"kind":"buy","symbol":"AAPL","quantity":1,"price":100}).status_code,400)
        self.assertEqual(post({"kind":"deposit","amount":1000}).status_code,200)
        self.assertEqual(post({"kind":"buy","symbol":"AAPL","quantity":2,"price":100,"fee":2}).status_code,200)
        self.assertEqual(post({"kind":"sell","symbol":"AAPL","quantity":3,"price":110}).status_code,400)
        self.assertEqual(post({"kind":"sell","symbol":"AAPL","quantity":1,"price":110}).status_code,200)
        p=self.client.get("/api/v1/portfolio").json()
        self.assertEqual(p["positions"][0]["quantity"],1)
        self.assertAlmostEqual(p["realised"],9)
        self.assertEqual(self.client.delete(endpoint+"/1").status_code,400)
        self.assertEqual(len(self.client.get("/api/v1/portfolio").json()["transactions"]),3)

    def test_analytics_and_alerts(self):
        r=self.client.post("/api/v1/valuation",json={"fcf":100,"growth":.05,"discount":.1,"terminal_growth":.02,"shares":10,"net_debt":0})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(len(r.json()["sensitivity"]),9)
        backtest=self.client.post("/api/v1/backtest",json={"symbol":"AAPL","strategy":"sma200"})
        self.assertEqual(backtest.status_code,200)
        self.assertIn("benchmark",backtest.json())
        self.assertEqual(self.client.post("/api/v1/forecast",json={"symbol":"AAPL","years":5}).status_code,200)
        self.assertEqual(self.client.post("/api/v1/forecast",json={"symbol":"UNKNOWN"}).status_code,400)
        a=self.client.post("/api/v1/alerts",json={"symbol":"AAPL","direction":"above","threshold":1})
        self.assertEqual(a.status_code,200,a.text)
        self.assertEqual(a.json()[0]["triggered"],1)
        self.assertEqual(self.client.delete("/api/v1/alerts/1").status_code,200)

    def test_universe_import_and_missing_provider(self):
        r=self.client.post("/api/v1/universe/import",json={"csv":"symbol,name,sector\nXYZ,Example,Industrials\n",
            "source":"User file","as_of":"2026-01-01"})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.client.get("/api/v1/symbols").json()[0]["symbol"],"XYZ")
        self.assertEqual(self.client.post("/api/v1/company/XYZ/refresh").status_code,503)
        self.assertEqual(self.client.get("/api/v1/news/XYZ").status_code,503)


if __name__=="__main__":
    unittest.main()

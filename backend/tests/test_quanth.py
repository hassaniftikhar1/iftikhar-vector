import unittest, tempfile, os, json
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
from quanth import engine as E, research as R, feeds as F, risk

class Research(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{},clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_loss(self):
        self.assertAlmostEqual(R.stats([100,110,88,110])['dd'],-.2)
        self.assertEqual(R.stats([100,110,88,110])['duration'],1)
        self.assertAlmostEqual(R.stats([100,110,88,110])['es99'],.2)

    def test_delay_and_friction(self):
        out,trades=R.replay([10,100,110],[True]*3,1,2,.001)
        self.assertEqual(trades,2)
        self.assertAlmostEqual(out[-1],1.1*.999/1.001)

    def test_no_future(self):
        x=E.series(F.demo(410))['NVDA']
        self.assertEqual(R.walk(x)[0][:360],R.walk(x[:360])[0])
        self.assertEqual(R.signals(x)[0]['Trend'][:360],R.signals(x[:360])[0]['Trend'])

    def test_forecast(self):
        f,breach,_=R.forecast([1]*400,30)
        self.assertEqual(breach,0)
        self.assertEqual(f[-1]['hi'],0)
        self.assertEqual(len(f),7)

    def test_dcf(self):
        self.assertAlmostEqual(R.dcf(10,0,.1,0,1,0),100)
        with self.assertRaises(ValueError):
            R.dcf(10,0,.02,.02,1,0)

    def test_events(self):
        a=R.events([100,80,81,100,75,90])
        self.assertEqual(a[0]['n'],2)
        self.assertEqual(a[1]['n'],0)

    def test_fx(self):
        xml=b'<root><r time="2025-01-03"><q currency="USD" rate="1.2"/></r></root>'
        self.assertEqual(F.rates(['2025-01-06'],xml),[1.2])
        with self.assertRaises(ValueError):
            F.rates(['2025-01-09'],xml)

    def test_validation(self):
        d=F.demo(350)
        d['bars']['NVDA'][0][0]=float('nan')
        with self.assertRaises(ValueError):
            F.validate(d)
        d['days'][-1]=d['days'][-2]
        with self.assertRaises(ValueError):
            F.validate(d)

    def test_breakers(self):
        for v,curve,kind in [(980,[1000],'daily'),(950,[1000,990,980,970,960],'weekly'),
                             (900,[1000]+[910]*6,'drawdown')]:
            self.assertIn(kind,risk.breaker(v,curve))

    def test_sizing(self):
        x=E.series(F.demo(350))
        def order(cash,book,vol=1e8):
            return risk.approve('AMD',1000,cash,book,x,vol,.0015)
        self.assertLessEqual(order(1000,{}),150)
        self.assertLessEqual(order(5,{}),5)
        self.assertEqual(order(1000,{},1),0)
        self.assertEqual(order(650,{'NVDA':150,'INTC':150,'ARM':50}),0)
        self.assertEqual(order(1000,{'AMD':1}),0)

    def test_ledger(self):
        p=E.initial(1000)
        d=F.demo(350)
        x=E.series(d)
        E.step(p,d,x,347,['NVDA'],.001)
        self.assertFalse(p['orders'])
        E.step(p,d,x,348,[],.001)
        self.assertEqual(len(p['orders']),1)
        self.assertAlmostEqual(p['curve'][-1]+p['fees'],1000)
        E.step(p,d,x,349,[],.001)
        self.assertFalse(p['book'])
        self.assertGreaterEqual(p['cash'],0)
        with self.assertRaises(ValueError):
            E.step(p,d,x,349,[],.001)

    def test_replay_and_stop(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'db'
            lab=E.Lab(path,'demo')
            old=lab.read()
            self.assertTrue(old[1]['orders'])
            lab.run()
            self.assertEqual(old,lab.read())
            lab.pause(True)
            self.assertTrue(E.Lab(path,'demo').view()['paused'])
            self.assertIsNone(E.Lab(path,'market').read())

    def test_market_failure(self):
        with tempfile.TemporaryDirectory() as t,patch.object(F,'market',side_effect=RuntimeError('sensitive')):
            lab=E.Lab(Path(t)/'db','market')
            lab.run()
            self.assertTrue(lab.view()['paused'])
            self.assertNotIn('sensitive',str(lab.view()))
            self.assertFalse(lab.read())

    def test_mock_market_cycle(self):
        with tempfile.TemporaryDirectory() as t,patch.object(F,'market',side_effect=[F.demo(350),F.demo(350),F.demo(351),F.demo(353)]),patch.object(E,'decide',return_value=['NVDA']),patch.dict(os.environ,QUANTH_ASTRA='0'):
            lab=E.Lab(Path(t)/'db','market')
            for _ in range(4):
                lab.run()
            v=lab.view()
            self.assertEqual(len(v['reports']),2)
            self.assertEqual(len(v['paper']['orders']),1)
            self.assertTrue(v['paused'])

    def test_astra_read_only(self):
        with patch.dict(os.environ,OPENAI_API_KEY='mock'),patch.object(F,'request',return_value=b'{"status":"completed","output":[{"content":[{"type":"output_text","text":"Test"}]}]}') as req:
            self.assertEqual(F.explain({'day':'test'}),'Test')
            payload=json.loads(req.call_args.args[2])
            self.assertFalse(payload['store'])
            self.assertNotIn('tools',payload)

    def test_allocation(self):
        x=E.series(F.demo(400))
        w=E.portfolio.allocations(x,330)
        x['AMD'][-1]*=3
        self.assertEqual(w,E.portfolio.allocations(x,330))
        for weights in w.values():
            self.assertAlmostEqual(sum(weights),1)
            self.assertGreaterEqual(min(weights),0)

    def test_notification_opt_in(self):
        with patch.dict(os.environ,{},clear=True),patch.object(E.alerts,'request') as req:
            self.assertEqual(E.alerts.deliver('test'),[])
            req.assert_not_called()

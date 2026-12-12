import unittest
from unittest.mock import patch
import orbit, dashboard
class Tests(unittest.TestCase):
    def test_indicators(self):
        rows=[dict(open=100,high=101,low=99,close=100,volume=10,taker_buy_volume=5) for _ in range(100)]
        self.assertEqual(orbit.indicators(rows)["rsi14"],50)
        self.assertEqual(orbit.volume_analysis(rows)["relative_volume"],1)
    def test_trade(self):
        s={"cash":1000,"positions":{},"trades":[]}
        orbit.apply(s,"BTCUSDT",100,{"action":"BUY","stop":99,"target":102})
        self.assertIn("BTCUSDT",s["positions"])
        orbit.apply(s,"BTCUSDT",102,{"action":"HOLD"})
        self.assertGreater(s["trades"][0]["pnl"],0)
        self.assertFalse(s["positions"])
    def test_committee(self):
        with patch.dict("os.environ",{"ORBIT_COMMITTEE_MODELS":""}):
            self.assertEqual(orbit.committee({},{"action":"BUY"},None)["action"],"HOLD")
    def test_backtest(self):
        rows=[dict(open=100,high=101,low=99,close=100,time=i*300000) for i in range(200)]
        self.assertEqual(orbit.backtest(rows,"sma_cross",.01,.02)["final"],1000)
    def test_dashboard(self):
        self.assertIn("ORBIT",dashboard.render())
if __name__=="__main__":
    unittest.main()

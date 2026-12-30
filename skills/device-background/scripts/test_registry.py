import copy, json, pathlib, unittest
from registry import resolve, validate, merge, rank
DATA=json.loads((pathlib.Path(__file__).resolve().parents[1]/"assets/data.json").read_text())
class RegistryTests(unittest.TestCase):
    def test_aliases(self):
        for alias in ["DBG","/dBg","@DeVbG","deviceBackground","DEVICE-BACKGROUND"]:
            self.assertEqual(resolve(alias+" Keep/Exact")["arguments"]," Keep/Exact")
    def test_collision(self):
        for alias in ["dbgx","@/dbg","dbg!","debug"]:
            with self.assertRaises(ValueError):resolve(alias)
    def test_seed(self):
        self.assertEqual(validate(DATA),{"geographies":250,"devices":12,"observations":36})
    def test_world_rank(self):
        self.assertEqual([o["subject"] for o in rank(DATA,"WORLD","web_traffic_share","2026-11","platform-comparison")],["Mobile","Desktop","Tablet"])
    def test_app_rank(self):
        self.assertEqual(rank(DATA,"IN","app_usage_rank","2026-11-09","Android top free, all categories")[0]["subject"],"WhatsApp")
    def test_missing(self):
        self.assertEqual(rank(DATA,"AF","web_traffic_share","2026-11","platform-comparison"),[])
    def test_idempotent(self):
        self.assertEqual(merge(DATA,DATA),DATA)
    def test_versioned_period(self):
        incoming=copy.deepcopy(DATA);incoming["observations"][0]["period"]="2026-10"
        self.assertEqual(len(merge(DATA,incoming)["observations"]),37)
    def test_conflict(self):
        x=copy.deepcopy(DATA);x["observations"][0]["value"]=99
        with self.assertRaises(ValueError):merge(DATA,x)
    def test_invalid(self):
        for field,val in [("value",float("nan")),("value",101),("value",-1),("source","http://example.com"),("retrieved","2026-99-01"),("unit","count")]:
            x=copy.deepcopy(DATA);x["observations"][0][field]=val
            with self.assertRaises(ValueError):validate(x)
    def test_mixed_sources(self):
        x=copy.deepcopy(DATA);x["observations"][0]["source"]="https://example.com/"
        with self.assertRaises(ValueError):rank(x,"WORLD","web_traffic_share","2026-11","platform-comparison")
    def test_duplicate(self):
        x=copy.deepcopy(DATA);x["observations"].append(x["observations"][0])
        with self.assertRaises(ValueError):validate(x)
if __name__=="__main__":unittest.main()

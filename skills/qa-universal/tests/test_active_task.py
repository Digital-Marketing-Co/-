import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/active-task/scripts"))
from active_task import ActiveTask, DON, Snapshot, Task, W, SHARED, fingerprint

def reviews(revision, prefix="task"):
    gates = {name: {"status": "PASS", "evidence": "synthetic review fixture"}
             for name in (*SHARED.HARD_GATES, "functional_qa", "visual_qa", *SHARED.KARMA_DIMENSIONS)}
    return [{"revision": revision, "review_id": prefix+key, "gates": gates} for key in ("one", "two")]

class GateHost:
    def __init__(self, outer, task):
        self.outer, self.task = outer, task
    def discover(self):
        return W.Snapshot(self.task.revision, tuple(W.Gate(g) for g in self.task.gates))
    def cancelled(self): return False
    def authorize(self, gate): return True
    def complete100(self, gate, rev):
        self.outer.calls.append((self.task.id, "assessment"))
        return W.Evidence("PASS", rev, "synthetic execution")
    def fixall(self, gate, assessment):
        self.outer.calls.append((self.task.id, "repair"))
        return W.Evidence("PASS", self.task.revision, "synthetic fix")
    def reviews(self, rev): return reviews(rev)

class Host:
    def __init__(self):
        self.calls = []
        self.denied = set()
        self.tasks = (Task("second", "r2", ("first",), ("perfect",), ("verify",), {"runtime": "target"}),
                      Task("first", "r1", (), ("god",), ("verify",), {"repository": "source"}))
        self.data = {"catalog": "fixture", "new": {"nested": [1, 2]}}
        self.stale = False
        self.cancel = False
        self.change = False
        self.bad_karma = False
    def discover(self): return Snapshot("global", self.tasks, self.data)
    def cancelled(self): return self.cancel
    def authorize(self, t, snap): return t.id not in self.denied
    def karma(self, t, snap):
        return {name: {"status": "FAIL" if self.bad_karma else "PASS", "evidence": "fixture"}
                for name in SHARED.KARMA_DIMENSIONS}
    def task_adapter(self,t,snap): return GateHost(self,t)
    def reviews(self,snap,digest):
        if self.change:
            self.data["nested_change"] = len(self.calls)
        return reviews("stale" if self.stale else digest, "hierarchy")

class ActiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = SHARED.registry(ROOT)
    def make(self):
        return ActiveTask(self.catalog, SHARED.initialize("A {task}", self.catalog))
    def test_aliases_and_parent_inheritance(self):
        for token in ("a", "AT", "@aT", "/ActiveTask", "ACTIVE-TASK"):
            p = SHARED.initialize(token+" {Raw/Case}", self.catalog)
            self.assertEqual(p["selected_functions"], ["active-task"])
            self.assertEqual(p["payload"], " {Raw/Case}")
            self.assertTrue(p["active_task"]["requested"])
            self.assertFalse(p["executed"])
        plan = SHARED.initialize("AT {Private}", self.catalog)
        plan["future_schema"]={"nested": [1]}
        a=ActiveTask(self.catalog,plan)
        self.assertIsInstance(a,DON)
        plan["future_schema"]["nested"].append(2)
        self.assertEqual(a.plan["future_schema"],{"nested":[1]})
        self.assertEqual(a.catalog,self.catalog)
    def test_all_tasks_and_independent_review(self):
        h=Host(); a=self.make(); r=a.run(h)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertEqual(r["pending"],[])
        self.assertEqual([x["task"] for x in r["events"]],["first","second"])
        self.assertEqual(h.calls,[("first","assessment"),("first","repair"),("first","assessment"),
                                  ("second","assessment"),("second","repair"),("second","assessment")])
        self.assertEqual(r["terminal"]["revision"],fingerprint(h.discover()))
        self.assertEqual(a.snapshot.data,h.data)
    def test_denied_and_karma_block_before_callbacks(self):
        for attr,value in (("denied",{"second"}),("bad_karma",True),("cancel",True)):
            h=Host(); setattr(h,attr,value)
            self.assertEqual(self.make().run(h)["status"],"BLOCKED")
            self.assertEqual(h.calls,[])
    def test_scope_and_graph_bound_review(self):
        h=Host();h.stale=True
        r=self.make().run(h)
        self.assertEqual(r["status"],"BLOCKED")
        h=Host();h.change=True
        r=self.make().run(h,max_rounds=2)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(r["rounds"],2)
        self.assertEqual(len(r["pending"]),2)
    def test_hierarchy_review_ids_cannot_reuse_task_reviews(self):
        h=Host(); h.reviews=lambda snapshot,digest: reviews(digest)
        self.assertEqual(self.make().run(h)["status"],"BLOCKED")
    def test_invalid_graphs(self):
        for tasks in ((), (Task("a","r",("a",),(),("g",)),),
                      (Task("a","r",("missing",),(),("g",)),),
                      (Task("a","r",(),("active-task",),("g",)),),
                      (Task("a","r"),), (Task("a","r",(),("missing",),("g",)),)):
            h=Host();h.tasks=tasks
            self.assertEqual(self.make().run(h)["status"],"BLOCKED")
            self.assertEqual(h.calls,[])
    def test_revision_and_gate_inventory(self):
        h=Host();h.task_adapter=lambda t,s: GateHost(h,Task(t.id,"stale",gates=t.gates))
        self.assertEqual(self.make().run(h)["status"],"BLOCKED")
        self.assertEqual(h.calls,[])
        h=Host();h.task_adapter=lambda t,s: GateHost(h,Task(t.id,t.revision,gates=("unexpected",)))
        self.assertEqual(self.make().run(h)["status"],"BLOCKED")
        self.assertEqual(h.calls,[])
    def test_dynamic_fields_change_digest(self):
        h=Host();before=fingerprint(h.discover())
        h.data["new"]["nested"].append(3)
        self.assertNotEqual(before,fingerprint(h.discover()))
    def test_global_plan_not_host_activation(self):
        plan=SHARED.initialize("GOD × GENIUS × PERFECT × ADMIRAL × PE {x}",self.catalog)
        self.assertEqual(plan["active_task"]["host_execution"],"NOT RUN")
        self.assertFalse(plan["active_task"]["requested"])
        self.assertTrue(plan["active_task"]["available"])
    def test_unknown_initializer_fails_closed(self):
        h=Host();a=self.make();a.plan["status"]="BLOCKED"
        self.assertEqual(a.run(h)["status"],"BLOCKED")
        self.assertEqual(h.calls,[])

if __name__ == "__main__": unittest.main()

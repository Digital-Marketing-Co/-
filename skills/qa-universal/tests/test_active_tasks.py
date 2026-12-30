"""DON/A integration exercises real W, canonical initializer and deferral logic."""
import copy
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from test_w_completion import Host
from test_w_release_deferral import ReadyHost
import adaptive_initializer as initializer

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/a/scripts"))
from active_tasks import run_a, Task, catalog_model, ordered_tasks

class Scoped(Host):
    def __init__(self, task, ready=True):
        super().__init__()
        self.task = task
        self.revision = task.revision
        if ready:
            self.fixed = {g.id for g in self.gates}

    def task_scope(self):
        return (self.task.id, self.task.scope)


class ControllerHost:
    def __init__(self, tasks):
        self.tasks = tasks
        self.hosts = {t.id: Scoped(t) for t in tasks}
        self.calls = []
        self.confirmed = []
        self.denied = set()
        self.reject_confirm = set()
        self.stop = False
    def discover_tasks(self):
        return self.tasks
    def authorize_task(self, task):
        return task.id not in self.denied
    def task_adapter(self, task):
        self.calls.append(task.id)
        return self.hosts[task.id]
    def confirm_task(self, task, report):
        self.confirmed.append(task.id)
        return report["status"] == "VERIFIED" and task.id not in self.reject_confirm
    def cancelled(self):
        return self.stop


def task(id, condition="UNVERIFIED", requires=()):
    return Task(id,"ve","scope/"+id,"r0",requires,condition,
                "PASS" if condition=="READY" else "NOT_TESTED",
                "PASS" if condition=="READY" else "NOT_TESTED")


class ActiveTasksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = catalog_model(ROOT)

    def test_dynamic_catalog_and_alias_routes(self):
        catalog = self.model["catalog"]
        self.assertFalse(catalog["unresolved_collisions"])
        self.assertEqual(self.model["execution"],"NOT_EXECUTED")
        self.assertEqual(len(catalog["functions"]),len(list((ROOT/"skills").rglob("SKILL.md"))))
        for alias in ("A","/a","@aT","At","ActiveTask","/ACTIVETASK"):
            self.assertEqual(initializer.resolve(alias,catalog)["name"],"a")
        for alias in ("DON","/don","@DoN"):
            self.assertEqual(initializer.resolve(alias,catalog)["name"],"don")
        self.assertEqual(initializer.capture("@aT Keep Path/Case {DON}")[1]," Keep Path/Case {DON}")
        self.assertEqual(initializer.resolve("genius-wrap",catalog)["name"],"genius")
        self.assertEqual(initializer.resolve("genius-refine",catalog)["name"],"GENIUS")

    def test_priority_and_dependencies(self):
        tasks=(task("ready","READY"),task("fail","FAILED"),task("dep","FAILED",("ready",)),task("new"))
        host=ControllerHost(tasks)
        r=run_a(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertEqual(host.calls,["fail","new","ready","dep"])
        self.assertEqual(set(host.confirmed),{t.id for t in tasks})

    def test_ready_label_does_not_skip_w(self):
        ready=task("ready","READY")
        host=ControllerHost((ready,))
        r=run_a(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertTrue(host.hosts[ready.id].trace)
        self.assertEqual(r["tasks"][0]["test_deferral"],"NOT_DEFERRED")

    def test_proven_ready_candidate_reuses_w_evidence(self):
        h=ReadyHost()
        t=replace(task("ready","READY"),revision=h.revision)
        h.task_scope=lambda: (t.id,t.scope)
        host=ControllerHost((t,))
        host.hosts[t.id]=h
        r=run_a(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertEqual(h.trace,[])
        self.assertEqual(r["tasks"][0]["test_deferral"],"DEFER_REDUNDANT_RETESTS")

    def test_failed_observations_override_ready_hint(self):
        ready=replace(task("z","READY"),runtime_status="FAIL")
        tasks=(task("a"),ready)
        self.assertEqual([t.id for t in ordered_tasks(tasks,self.model)],["z","a"])

    def test_invalid_duplicate_scope_cycle_and_unknown_function(self):
        a=task("a")
        for tasks in ((a,replace(task("b"),scope=a.scope)),(a,replace(a,id="a")),
                      (replace(a,requires=("b",)),replace(task("b"),requires=("a",))),
                      (replace(a,requires=("missing",)),),(replace(a,function="a"),),
                      (replace(a,function="missing"),)):
            with self.subTest(tasks=tasks):
                host=ControllerHost(tasks)
                self.assertEqual(run_a(host)["status"],"BLOCKED")
                self.assertEqual(host.calls,[])

    def test_unknown_collision_blocks_model(self):
        model={**self.model,"case_collision_status":"BLOCKED"}
        with self.assertRaises(ValueError):
            ordered_tasks((task("a"),),model)

    def test_denied_task_does_not_block_independent_work(self):
        tasks=(task("a","FAILED"),task("dep",requires=("a",)),task("other"))
        host=ControllerHost(tasks)
        host.denied={"a"}
        r=run_a(host)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(host.calls,["other"])
        self.assertEqual(set(r["unresolved"]),{"a","dep"})

    def test_scope_mismatch_and_failed_final_confirmation(self):
        t=task("a")
        host=ControllerHost((t,))
        host.hosts[t.id].task_scope=lambda: (t.id,"foreign")
        self.assertEqual(run_a(host)["status"],"BLOCKED")
        self.assertEqual(host.hosts[t.id].trace,[])
        host=ControllerHost((t,))
        host.reject_confirm={t.id}
        self.assertEqual(run_a(host)["status"],"BLOCKED")

    def test_graph_drift_rediscovers_new_task(self):
        a=task("a")
        b=task("b")
        host=ControllerHost((a,))
        scoped=host.hosts[a.id]
        def mutate(h,g):
            host.tasks=(a,b)
            host.hosts[b.id]=Scoped(b)
            h.change=None
        scoped.change=mutate
        r=run_a(host)
        self.assertEqual(r["status"],"VERIFIED")
        self.assertEqual(r["rounds"],2)
        self.assertIn("b",host.calls)

    def test_discovery_only_cancellation_and_host_failure(self):
        h=ControllerHost((task("a"),))
        self.assertEqual(run_a(h,discovery_only=True)["status"],"DISCOVERED")
        self.assertEqual(h.calls,[])
        h.stop=True
        self.assertEqual(run_a(h)["status"],"BLOCKED")
        h.stop=False
        h.task_adapter=lambda task: (_ for _ in ()).throw(RuntimeError("private evidence"))
        self.assertNotIn("private evidence",str(run_a(h)))

    def test_expired_a_final_readback_never_certifies(self):
        h=ReadyHost()
        t=replace(task("ready","READY"),revision=h.revision)
        h.task_scope=lambda: (t.id,t.scope)
        host=ControllerHost((t,))
        host.hosts[t.id]=h
        # Use a real W certificate obtained before expiry, then simulate its
        # consumption by A after the provider-readback deadline has elapsed.
        from completion_gates import run_w
        cert=run_w(h)
        self.assertEqual(cert["test_deferral"]["decision"],"DEFER_REDUNDANT_RETESTS")
        with patch("active_tasks.run_w",return_value=cert), patch("active_tasks.time.time",return_value=h.now+301):
            self.assertEqual(run_a(host)["status"],"BLOCKED")

if __name__=="__main__":
    unittest.main()

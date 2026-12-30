# A host adapter

Use `run_a(host, root=..., max_rounds=3, max_tasks=256, max_gate_rounds=5, discovery_only=False)`. Limits: 10 graph rounds, 1024 tasks, 20 W rounds per task; host enforces deadlines, cooperative cancellation and actual authority. The DON model is inherited, not duplicated.

- `discover_tasks() -> tuple[Task,...]`: full, current graph from DON, including blocked conditions, exact scope and revision. Tasks refer to resolved exact canonical Function identity.
- `authorize_task(task) -> bool`: actual, current authorization for the task's scope, privacy and KARMA. Never infer permission from A, labels or catalog membership.
- `task_adapter(task)`: provide an authorized W adapter with existing scoped `discover`, `authorize`, `complete100`, `fixall`, `reviews`, `cancelled` and optional production-readiness methods; add `task_scope() -> (task.id, task.scope)`. Verify the exact repository/runtime identity, and enforce scope and action authority throughout callbacks. W owns gate assessment, repair, deferral and certification. Gather recovery and bottleneck evidence through ADMIRAL, not a second recovery engine.
- `confirm_task(task, report) -> bool`: independent current readback of the actual W certification and relevant provider/gate state at final graph closure, without launching duplicate tests. Reject any changed scope, evidence, authorization, required rerun, or expired check. A also rejects expired deferral readback and graph drift.
- `cancelled() -> bool`: cooperative cancellation. Callback failures and missing evidence block; sanitize reports. Never execute nested A or mutate external settings.

A reports current task graph coordination status with task-level W dispositions, not a distinct production promotion or a second COMPLETE100 engine. Historical rounds are labeled; only final verified graph is current. Discovery-only never invokes task execution or provider callbacks. Unchanged ready labels are not proof: W either verifies current actual evidence or runs applicable assessment/repair. A reroutes changed graphs subject to bounds, preserves independent eligible work, and stops at honest blockers. Existing W-only hosts continue unchanged.

# KARMA v3 — Forensic QA Ledger

Zero-paid-inference, Python-standard-library local integrity ledger. This is a security prototype, not an unhackable or independently immutable production service.

## Use

```sh
python karma_ledger.py append private/events.jsonl event.json
python karma_ledger.py append-batch private/events.jsonl events-array.json
python karma_ledger.py verify private/events.jsonl
python karma_ledger.py checkpoint private/events.jsonl private/checkpoint.json
python karma_ledger.py verify private/events.jsonl --checkpoint private/checkpoint.json
python -m unittest discover -p 'test_*.py' -v
```

The checkpoint file is **not independent or trusted** while held on the same host. Export its digest through a separately administered, authenticated, write-once channel before using it as forensic evidence.

## v3 improvements

- Validates up to 1,000 events before writing a batch; verifies existing history once per batch rather than once for each record. Baseline remains O(N) for a batch of any size and O(N²) if repeatedly calling single-event append, by design. No performance guarantees without target-device benchmarks.
- Detects records without a terminal newline, invalid or oversized records, hard links and symlink paths, and detects sequence/digest changes.
- Serializes checkpoint creation and append under the same advisory lock; fsyncs data and parent directory.
- Rejects invalid batch entries before performing any writes; **does not** provide power-loss atomicity for a partially written batch. An interrupted batch can leave a partial line, deliberately causing verification to fail closed. Recover from an independently verified checkpoint/backup rather than automatically truncating evidence.
- Provides limited regex/key-based secret redaction. This is not a comprehensive data-loss prevention system; unknown secrets or sensitive personal details can still leak. Never store high-sensitivity raw content in this ledger.

## Known limits / production work

- POSIX-only locking (`fcntl`); local filesystem required. Advisory locks do not prevent malicious or uncooperative writers. There is no guarantee against race attacks from an adversary controlling parent directories.
- SHA-256 chaining cannot detect full-history rewriting if an attacker also alters locally stored checkpoints. Deploy separate-account signed WORM checkpoints, monitoring, access controls, encryption, alerting, backup and restore drills.
- Event batches are validation-atomic but not crash-atomic; use segmented transactions or framed WAL records to achieve durable crash-safe atomicity.
- Requires load benchmarking and independent security review before production. Does not implement actual model training or external monitoring.

#!/usr/bin/env python3
"""Check the JSON Schemas in ../schema against sample rows and payloads.

Needs the jsonschema package (pip install jsonschema); skips otherwise.
Run: python3 scripts/test_schemas.py
"""
import json
import os
import sys

try:
    from jsonschema import Draft202012Validator as V
except ImportError:
    print("jsonschema not installed; skipping")
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, "..", "schema")


def load(name):
    with open(os.path.join(SCHEMA, name), encoding="utf-8") as f:
        return V(json.load(f))


P = load("payloads.schema.json")
GOOD = [
    '{"op":"ping"}',
    '{"op":"ping","hb":1,"ttl_h":24}',
    '{"op":"pong"}',
    '{"op":"doc_summary","page_id":"0123456789abcdef0123456789abcdef"}',
    '{"op":"doc_summary_result","page_id":"0123456789abcdef0123456789abcdef","summary":"plain text"}',
    '{"op":"drp_filed","drp_id":"some-topic-20261129","page_id":"01234567-89ab-cdef-0123-456789abcdef"}',
    '{"op":"output_filed","page_id":"0123456789abcdef0123456789abcdef"}',
    '{"op":"drp_merged","drp_id":"some-topic","page_id":"0123456789abcdef0123456789abcdef"}',
    '{"op":"drp_timeout","drp_id":"some-topic"}',
    '{"op":"deferred_report","lines":["line one","line two"]}',
    '{"op":"approval_request","summary":"what needs a decision"}',
]
BAD = [
    '{"result":"pong"}',
    '{"op":"pong","extra":1}',
    '{"op":"drp_filed","drp_id":"Bad_ID","page_id":"0123456789abcdef0123456789abcdef"}',
    '{"op":"drp_filed","drp_id":"ok","notion_page":"0123456789abcdef0123456789abcdef"}',
    '{"op":"doc_summary_result","page_id":"0123456789abcdef0123456789abcdef","summary":"has *markup*"}',
]
failures = [s for s in GOOD if not P.is_valid(json.loads(s))]
failures += [s for s in BAD if P.is_valid(json.loads(s))]

B = load("bus-event.schema.json")
row = {
    "event_id": "claude-20260101T090000Z-001", "type": "RESULT", "from": "Claude", "to": "Muse",
    "status": "new", "payload": '{"op":"pong"}',
    "payload_sha256": "b9e5036b489ab5530d53a3bff73f2dcff20d35e241e09841be695e1e29202ca2",
}
if not B.is_valid(row):
    failures.append("bus row")

T = load("timer.schema.json")
timer = {
    "timer_id": "hb-muse-daily", "owner": "Claude", "kind": "schedule",
    "fire_at": "2026-11-29T13:00:00Z", "recurrence": "daily 21:00", "target_to": "Muse",
    "event_type": "QUERY", "payload": '{"op":"ping"}', "status": "active",
}
if not T.is_valid(timer):
    failures.append("timer row")
no_rec = dict(timer)
del no_rec["recurrence"]
if T.is_valid(no_rec):
    failures.append("schedule timer without recurrence accepted")

if failures:
    print("FAILED:", *failures, sep="\n  ")
    sys.exit(1)
print(f"OK: {len(GOOD)} valid and {len(BAD)} invalid payloads, bus row, timer rows")
